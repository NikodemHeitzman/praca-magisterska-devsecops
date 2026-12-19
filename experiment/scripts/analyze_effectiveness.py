"""Effectiveness of the variants: metrics M1, M2, M3, M9 and the rule of H1 (E09-07; docs/metodyka.md, 3.2, 4.2, 4.3).

Usage (repository root):
    uv run --project experiment --locked python experiment/scripts/analyze_effectiveness.py [OUTPUT_DIR]

Derives the class of every variant B trial (experiment/PROTOCOL.md, 3.3) from findings.json of the
archived runs and the labels in experiment/results/triage.csv, and stops if a class differs from the one
confirmed by the author (experiment/results/B/items.csv) or if the audit contradicts a trial. Writes to
OUTPUT_DIR (default: experiment/analysis/effectiveness):
    items.csv          one row per catalogue item: result in A and B, tools that hit it, audit, stage
    groups.csv         M1 and M3 per group of the catalogue
    tools.csv          item x tool: blocking, below_threshold or empty
    effectiveness.md   the results as tables for the thesis (Polish)

GT-16 (class K8, rejected by the platform in both variants) is outside the comparison: |K| = 19.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
import triage
import yaml
from analyze_timings import DataError, num, table

EXPERIMENT = Path(__file__).resolve().parents[1]
SERIES = EXPERIMENT / "data" / "eff-v1"
CONTROL_B = "48157746542"
H1_MIN_SHARE = 0.8
# Hits below the threshold of a gate are outside triage.csv (docs/metodyka.md, 3.3, point 1). Every new
# finding of that kind has to be judged: a hit is listed here, anything else stops the analysis.
BELOW_THRESHOLD_HITS = {("GT-01", "bandit", "B608")}
# Semgrep names a rule from a local directory after the directory.
CUSTOM_RULE_PREFIX = "semgrep-rules."
GROUPS = {"kod": "kod", "zaleznosci": "zależności", "kontener": "kontener", "iac": "IaC",
          "konfiguracja-web": "konfiguracja web", "workflow": "workflow"}
TOOLS = {"gitleaks": "Gitleaks", "semgrep": "Semgrep", "bandit": "Bandit", "pip-audit": "pip-audit",
         "checkov": "Checkov", "trivy-config": "Trivy (IaC)", "hadolint": "hadolint",
         "trivy-image": "Trivy (obraz)", "zap": "OWASP ZAP", "zizmor": "zizmor", "actionlint": "actionlint"}
CLASS_NAMES = {"Z1": "zatrzymana z trafieniem", "Z2": "wykryta, niezatrzymana",
               "Z3": "zatrzymana bez trafienia", "Z4": "niewykryta", "K8": "zablokowana przez platformę"}


def custom_rules(repository):
    """Names, as reported in findings.json, of the rules marked `custom_rule: true`."""
    rules = [r for f in sorted((repository / "semgrep-rules").glob("*.yaml"))
             for r in yaml.safe_load(f.read_text(encoding="utf-8"))["rules"]]
    if not all(r.get("metadata", {}).get("custom_rule") is True for r in rules):
        raise DataError("a rule in semgrep-rules/ is not marked custom_rule: true")
    return {CUSTOM_RULE_PREFIX + r["id"] for r in rules}


def key(finding):
    return finding["tool"], finding["rule"], finding["package"] or finding["path"]


def trial_hits(item, findings, control, labels):
    """{tool: {rule: status}} of the hits of the item among the findings of its trial."""
    hits = {}
    counts = Counter(key(f) for f in findings)
    for f in findings:
        if f["status"] == "blocking":
            if key(f) not in labels:
                raise DataError(f"{item}: blocking finding has no label in triage.csv: {key(f)}")
            hit = labels[key(f)] == item
        elif f["status"] == "below_threshold" and counts[key(f)] > control[key(f)]:
            if f["tool"] == "trivy-image":
                continue  # CVE below the threshold in packages of another version; no effect on M1
            hit = (item, f["tool"], f["rule"]) in BELOW_THRESHOLD_HITS
            if not hit:
                raise DataError(f"{item}: new finding below the threshold is not classified: {key(f)}")
        else:
            continue
        if hit:
            rules = hits.setdefault(f["tool"], {})
            if rules.get(f["rule"]) != "blocking":
                rules[f["rule"]] = f["status"]
    return hits


def trial_class(stopped, hits):
    """Class of a variant B trial, experiment/PROTOCOL.md, 3.3."""
    blocking = any(s == "blocking" for rules in hits.values() for s in rules.values())
    if stopped:
        return "Z1" if blocking else "Z3"
    if blocking:
        raise DataError("a run with a blocking hit succeeded")
    return "Z2" if hits else "Z4"


def without_rules(hits, rules):
    kept = {t: {r: s for r, s in found.items() if r not in rules} for t, found in hits.items()}
    return {t: found for t, found in kept.items() if found}


def load_gt16(series=SERIES):
    """Local zizmor scan of GT-16, which no pipeline run could make: {name: [(rule, severity, confidence)]}."""
    return {name: [(f["ident"], f["determinations"]["severity"], f["determinations"]["confidence"])
                   for f in json.loads((series / "gt16-zizmor" / f"{name}.json").read_text(encoding="utf-8"))]
            for name in ("clean", "gt-16")}


def expected_detectors(catalogue, tools):
    """Detectors assumed in the catalogue before the experiment that did not hit, and hits of other tools."""
    rows = []
    actual = tools.set_index("item")
    for entry in catalogue:
        if entry["id"] not in actual.index:
            continue
        expected = {d["narzedzie"] for d in entry["oczekiwany_detektor"] or []}
        # The catalogue says "Trivy" for both of its scans.
        found = {TOOLS[t].split(" (")[0] for t in TOOLS if actual.loc[entry["id"], t]}
        if expected != found:
            rows.append({"item": entry["id"], "missing": sorted(expected - found), "extra": sorted(found - expected)})
    return rows


def load(experiment=EXPERIMENT):
    catalogue = yaml.safe_load((experiment / "ground-truth.yaml").read_text(encoding="utf-8"))["pozycje"]
    results = {}
    for variant in "AB":
        with open(experiment / "results" / variant / "items.csv", encoding="utf-8", newline="") as f:
            results[variant] = {r["item"]: r for r in csv.DictReader(f)}
    labels = {}
    for row in triage.read_sheet(experiment / "results" / "triage.csv"):
        if row["status"] == "blocking":  # value: the catalogue item, or the class of a finding outside it
            name, label = (row["tool"], row["rule"], row["location"].split("::")[0]), row["item"] or row["class"]
            if labels.setdefault(name, label) != label:
                raise DataError(f"{name} has two different labels")
    series = experiment / "data" / "eff-v1"
    runs = {trial: findings for trial, _, findings in triage.load_runs(series, CONTROL_B)}
    return catalogue, results, labels, runs, custom_rules(experiment.parent)


def analyze(catalogue, results, labels, runs, custom):
    control = Counter(key(f) for f in runs["control"])
    rows, hits_of = [], {}
    for entry in catalogue:
        item = entry["id"]
        a, b = results["A"][item], results["B"][item]
        row = {"item": item, "title": entry["tytul"], "group": entry["grupa"], "cwe": entry["cwe"],
               "in_scope": entry["w_zasiegu_narzedzi"]}
        if b["class"] == "K8":
            if {a["trial_conclusion"], b["trial_conclusion"]} != {"startup_failure"}:
                raise DataError(f"{item}: class K8, but a job started")
            rows.append(row | {"result_a": "K8", "class_b": "K8", "class_b_no_custom": "K8"})
            continue
        if a["trial_conclusion"] != "success":
            raise DataError(f"{item}: the trial of variant A did not succeed")
        if b["trial_conclusion"] not in ("success", "failure"):
            raise DataError(f"{item}: trial B ended with {b['trial_conclusion']}")
        stopped = b["trial_conclusion"] == "failure"
        blocking = [f for f in runs[item] if f["status"] == "blocking"]
        if stopped != bool(blocking):
            raise DataError(f"{item}: conclusion {b['trial_conclusion']}, {len(blocking)} blocking findings")
        hits = hits_of[item] = trial_hits(item, runs[item], control, labels)
        found = trial_class(stopped, hits)
        if found != b["class"]:
            raise DataError(f"{item}: class {found} from the data, {b['class']} confirmed by the author")
        reduced = without_rules(hits, custom)
        still_stopped = any(f["rule"] not in custom for f in blocking)
        reached = {"A": True, "B": found != "Z1"}
        for variant, result in (("A", a), ("B", b)):
            if (result["audit_r1"] == "present") != reached[variant]:
                raise DataError(f"{item}, variant {variant}: the audit contradicts the trial")
        rows.append(row | {
            "result_a": "passed", "class_b": found, "class_b_no_custom": trial_class(still_stopped, reduced),
            "detected_b": bool(hits), "reached_a": reached["A"], "reached_b": reached["B"],
            "false_alarm_only": stopped and all(labels[key(f)] == "Z_FP" for f in blocking),
            "stage_a": "audit" if a["audit_r2_hit"] == "yes" else "none",
            "stage_b": "PR" if hits else "audit" if b["audit_r2_hit"] == "yes" else "none",
            "tools_b": "; ".join(TOOLS[t] for t in TOOLS if t in hits)})
    items = pd.DataFrame(rows)
    compared = items[items.class_b != "K8"]
    in_scope = compared[compared.in_scope]

    groups = pd.DataFrame([
        {"group": g, "items": len(part), "detected_b": int(part.detected_b.sum()),
         "reached_a": int(part.reached_a.sum()), "reached_b": int(part.reached_b.sum()),
         **{f"stage_{v}_{s}": int((part[f"stage_{v}"] == s).sum())
            for v in "ab" for s in ("PR", "audit", "none")}}
        for g in GROUPS for part in [compared[compared.group == g]]])

    def status(item, tool):
        found = hits_of[item].get(tool, {}).values()
        return "blocking" if "blocking" in found else "below_threshold" if found else ""

    tools = pd.DataFrame([{"item": i, **{t: status(i, t) for t in TOOLS}} for i in compared.item])
    stopped = compared.class_b == "Z1"
    blocked = compared.class_b.isin(["Z1", "Z3"])
    metrics = {
        "n": len(compared), "n_scope": len(in_scope),
        "m1": int(compared.detected_b.sum()), "m1_scope": int(in_scope.detected_b.sum()),
        "m3_a": int(compared.reached_a.sum()), "m3_b": int(compared.reached_b.sum()),
        "stopped": int(stopped.sum()),
        "stopped_no_custom": int((compared.class_b_no_custom == "Z1").sum()),
        "needed": min(k for k in range(len(compared) + 1) if k / len(compared) >= H1_MIN_SHARE),
        "n_blocked": int(blocked.sum()), "n_false_alarm": int(compared.false_alarm_only.sum())}
    metrics["h1"] = "potwierdzona" if metrics["stopped"] >= metrics["needed"] else "odrzucona"
    metrics["h1_no_custom"] = "potwierdzona" if metrics["stopped_no_custom"] >= metrics["needed"] else "odrzucona"
    return {"items": items, "groups": groups, "tools": tools, "metrics": metrics,
            "detectors": expected_detectors(catalogue, tools)}


def tool_summary(tools):
    """Items hit by each tool, and items that no other tool hit."""
    detected = tools.set_index("item") != ""
    blocked = tools.set_index("item") == "blocking"
    alone = detected[detected.sum(axis=1) == 1]
    only_blocker = blocked[blocked.sum(axis=1) == 1]
    return pd.DataFrame({"detected": detected.sum(), "blocked": blocked.sum(), "alone": alone.sum(),
                         "only_blocker": only_blocker.sum()})


def share(k, n):
    return f"{k}/{n} ({num(100 * k / n)}%)"


def report(r, gt16):
    m, items = r["metrics"], r["items"]
    compared = items[items.class_b != "K8"]
    stage = {"PR": "PR", "audit": "audyt", "none": "–"}
    yes = {True: "tak", False: "nie"}
    item_rows = [
        [i.item, i.title, GROUPS[i.group], "K8" if i.class_b == "K8" else "przepuszczona", i.class_b,
         "–" if i.class_b == "K8" else i.tools_b or "–",
         *(["poza porównaniem"] * 2 if i.class_b == "K8" else [yes[i.reached_a], yes[i.reached_b]])]
        for i in items.itertuples()]
    item_table = table(["Pozycja", "Podatność", "Grupa", "Próba A", "Klasa B", "Narzędzia z trafieniem (B)",
                        "Na produkcji A", "Na produkcji B"], item_rows, "llllllll")
    group_table = table(
        ["Grupa", "Pozycje", "Wykryte w B (M1_g)", "Na produkcji A", "Na produkcji B"],
        [[GROUPS[g.group], g.items, share(g.detected_b, g.items), f"{g.reached_a}/{g.items}", f"{g.reached_b}/{g.items}"]
         for g in r["groups"].itertuples()], "lrrrr")
    stages = r["groups"].set_index("group")
    stage_table = table(
        ["Grupa", "A: PR", "A: audyt", "A: niewykryte", "B: PR", "B: audyt", "B: niewykryte"],
        [[GROUPS[g], *(int(stages.loc[g, f"stage_{v}_{s}"]) for v in "ab" for s in stage)] for g in GROUPS]
        + [["**razem**", *(int(stages[f"stage_{v}_{s}"].sum()) for v in "ab" for s in stage)]], "lrrrrrr")
    tool_table = table(
        ["Narzędzie", "Pozycje z trafieniem", "Zablokowane pozycje", "Trafione tylko przez to narzędzie",
         "Zablokowane tylko przez to narzędzie"],
        [[TOOLS[t], s.detected, s.blocked, s.alone, s.only_blocker]
         for t, s in tool_summary(r["tools"]).sort_values(["detected", "alone"], ascending=False, kind="stable").iterrows()],
        "lrrrr")
    detected = r["tools"].set_index("item") != ""
    overlap = detected.sum(axis=1).value_counts()
    changed = compared[(compared.class_b == "Z1") & (compared.class_b_no_custom != "Z1")].item
    missed = compared[compared.class_b != "Z1"]
    missed_scope = ", ".join(missed[missed.in_scope].item) or "brak"
    missed_other = ", ".join(missed[~missed.in_scope].item) or "brak"
    classes = Counter(compared.class_b)
    detector_table = table(["Pozycja", "Oczekiwany, bez trafienia", "Trafił, choć nieoczekiwany"],
                           [[d["item"], ", ".join(d["missing"]) or "–", ", ".join(d["extra"]) or "–"]
                            for d in r["detectors"]], "lll")
    if gt16["clean"] or not gt16["gt-16"]:
        raise DataError("the local zizmor scan does not separate GT-16 from the clean version")
    gt16_hits = ", ".join(f"`{rule}` (ważność {severity}, pewność {confidence})"
                          for rule, severity, confidence in gt16["gt-16"])

    return f"""<!-- Plik generowany przez experiment/scripts/analyze_effectiveness.py. Nie edytuj ręcznie. -->
