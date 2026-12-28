"""Decisions on all hypotheses in one place, and the check of the Clopper-Pearson argument (E09-07).

Usage (repository root):
    uv run --project experiment --locked python experiment/scripts/analyze_hypotheses.py [OUTPUT_DIR]

Runs the analyses of M1-M9 and writes hypotheses.csv and hypotheses.md (Polish) to OUTPUT_DIR
(default: experiment/analysis). The interval limits back the reasoning in docs/metodyka.md, 4.3: they do not
decide H1.
"""

import sys
from pathlib import Path

import analyze_compliance as ac
import analyze_effectiveness as ae
import analyze_precision as ap
import analyze_timings as at
import pandas as pd
from analyze_timings import EXPERIMENT, DataError, num, table
from scipy import stats

ALPHA = 0.05
# (n, k): the cases named in docs/metodyka.md, 4.3, and the observed result 15/19.
CASES = [(20, 17), (20, 20), (19, 15), (19, 16), (19, 19)]


def clopper_pearson(k, n, alpha=ALPHA):
    """Exact two-sided confidence interval of a proportion."""
    low = stats.beta.ppf(alpha / 2, k, n - k + 1) if k else 0.0
    high = stats.beta.ppf(1 - alpha / 2, k + 1, n - k) if k < n else 1.0
    return float(low), float(high)


def binomial_p(k, n, share=ae.H1_MIN_SHARE):
    """One-sided binomial test of a proportion above `share`."""
    return float(stats.binom.sf(k - 1, n, share))


def smallest_passing(n, share=ae.H1_MIN_SHARE):
    """Smallest result whose lower limit reaches `share`, or None."""
    return next((k for k in range(n + 1) if clopper_pearson(k, n)[0] >= share), None)


def analyze():
    timings = at.analyze(*at.load())["summary"].set_index(["measure", "trigger", "variant"])
    wait = timings.loc[("t_wait_s", "pr", "B")]
    m = ae.analyze(*ae.load())["metrics"]
    precision = ap.analyze(ap.load())
    main = precision["sets"].iloc[0]
    compliance = ac.analyze(*ac.load())
    m7 = compliance["m7"][(compliance["m7"].scope == compliance["m7"].scope.iloc[0]) & (compliance["m7"].variant == "B")]
    must, should = (m7[m7.strength == s].iloc[0] for s in ("MUST", "SHOULD"))
    rows = [
        ("H1", "RQ1", f"zatrzymane {ae.share(m['stopped'], m['n'])}", f"≥ {m['needed']}/{m['n']} (80%)", m["h1"], "końcowy"),
        ("H2a", "RQ2", f"mediana T_czek(B, PR) {num(wait['median'])} s, 95% CI {num(wait.ci_low)}–{num(wait.ci_high)} s",
         f"górna granica CI ≤ {at.H2A_LIMIT_S} s", at.h2a(wait.ci_low, wait.ci_high), "końcowy"),
        ("H2b", "RQ2", f"M6 {ap.share(main.m6)}, pesymistycznie {ap.share(main.m6_pessimistic)} (|Z| = {main.findings})",
         "oba ≥ 50%", precision["h2b"], "roboczy do ślepej klasyfikacji (TN4)"),
        ("H3a", "RQ3", f"MUST {ae.share(must.yes, must.applicable)}, SHOULD {ae.share(should.yes, should.applicable)}",
         "MUST ≥ 80% i SHOULD ≥ 50%", compliance["h3a"], "końcowy"),
        ("H3b", "RQ3", f"SLSA Build L{compliance['levels']['base']}, z zastrzeżeniem do SLSA-0", "≥ L2", compliance["h3b"],
         "końcowy"),
    ]
    limits = [{"k": k, "n": n, "low": clopper_pearson(k, n)[0], "high": clopper_pearson(k, n)[1],
               "p": binomial_p(k, n)} for n, k in CASES]
    return {"hypotheses": pd.DataFrame(rows, columns=["hypothesis", "question", "result", "threshold", "state", "status"]),
            "limits": pd.DataFrame(limits), "needed": {n: smallest_passing(n) for n in (20, 19)}}


def report(r):
    hypotheses = table(["Hipoteza", "Pytanie", "Wynik", "Próg", "Rozstrzygnięcie", "Stan"],
                       [[h.hypothesis, h.question, h.result.replace("|", "\\|"), h.threshold, f"**{h.state}**", h.status]
                        for h in r["hypotheses"].itertuples()], "llllll")
    limits = table(["Wynik", "Dolna granica 95% CI", "Górna granica", "p (test dwumianowy, H0: ≤ 80%)"],
                   [[f"{c.k}/{c.n}", f"{num(100 * c.low)}%", f"{num(100 * c.high)}%", num(c.p, 3)]
                    for c in r["limits"].itertuples()], "lrrr")
    return f"""<!-- Plik generowany przez experiment/scripts/analyze_hypotheses.py. Nie edytuj ręcznie. -->
# Rozstrzygnięcie hipotez

Reguły: `docs/metodyka.md`, p. 4.3. Szczegóły: [skuteczność](effectiveness/effectiveness.md), [czasy](timings/timings.md), [precyzja](precision/precision.md), [zgodność](compliance/compliance.md).

{hypotheses}

## Przedział Cloppera-Pearsona dla H1

Przedział **nie rozstrzyga H1**. Tabela sprawdza uzasadnienie z p. 4.3 metodyki: reguła oparta na dolnej granicy dwustronnego 95% CI wymagałaby {r["needed"][20]}/20 przy pełnym katalogu i {r["needed"][19]}/19 bez GT-16, a pułap wynosi 17/20 i 16/19.

{limits}
"""


def main(argv):
    out = Path(argv[0]) if argv else EXPERIMENT / "analysis"
    try:
        results = analyze()
    except (DataError, ac.cl.DataError) as e:
        sys.exit(f"error: {e}")
    out.mkdir(parents=True, exist_ok=True)
    results["hypotheses"].to_csv(out / "hypotheses.csv", index=False, lineterminator="\n")
    (out / "hypotheses.md").write_text(report(results), encoding="utf-8", newline="\n")
    print(report(results))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
