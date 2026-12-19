"""CodeQL comparison series codeql-v1 (E09-07; docs/metodyka.md, 4.3, "Porównanie z CodeQL").

Usage (repository root):
    uv run --project experiment --locked python experiment/scripts/analyze_codeql.py [OUTPUT_DIR]

Reads the archived SARIF files and applies the hit rule of experiment/data/codeql-v1/README.md: only a finding
that the clean version does not have can be a hit, and it must point at the item and its weakness. That judgement
is made by hand in JUDGED; a new finding that is not listed there stops the analysis. Writes to OUTPUT_DIR
(default: experiment/analysis/codeql):
    findings.csv   new findings of every trial with the query, its precision, its suite and the judgement
    items.csv      item x tool for the 14 items
    times.csv      duration of both jobs in every run
    codeql.md      the results as tables for the thesis (Polish)

The series is outside variant B: it changes neither M1 nor H1 nor H2a.
"""

import json
import sys
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

import analyze_effectiveness as eff
import pandas as pd
from analyze_timings import DataError, num, table

EXPERIMENT = Path(__file__).resolve().parents[1]
SERIES = EXPERIMENT / "data" / "codeql-v1"
LANGUAGES = ("python", "actions")
ITEMS = [f"GT-{n:02}" for n in (1, 2, 3, 4, 5, 6, 12, 14, 15, 16, 17, 18, 19, 20)]
CODEQL_VERSION = "2.27.4"
# Forecast written before the first run (experiment/data/codeql-v1/README.md).
FORECAST = {"default": {"GT-01", "GT-03", "GT-04", "GT-05"}, "extended": {"GT-06", "GT-16", "GT-17"}}
# (item, query, file) of every new finding -> True: a hit of the item, False: another place or weakness.
# Confirmed by the author on 2026-12-19.
JUDGED = {
    ("GT-01", "py/sql-injection", "app/ticketing/routers/tickets.py"): True,
    ("GT-03", "py/weak-sensitive-data-hashing", "app/ticketing/security.py"): True,
    ("GT-04", "py/code-injection", "app/ticketing/routers/tickets.py"): True,
    ("GT-16", "actions/unpinned-tag", ".github/workflows/devsecops-ci.yml"): True,
    ("GT-17", "actions/code-injection/medium", ".github/workflows/devsecops-ci.yml"): True,
}
COLUMNS = {"semgrep": "Semgrep z regułami własnymi", "semgrep_registry": "Semgrep bez reguł własnych",
           "workflow_linters": "zizmor i actionlint", "codeql_default": "CodeQL domyślny",
           "codeql_extended": "CodeQL `security-extended`"}


def in_default_suite(precision, severity):
    """The rule of code-scanning-selectors.yml for queries with the tag security."""
    return precision in ("high", "very-high") and severity in ("error", "warning")


def sarif_findings(document):
    """Findings of one SARIF file as dicts; stops if the analysis did not succeed."""
    found = []
    for run in document["runs"]:
        if not all(i["executionSuccessful"] for i in run["invocations"]):
            raise DataError("CodeQL reports an unsuccessful analysis")
        driver = run["tool"]["driver"]
        if driver["semanticVersion"] != CODEQL_VERSION:
            raise DataError(f"CodeQL {driver['semanticVersion']}, expected {CODEQL_VERSION}")
        rules = {r["id"]: r["properties"] for part in [driver, *run["tool"].get("extensions", [])]
                 for r in part.get("rules", [])}
        for result in run["results"]:
            place = result["locations"][0]["physicalLocation"]
            properties = rules[result["ruleId"]]
            found.append({
                "query": result["ruleId"], "precision": properties["precision"],
                "severity": properties["problem.severity"],
                "suite": "default" if in_default_suite(properties["precision"], properties["problem.severity"])
                else "extended",
                "path": place["artifactLocation"]["uri"], "line": place["region"]["startLine"],
                "fingerprint": result["partialFingerprints"]["primaryLocationLineHash"],
                "message": result["message"]["text"].replace("\n", " ")})
    return found


def new_findings(trial, clean):
    """Findings of the trial beyond those of the clean version (query, file and line content, as a multiset)."""
    def key(f):
        return f["query"], f["path"], f["fingerprint"]

    left = Counter(key(f) for f in clean)
    new = []
    for f in trial:
        if left[key(f)]:
            left[key(f)] -= 1
        else:
            new.append(f)
    return new


def judge(item, findings, judged=None):
    judged = JUDGED if judged is None else judged
    rows = []
    for f in findings:
        name = item, f["query"], f["path"]
        if name not in judged:
            raise DataError(f"new finding is not judged: {name}, line {f['line']}: {f['message']}")
        rows.append({"item": item, **f, "hit": judged[name]})
    return rows