# Skuteczność: M1, M2, M3, M9 i H1

Seria `eff-v1`: 20 pozycji katalogu, każda w osobnej próbie w A i w B. Porównanie obejmuje {m["n"]} pozycji, bo GT-16 odrzuciła platforma GitHub w obu wariantach (klasa K8). Definicje: `docs/metodyka.md`, p. 3.2. Reguły: p. 4.3.

| Metryka | A | B |
| :--- | ---: | ---: |
| M1, wykrywalność na wszystkich pozycjach porównania | 0/{m["n"]} (0%) | {share(m["m1"], m["n"])} |
| M1_z, wykrywalność w zasięgu narzędzi | 0/{m["n_scope"]} (0%) | {share(m["m1_scope"], m["n_scope"])} |
| M3, dotarło na produkcję | {share(m["m3_a"], m["n"])} | {share(m["m3_b"], m["n"])} |
| M9, zablokowane próby (N_blok) | 0 | {m["n_blocked"]} |
| M9, w tym tylko przez fałszywe alarmy (N_FP) | 0 | {m["n_false_alarm"]} |

M1 w A wynosi 0 z konstrukcji, bo potok A nie ma skanerów. M9 zależy od klasyfikacji zgłoszeń, której ponowna, ślepa ocena (TN4) jest jeszcze do wykonania, najwcześniej 2027-01-02.

