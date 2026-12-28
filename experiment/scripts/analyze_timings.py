"""Pipeline times: metrics M4 and M5 and the rule of hypothesis H2a (E09-07; docs/metodyka.md, 3.2, 4.2-4.4).

Usage (repository root):
    uv run --project experiment --locked python experiment/scripts/analyze_timings.py [OUTPUT_DIR]

Reads experiment/results/timings.csv and jobs.csv, steps.csv of the three timing series. Only
measurement runs (`role=measure`) count. Writes to OUTPUT_DIR (default: experiment/analysis/timings):
    summary.csv     median with 95% CI, p90, min and max of T_wait, T_exec and the first job's queue
    comparison.csv  B against A on T_exec: difference of medians, Mann-Whitney, Hodges-Lehmann, A12
    jobs.csv        median start and duration of every job
    phases.csv      median time per job and kind of work (preparation, tools, control, publishing, app)
    tools.csv       median duration of the step that runs each security tool
    clouds.csv      threat TN2: jobs common to A and B by runner cloud, number and median duration
    timings.md      the same results as tables for the thesis (Polish)

Methods:
- p90: linear interpolation between order statistics (Hyndman-Fan type 7, the default of numpy).
- 95% CI of the median: order statistics from Bin(n; 0.5), no assumption about the distribution.
- Mann-Whitney: two-sided, normal approximation with tie and continuity correction, because the
  times are whole seconds and repeat.
- Hodges-Lehmann: median of all differences b - a; CI from the order statistics of the differences,
  ranks from the exact null distribution of U.
- A12: share of pairs in which B takes longer than A, ties count half.
"""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

EXPERIMENT = Path(__file__).resolve().parents[1]
SERIES = ["time-pr-v1", "time-main-a-v1", "time-main-b-v1"]
PAIRS = [(trigger, variant) for trigger in ("pr", "main") for variant in "AB"]
ALPHA = 0.05
H2A_LIMIT_S = 600
MEASURES = {"t_wait_s": "T_czek", "t_exec_s": "T_wyk", "first_job_queue_s": "kolejka pierwszego joba"}

# Kind of work of every step. The time of a job outside its steps (1-6 s, the runner starting and closing
# the job) counts as "prepare", so the kinds of work add up to the duration of the job. An unknown step stops the analysis, so nothing is left out silently.
PHASES = {
    "prepare": "przygotowanie i zamknięcie joba",
    "tools": "pobranie narzędzi i baz",
    "control": "kontrola bezpieczeństwa",
    "publish": "publikacja raportów",
    "app": "budowa, start i testy aplikacji",
}
PHASE_OF_STEP = {
    "prepare": ["Set up job", "Complete job", "Post ", "Run actions/checkout@", "Run astral-sh/setup-uv@",
                "Download image archive", "Download reports", "Download SBOM", "Commit range",
                "Check inputs", "Log in to GHCR", "Log out of GHCR", "Summary",
                "Generate app/.env with random secrets"],
    "tools": ["Pull tool image", "Install tools (hash-checked)", "Install gh (pinned tarball",
              "Download vulnerability database (pinned)", "Fetch Semgrep registry ruleset"],
    "control": ["Gate - ", "Trivy image (", "Trivy config (", "ZAP baseline (", "Checkov (", "hadolint (",
                "Semgrep (", "Bandit (", "Gitleaks reports (", "pip-audit (", "Syft (", "Check SBOM (",
                "Lockfile consistency (", "actionlint report", "zizmor report", "Aggregate findings",
                "Attest ", "Verify the attestation ("],
    "publish": ["Upload reports", "Upload SBOM", "Upload findings.json", "Upload SARIF to code scanning",
                "Upload Trivy", "Upload Checkov", "Upload hadolint", "Upload Semgrep", "Upload Bandit"],
    "app": ["Build image", "Push image", "Upload image archive", "Install dependencies from uv.lock",
            "ruff ", "pytest", "Start PostgreSQL", "Stop PostgreSQL",
            "Start the application from the image archive", "Stop the application", "Application logs"],
}
TOOL_STEPS = {
    "Semgrep": "Semgrep (", "Bandit": "Bandit (", "pip-audit": "pip-audit (", "Gitleaks": "Gitleaks reports (",
    "Checkov": "Checkov (", "Trivy (IaC)": "Trivy config (", "hadolint": "hadolint (",
    "Trivy (obraz)": "Trivy image (", "Syft": "Syft (", "OWASP ZAP": "ZAP baseline (",
    "actionlint": "actionlint report", "zizmor": "zizmor report",
}
# `needs` of the frozen workflows (pipeline-a-v1, pipeline-b-v2); jobs not listed start with the run.
NEEDS = {
    "A": {"build": ["lint", "test"]},
    "B": {
        "build": ["lint", "test"], "sbom": ["build"], "dast": ["build"],
        "report": ["workflow-lint", "secrets", "sast", "sca", "iac", "build", "dast"],
        "attest": ["lint", "test", "workflow-lint", "secrets", "sast", "sca", "iac", "build", "sbom", "dast"],
        "verify": ["build", "attest"],
    },
}