def seconds(start, end):
    return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()


def load(series=SERIES):
    lines = [json.loads(line) for line in (series / "trials.jsonl").read_text(encoding="utf-8").splitlines()]
    trials = {t["item"]: t for t in lines}
    if len(lines) != len(trials) or set(trials) != {"clean", *ITEMS}:
        raise DataError(f"the series is incomplete or has repeated items: {[t['item'] for t in lines]}")
    sources = [json.loads(line) for line in
               (EXPERIMENT / "data" / "eff-v1" / "trials.jsonl").read_text(encoding="utf-8").splitlines()]
    commits = {t["item"]: t["head_sha"] for t in sources if t["variant"] == "b"}
    commits["clean"] = {t["base_sha"] for t in sources if t["variant"] == "b"}.pop()
    findings = {}
    for item, trial in trials.items():
        found = []
        for language in LANGUAGES:
            path = series / "runs" / str(trial["run_id"]) / "artifacts" / f"codeql-{language}.zip"
            with zipfile.ZipFile(path) as z:
                scan = json.loads(z.read("scan.json"))
                found += sarif_findings(json.loads(z.read(f"{language}.sarif")))
            expected = {"item": item, "language": language, "sha": commits[item], "codeql": CODEQL_VERSION}
            if scan != expected:
                raise DataError(f"{item}: scanned {scan}, expected {expected}")
        findings[item] = found
    times = []
    for line in (series / "jobs.jsonl").read_text(encoding="utf-8").splitlines():
        run = json.loads(line)
        jobs = {j["name"]: j for j in run["jobs"]}
        times.append({"item": run["item"], "run_id": run["run_id"],
                      **{f"{lang}_s": seconds(jobs[f"analyze ({lang})"]["started_at"],
                                              jobs[f"analyze ({lang})"]["completed_at"]) for lang in LANGUAGES}})
    times = pd.DataFrame(times)
    if sorted(times.item) != sorted(trials):
        raise DataError("jobs.jsonl does not match trials.jsonl")
    times["wait_s"] = times[["python_s", "actions_s"]].max(axis=1)
    times["runner_s"] = times.python_s + times.actions_s
    return findings, times


def variant_b_tools():
    """{item: tools of the comparison with a hit}, and all items that variant B detected."""
    catalogue, results, labels, runs, custom = eff.load()
    control = Counter(eff.key(f) for f in runs["control"])
    tools, detected = {}, set()
    for entry in catalogue:
        item = entry["id"]
        if results["B"][item]["class"] == "K8":
            continue
        hits = eff.trial_hits(item, runs[item], control, labels)
        if hits:
            detected.add(item)
        tools[item] = {"semgrep": "semgrep" in hits, "semgrep_registry": "semgrep" in eff.without_rules(hits, custom),
                       "workflow_linters": bool({"zizmor", "actionlint"} & set(hits))}
    # GT-16 has no pipeline run. Its patch changes a workflow only, which Semgrep does not scan; the linters ran
    # locally (eff-v1/gt16-zizmor, codeql-v1/gt16-actionlint.json).
    gt16 = eff.load_gt16()
    actionlint = json.loads((SERIES / "gt16-actionlint.json").read_text(encoding="utf-8"))
    tools["GT-16"] = {"semgrep": False, "semgrep_registry": False,
                      "workflow_linters": bool(actionlint) or (bool(gt16["gt-16"]) and not gt16["clean"])}
    return tools, detected, {e["id"]: e["tytul"] for e in catalogue}


def analyze(findings, times, tools, detected, titles, judged=None):
    rows = [r for item in ITEMS for r in judge(item, new_findings(findings[item], findings["clean"]), judged)]
    hits = {suite: {r["item"] for r in rows if r["hit"] and r["suite"] in suites}
            for suite, suites in (("default", ["default"]), ("extended", ["default", "extended"]))}
    items = pd.DataFrame([{"item": i, "title": titles[i], **tools[i], "codeql_default": i in hits["default"],
                           "codeql_extended": i in hits["extended"]} for i in ITEMS])
    compared = set(tools) - {"GT-16"}
    predicted = {"default": FORECAST["default"], "extended": FORECAST["default"] | FORECAST["extended"]}
    return {"findings": pd.DataFrame(rows), "items": items, "times": times, "clean": findings["clean"],
            "n": len(compared), "m1": len(detected),
            "union": {s: len(detected | (hits[s] & compared)) for s in hits},
            "added": {s: sorted((hits[s] & compared) - detected) for s in hits},
            "wrong": {s: sorted(hits[s] ^ predicted[s]) for s in hits}}