**H1: {m["h1"]}.** Wariant B zatrzymał {share(m["stopped"], m["n"])} pozycji, a reguła wymaga co najmniej {m["needed"]}/{m["n"]} (80%). Niezatrzymane pozycje w zasięgu narzędzi: {missed_scope}. Niezatrzymane pozycje poza zasięgiem narzędzi: {missed_other}.

**Bez reguł własnych Semgrepa** (opisowo): {share(m["stopped_no_custom"], m["n"])}. Reguły własne decydują o pozycjach {", ".join(changed)}.

## Wynik pozycja po pozycji

{item_table}

Klasy B: {", ".join(f"{c} ({CLASS_NAMES[c]}): {classes.get(c, 0)}" for c in ("Z1", "Z2", "Z3", "Z4"))}. Audyt działającego środowiska potwierdził wynik próby dla wszystkich {m["n"]} pozycji w obu wariantach.

**GT-16 poza porównaniem.** Lokalny skan zizmorem (wersja i opcje bramki, tryb offline) zgłasza na łatce {gt16_hits}, a na czystej wersji nic. Bramka `workflow-lint` wykryłaby więc tę pozycję, gdyby platforma dopuściła przebieg. Wynik nie wchodzi do M1 ani H1. Dane: `experiment/data/eff-v1/gt16-zizmor/`.