class DataError(Exception):
    pass


# --- statistics ---------------------------------------------------------------------------------

def median_ci_ranks(n, alpha=ALPHA):
    """1-based ranks (lower, upper) of the CI of the median and its coverage."""
    lower = int(stats.binom.ppf(alpha / 2, n, 0.5))
    if stats.binom.cdf(lower - 1, n, 0.5) > alpha / 2 or lower < 1:
        raise ValueError(f"no {1 - alpha:.0%} interval for n = {n}")
    return lower, n + 1 - lower, 1 - 2 * stats.binom.cdf(lower - 1, n, 0.5)


def describe(values):
    x = np.sort(np.asarray(values, dtype=float))
    lower, upper, _ = median_ci_ranks(len(x))
    return {"n": len(x), "median": np.median(x), "ci_low": x[lower - 1], "ci_high": x[upper - 1],
            "p90": np.quantile(x, 0.9, method="linear"), "min": x[0], "max": x[-1]}


def u_distribution(m, n):
    """Exact null distribution of the Mann-Whitney U (no ties): P(U = 0 ... m * n)."""
    counts = [1] + [0] * (m * n)
    for i in range(1, n + 1):  # Gaussian binomial coefficient: multiply by (1 - q^(m+i)) / (1 - q^i)
        for u in range(m * n, m + i - 1, -1):
            counts[u] -= counts[u - m - i]
        for u in range(i, m * n + 1):
            counts[u] += counts[u - i]
    return np.array([c / math.comb(m + n, n) for c in counts])


def critical_u(m, n, alpha=ALPHA):
    """Largest u with P(U <= u) <= alpha / 2, the value printed in Mann-Whitney tables."""
    return int(np.searchsorted(np.cumsum(u_distribution(m, n)), alpha / 2, side="right")) - 1


def hodges_lehmann(a, b, alpha=ALPHA):
    d = np.sort(np.subtract.outer(np.asarray(b, float), np.asarray(a, float)), axis=None)
    rank = critical_u(len(a), len(b), alpha) + 1
    return np.median(d), d[rank - 1], d[len(d) - rank]