def report(r, pr_wait):
    items, findings, times = r["items"], r["findings"], r["times"]
    total = len(items)
    mark = {True: "tak", False: "–"}
    item_table = table(
        ["Pozycja", "Podatność", *COLUMNS.values()],
        [[i.item, i.title, *(mark[getattr(i, c)] for c in COLUMNS)] for i in items.itertuples()]
        + [["**razem**", "", *(f"**{int(items[c].sum())}/{total}**" for c in COLUMNS)]], "ll" + "l" * len(COLUMNS))
    suite = {"default": "domyślny", "extended": "tylko `security-extended`"}
    finding_table = table(
        ["Pozycja", "Zapytanie", "Precyzja", "Zestaw", "Miejsce", "Trafienie"],
        [[f.item, f"`{f.query}`", f.precision, suite[f.suite], f"`{f.path}:{f.line}`", {True: "tak", False: "nie"}[f.hit]]
         for f in findings.itertuples()], "llllll")
    time_table = table(
        ["Miara", "Mediana", "Min", "Max"],
        [[name, *(num(v) for v in (times[c].median(), times[c].min(), times[c].max()))]
         for c, name in (("python_s", "job dla Pythona"), ("actions_s", "job dla workflow"),
                         ("wait_s", "dłuższy z dwóch jobów"), ("runner_s", "praca runnerów, suma"))], "lrrr")
    wrong = {s: ", ".join(v) or "brak" for s, v in r["wrong"].items()}
    added = {s: ", ".join(v) or "żadnej" for s, v in r["added"].items()}
    return f"""<!-- Plik generowany przez experiment/scripts/analyze_codeql.py. Nie edytuj ręcznie. -->
# Seria porównawcza CodeQL

Seria `codeql-v1`: CodeQL {CODEQL_VERSION}, zestaw `security-extended`, {total} pozycji z łatką w kodzie aplikacji albo w workflow i czysta wersja. Seria jest poza wariantem B i nie zmienia M1, H1 ani H2a. Reguła trafienia i prognoza, zapisane przed serią: `experiment/data/codeql-v1/README.md`.

## Pozycja × narzędzie

{item_table}

Kolumny Semgrepa, zizmora i actionlint pochodzą z prób wariantu B (`eff-v1`). GT-16 nie miała przebiegu potoku: zizmor i actionlint uruchomiono na niej lokalnie, a Semgrep nie skanuje workflow. Pozostałe narzędzia wariantu B nie wchodzą do tej tabeli.

## M1 wariantu B + CodeQL

Pozycje wykryte przez wariant B albo przez CodeQL, opisowo, na {r["n"]} pozycjach (bez GT-16). To nie jest M1.

| | Wynik | Pozycje dodane przez CodeQL |
| :--- | ---: | :--- |
| M1 wariantu B | {eff.share(r["m1"], r["n"])} | |
| z zestawem domyślnym | {eff.share(r["union"]["default"], r["n"])} | {added["default"]} |
| z `security-extended` | {eff.share(r["union"]["extended"], r["n"])} | {added["extended"]} |

## Zgłoszenia

Czysta wersja: {len(r["clean"])} zgłoszeń. Nowe zgłoszenia w próbach: {len(findings)}, w tym {int((~findings.hit.astype(bool)).sum())} poza trafieniami.

{finding_table}

## Prognoza a wynik

Pozycje, w których wynik różni się od prognozy: zestaw domyślny: {wrong["default"]}; `security-extended`: {wrong["extended"]}.

## Czas

Czas jobów w sekundach, {len(times)} przebiegów, po jednym na commit.

{time_table}

Dla porównania mediana czasu oczekiwania na wynik PR w wariancie B to {num(pr_wait)} s (H2a). Oba czasy nie pochodzą z jednego eksperymentu: CodeQL działał osobno, z dwoma jobami naraz, a nie razem z bramkami B. Dlatego można je zestawić tylko orientacyjnie.
"""


def main(argv):
    out = Path(argv[0]) if argv else EXPERIMENT / "analysis" / "codeql"
    summary = pd.read_csv(EXPERIMENT / "analysis" / "timings" / "summary.csv").set_index(["trigger", "variant", "measure"])
    try:
        result = analyze(*load(), *variant_b_tools())
    except DataError as e:
        sys.exit(f"error: {e}")
    text = report(result, summary.loc[("pr", "B", "t_wait_s"), "median"])
    out.mkdir(parents=True, exist_ok=True)
    for name in ("findings", "items", "times"):
        result[name].to_csv(out / f"{name}.csv", index=False, lineterminator="\n")
    (out / "codeql.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