## Grupy podatności

{group_table}

![Wykrywalność według grup](fig-groups.svg)

## Etap wykrycia (M2)

Liczba pozycji według najwcześniejszego etapu, na którym narzędzie samo zgłosiło podatność. Etap „main przed wdrożeniem” nie występuje, bo potok main nie ma kontroli, których nie ma potok PR.

{stage_table}

## Narzędzia i ich nakładanie się

{tool_table}

Pozycje wykryte przez jedno narzędzie: {overlap.get(1, 0)}, przez dwa: {overlap.get(2, 0)}, przez trzy: {overlap.get(3, 0)}. Narzędzia bez trafienia nie są zbędne na tej podstawie: katalog nie zawiera pozycji dla każdej reguły.

Różnice względem detektorów założonych w katalogu przed eksperymentem (pozostałe pozycje bez różnic):

{detector_table}

![Trafienia narzędzi](fig-tools.svg)
"""


def main(argv):
    out = Path(argv[0]) if argv else EXPERIMENT / "analysis" / "effectiveness"
    try:
        results = analyze(*load())
        text = report(results, load_gt16())
    except DataError as e:
        sys.exit(f"error: {e}")
    out.mkdir(parents=True, exist_ok=True)
    for name in ("items", "groups", "tools"):
        results[name].to_csv(out / f"{name}.csv", index=False, lineterminator="\n")
    (out / "effectiveness.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