def compare(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    test = stats.mannwhitneyu(b, a, alternative="two-sided", method="asymptotic", use_continuity=True)
    shift, low, high = hodges_lehmann(a, b)
    med_a, med_b = np.median(a), np.median(b)
    return {"n_a": len(a), "n_b": len(b), "median_a": med_a, "median_b": med_b,
            "delta": med_b - med_a, "delta_pct": 100 * (med_b - med_a) / med_a,
            "hl": shift, "hl_low": low, "hl_high": high,
            "u": test.statistic, "p": test.pvalue, "a12": test.statistic / (len(a) * len(b))}


def h2a(ci_low, ci_high, limit=H2A_LIMIT_S):
    """Rule of H2a, docs/metodyka.md, 4.3."""
    if ci_high <= limit:
        return "potwierdzona"
    return "odrzucona" if ci_low > limit else "nierozstrzygnięta"


# --- data ---------------------------------------------------------------------------------------

def phase_of(step):
    found = [p for p, prefixes in PHASE_OF_STEP.items() if step.startswith(tuple(prefixes))]
    if len(found) != 1:
        raise DataError(f"step {step!r} matches {len(found)} kinds of work")
    return found[0]


def load(experiment=EXPERIMENT):
    runs = pd.read_csv(experiment / "results" / "timings.csv")
    runs = runs[runs.role == "measure"]
    sizes = runs.groupby(["trigger", "variant"]).size().to_dict()
    if sizes != {pair: 20 for pair in PAIRS}:
        raise DataError(f"expected 20 measurements per pair, found {sizes}")
    jobs, steps = (pd.concat([pd.read_csv(experiment / "data" / s / name) for s in SERIES])
                   for name in ("jobs.csv", "steps.csv"))
    jobs = jobs[jobs.run_id.isin(runs.run_id) & jobs.counted].copy()
    for column in ("created_at", "started_at", "completed_at"):
        jobs[column] = pd.to_datetime(jobs[column])
    steps = steps[steps.job_id.isin(jobs.job_id)].copy()
    for table in (jobs, steps):
        table["job_name"] = table.job_name.replace("attest / attest", "attest")
    jobs["start_s"] = (jobs.started_at - jobs.groupby("run_id").started_at.transform("min")).dt.total_seconds()
    steps["phase"] = steps.step_name.map({s: phase_of(s) for s in steps.step_name.unique()})
    return runs, jobs, steps


def critical_path(jobs, variant):
    """Chain of jobs that set the end of one run: from the last job back through the latest `needs`."""
    end = jobs.set_index("job_name").completed_at
    # On equal ends the longer chain wins, so that `report` is not taken for its own predecessor.
    job = end.index[end == end.max()][-1]
    chain = [job]
    while NEEDS[variant].get(job):
        job = end[[n for n in NEEDS[variant][job] if n in end.index]].idxmax()
        chain.insert(0, job)
    return " → ".join(chain)


def analyze(runs, jobs, steps):
    by = ["trigger", "variant"]
    times = {pair: group for pair, group in runs.groupby(by)}
    summary = pd.DataFrame([{"trigger": t, "variant": v, "measure": m, **describe(times[t, v][m])}
                            for m in MEASURES for t, v in PAIRS])
    comparison = pd.DataFrame([{"trigger": t, **compare(times[t, "A"].t_exec_s, times[t, "B"].t_exec_s)}
                               for t in ("pr", "main")])
    job_table = (jobs.groupby([*by, "job_name"])
                 .agg(n=("run_id", "size"), start_s=("start_s", "median"), duration_s=("duration_s", "median"))
                 .reset_index().sort_values([*by, "start_s", "job_name"]))

    per_run = steps.pivot_table(index=[*by, "job_name", "run_id"], columns="phase", values="duration_s",
                                aggfunc="sum", fill_value=0)[list(PHASES)]
    outside = jobs.set_index([*by, "job_name", "run_id"]).duration_s - per_run.sum(axis=1)
    if outside.isna().any() or outside.min() < 0:
        raise DataError("steps do not fit in their jobs")
    per_run["prepare"] += outside
    phases = per_run.groupby(level=[*by, "job_name"]).median().reset_index()
    totals = per_run.groupby(level=[*by, "run_id"]).sum()
    totals["total"] = totals.sum(axis=1)
    totals = totals.groupby(level=by).median().reset_index()

    b_steps = steps[steps.variant == "B"]
    tools = pd.DataFrame([
        {"tool": tool, "job_name": rows.job_name.iloc[0], "trigger": t, "n": len(rows),
         "duration_s": rows.duration_s.median(), "max_s": rows.duration_s.max()}
        for tool, prefix in TOOL_STEPS.items() for t in ("pr", "main")
        for rows in [b_steps[b_steps.step_name.str.startswith(prefix) & (b_steps.trigger == t)]]])
    if set(tools.n) != {20}:
        raise DataError("a tool step does not occur once in every run of variant B")

    common = jobs[jobs.job_name.isin(jobs[jobs.variant == "A"].job_name)]
    clouds = (common.groupby([*by, "job_name", "runner_cloud"])
              .agg(n=("job_id", "size"), duration_s=("duration_s", "median")).reset_index())
    shares = (jobs.groupby([*by, "runner_cloud"]).size().unstack(fill_value=0))

    chains = pd.DataFrame([{"trigger": t, "variant": v, "chain": critical_path(group, v)}
                           for (t, v, _), group in jobs.groupby([*by, "run_id"])])
    chains = chains.value_counts().rename("runs").reset_index()
    return {"summary": summary, "comparison": comparison, "jobs": job_table, "phases": phases,
            "tools": tools, "totals": totals, "chains": chains, "per_run": per_run,
            "clouds": clouds, "shares": shares, "images": sorted(jobs.runner_image_version.unique())}


# --- report -------------------------------------------------------------------------------------

def num(x, digits=1):
    """Polish number: decimal comma, no trailing zeros."""
    text = f"{x:.{digits}f}"
    return (text.rstrip("0").rstrip(".") if "." in text else text).replace(".", ",")


def table(header, rows, align):
    lines = [header, [{"l": ":---", "r": "---:"}[a] for a in align], *rows]
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in lines)


def report(r):
    trigger_name = {"pr": "PR", "main": "main"}
    lower, upper, coverage = median_ci_ranks(20)
    wait = r["summary"].set_index(["measure", "trigger", "variant"]).loc[("t_wait_s", "pr", "B")]

    summary = table(
        ["Miara", "Wyzwalacz", "Wariant", "Mediana", "95% CI mediany", "p90", "Min", "Max"],
        [[MEASURES[s.measure], trigger_name[s.trigger], s.variant, num(s.median_), f"{num(s.ci_low)}–{num(s.ci_high)}",
          num(s.p90), num(s["min"]), num(s["max"])]
         for _, s in r["summary"].rename(columns={"median": "median_"}).iterrows()], "lllrlrrr")
    comparison = table(
        ["Wyzwalacz", "Mediana A", "Mediana B", "Δ", "Δ%", "Przesunięcie HL", "95% CI", "U", "p", "A12"],
        [[trigger_name[c.trigger], num(c.median_a), num(c.median_b), num(c.delta), f"{num(c.delta_pct, 0)}%",
          f"{num(c.hl)} ({num(c.hl / 60, 2)} min)", f"{num(c.hl_low)}–{num(c.hl_high)}", num(c.u),
          "< 0,001" if c.p < 0.001 else num(c.p, 3), num(c.a12, 2)]
         for c in r["comparison"].itertuples()], "lrrrrrlrrr")
    jobs = r["jobs"].pivot(index="job_name", columns=["trigger", "variant"], values="duration_s")
    jobs = jobs.sort_values(("pr", "B"), ascending=False, na_position="last")
    job_table = table(
        ["Job", "PR, A", "PR, B", "main, A", "main, B"],
        [[f"`{name}`", *("–" if pd.isna(row[p]) else num(row[p]) for p in PAIRS)] for name, row in jobs.iterrows()],
        "lrrrr")
    tools = r["tools"].pivot(index=["tool", "job_name"], columns="trigger", values=["duration_s", "max_s"])
    tools = tools.sort_values(("duration_s", "pr"), ascending=False)
    tool_table = table(
        ["Narzędzie", "Job", "PR, mediana", "PR, max", "main, mediana", "main, max"],
        [[tool, f"`{job}`", *(num(row[k, t]) for t in ("pr", "main") for k in ("duration_s", "max_s"))]
         for (tool, job), row in tools.iterrows()], "llrrrr")
    total_table = table(
        ["Wyzwalacz", "Wariant", *PHASES.values(), "razem"],
        [[trigger_name[t], v, *(num(row[p]) for p in [*PHASES, "total"])]
         for t, v in PAIRS for row in [r["totals"].set_index(["trigger", "variant"]).loc[(t, v)]]], "ll" + "r" * 6)
    chain_table = table(
        ["Wyzwalacz", "Wariant", "Łańcuch", "Przebiegi"],
        [[trigger_name[c.trigger], c.variant, c.chain, f"{c.runs}/20"]
         for t, v in PAIRS for c in r["chains"].itertuples() if (c.trigger, c.variant) == (t, v)], "lllr")

    share_table = table(
        ["Wyzwalacz", "Wariant", "Joby", *r["shares"].columns],
        [[trigger_name[t], v, row.sum(), *(f"{n} ({num(100 * n / row.sum(), 0)}%)" for n in row)]
         for t, v in PAIRS for row in [r["shares"].loc[(t, v)]]], "llr" + "r" * len(r["shares"].columns))
    clouds = r["clouds"].pivot(index=["trigger", "job_name", "variant"], columns="runner_cloud",
                               values=["duration_s", "n"])
    names = list(r["shares"].columns)
    cloud_table = table(
        ["Wyzwalacz", "Job", "Wariant", *(f"{c}, mediana (n)" for c in names)],
        [[trigger_name[t], f"`{job}`", v, *(f"{num(row['duration_s', c])} ({num(row['n', c])})" for c in names)]
         for (t, job, v), row in clouds.sort_index(level=0, ascending=False, sort_remaining=False).iterrows()],
        "lll" + "r" * len(names))

    return f"""<!-- Plik generowany przez experiment/scripts/analyze_timings.py. Nie edytuj ręcznie. -->
# Czas wykonania potoku: M4, M5 i H2a

Po 20 przebiegów pomiarowych na każdą parę (wariant, wyzwalacz), czasy w sekundach. Definicje: `docs/metodyka.md`, p. 3.2. Metody: p. 4.3 i 4.4.

## M4: czas potoku

{summary}

Przedział ufności mediany to statystyki pozycyjne x({lower}) i x({upper}), pokrycie {num(100 * coverage)}%. p90 z interpolacją liniową (typ 7).

**H2a: {h2a(wait.ci_low, wait.ci_high)}.** Mediana T_czek(B, PR) wynosi {num(wait["median"])} s ({num(wait["median"] / 60, 2)} min), 95% CI {num(wait.ci_low)}–{num(wait.ci_high)} s, a próg to {H2A_LIMIT_S} s (10 min).

![Rozkład czasów](fig-boxplot.svg)

![Czasy w kolejności wykonania](fig-run-order.svg)

## M5: narzut wariantu B na T_wyk

{comparison}

HL: estymator Hodgesa-Lehmanna, czyli mediana wszystkich różnic B − A. p: dwustronny test Manna-Whitneya z poprawką na wartości powtarzające się. A12: prawdopodobieństwo, że przebieg B trwa dłużej niż przebieg A.

## Co wyznacza czas potoku

Łańcuch jobów, który kończył przebieg jako ostatni:

{chain_table}

Mediana czasu jobów. Joby działają częściowo równolegle, więc ich czasy nie sumują się do T_wyk:

{job_table}

![Przebieg potoku B dla PR](fig-jobs-b-pr.svg)

Na wykresie pasek zaczyna się w medianie startu joba. Wewnątrz paska czas jest pogrupowany według rodzaju pracy, a nie w kolejności kroków.

## Na co idzie czas

Suma czasu wszystkich jobów przebiegu według rodzaju pracy (mediana z 20 przebiegów). To czas pracy runnerów, a nie czas oczekiwania. Mediany kolumn nie muszą sumować się do mediany „razem”.

{total_table}

Czas samego narzędzia w wariancie B, bez jego pobrania, bramki i wysłania raportu. API podaje czasy kroków w pełnych sekundach, więc 0 oznacza krok krótszy niż około 1 s:

{tool_table}

## Warunki: chmura i obraz runnera (TN2)

Wersja obrazu runnera we wszystkich liczonych jobach: {", ".join(f"`{i}`" for i in r["images"])}. Udział chmur wśród jobów:

{share_table}

Czas jobów wspólnych dla A i B według chmury, opisowo. Grupy są małe, więc różnic między chmurami nie testujemy:

{cloud_table}
"""


def main(argv):
    out = Path(argv[0]) if argv else EXPERIMENT / "analysis" / "timings"
    try:
        results = analyze(*load())
    except DataError as e:
        sys.exit(f"error: {e}")
    out.mkdir(parents=True, exist_ok=True)
    for name in ("summary", "comparison", "jobs", "phases", "tools", "clouds"):
        results[name].to_csv(out / f"{name}.csv", index=False, lineterminator="\n", float_format="%.10g")
    (out / "timings.md").write_text(report(results), encoding="utf-8", newline="\n")
    print(report(results))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
