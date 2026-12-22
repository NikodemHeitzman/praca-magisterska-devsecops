"""Compliance: metrics M7 and M8 with the rules of H3a and H3b (E09-07; docs/metodyka.md, 3.2, 4.2, 4.3).

Usage (repository root):
    uv run --project experiment --locked python experiment/scripts/analyze_compliance.py [OUTPUT_DIR]

M7 comes from the ratings approved by the author (experiment/results/compliance.csv, counted by compliance.py).
M8 comes from the requirement table in docs/ocena-slsa.md; the saved `gh attestation verify` result is checked
against the claims that the table makes about it. Writes to OUTPUT_DIR (default: experiment/analysis/compliance):
    m7.csv           M7 and M7' for every reported scope
    changes.csv      items rated differently in A and B
    risks.csv        coverage per risk of the OWASP Top 10 CI/CD
    slsa.csv         requirements of the SLSA Build track with the state in B
    compliance.md    the results as tables for the thesis (Polish)
"""

import json
import re
import sys
from pathlib import Path

import compliance as cl
import pandas as pd
from analyze_timings import EXPERIMENT, DataError, num, table

H3B_MIN = 2
STATES = {"✓": "met", "◐": "reserved", "✗": "unmet"}
# Variant A has no provenance (docs/ocena-slsa.md, "Wariant A: L0").
A_UNMET = {"SLSA-P3", "SLSA-B1"}
# Names from the document (docs/notes/owasp-devsecops.md), not translated.
RISKS = {1: "Insufficient Flow Control Mechanisms", 2: "Inadequate Identity and Access Management",
         3: "Dependency Chain Abuse", 4: "Poisoned Pipeline Execution", 5: "Insufficient PBAC",
         6: "Insufficient Credential Hygiene", 7: "Insecure System Configuration",
         8: "Ungoverned Usage of 3rd Party Services", 9: "Improper Artifact Integrity Validation",
         10: "Insufficient Logging and Visibility"}


def missing_items(counts, threshold):
    """How many more items would have to be rated `yes` to reach the threshold."""
    yes, _, _, total = counts
    return next(k for k in range(total + 1) if (yes + k) / total >= threshold)


def read_slsa(text):
    """Rows of the requirement table of variant B: id, requirement, level, mandatory, state."""
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 5 and re.fullmatch(r"SLSA-\w+", cells[0]):
            level = re.fullmatch(r"L([123])( \(SHOULD\))?", cells[2])
            if not level or cells[3] not in STATES:
                raise DataError(f"{cells[0]}: cannot read level {cells[2]!r} or state {cells[3]!r}")
            rows.append({"id": cells[0], "requirement": cells[1], "level": int(level[1]),
                         "mandatory": not level[2], "state": STATES[cells[3]]})
    if len(rows) != 15 or len({r["id"] for r in rows}) != 15:
        raise DataError(f"expected 15 SLSA requirements, found {len(rows)}")
    return rows


def slsa_level(rows, met):
    """Highest level whose mandatory requirements, and those of every lower level, are met."""
    level = 0
    while level < 3 and all(met(r) for r in rows if r["mandatory"] and r["level"] == level + 1):
        level += 1
    return level


def check_attestation(path):
    """The saved verification result supports SLSA-P3, B1, B2 and B4."""
    results = json.loads(path.read_text(encoding="utf-8"))
    if len(results) != 1:
        raise DataError(f"{path.name}: expected one attestation, found {len(results)}")
    result = results[0]["verificationResult"]
    certificate, statement = result["signature"]["certificate"], result["statement"]
    checks = {
        "provenance predicate": statement["predicateType"] == "https://slsa.dev/provenance/v1",
        "subject digest": re.fullmatch(r"[0-9a-f]{64}", statement["subject"][0]["digest"]["sha256"]),
        "hosted runner": certificate["runnerEnvironment"] == "github-hosted",
        "signed by attest.yml": "/.github/workflows/attest.yml@" in certificate["buildSignerURI"],
        "transparency log": any(t["type"] == "Tlog" for t in result["verifiedTimestamps"])}
    failed = [name for name, ok in checks.items() if not ok]
    if failed:
        raise DataError(f"{path.name}: {', '.join(failed)}")
    return statement["subject"][0]["digest"]["sha256"]


def load(experiment=EXPERIMENT):
    rows = cl.read_rows(experiment / "results" / "compliance.csv")
    cl.validate(rows)
    slsa = read_slsa((experiment.parent / "docs" / "ocena-slsa.md").read_text(encoding="utf-8"))
    return rows, slsa, check_attestation(experiment / "data" / "compliance" / "attestation-b.json")


def risks_of(row):
    return {int(a or b) for a, b in re.findall(r"CICD-SEC-(\d+)|CICD(\d+)\.", row["cicd_sec"])}


def analyze(rows, slsa, digest):
    m7 = []
    for name, sub, field, bound in cl.scenarios(rows):
        for variant in "ab":
            for strength in cl.THRESHOLDS:
                counts = cl.coverage(sub, variant, strength, bound, field)
                value, with_partial = cl.m7(counts)
                m7.append({"scope": name.strip("*"), "variant": variant.upper(), "strength": strength,
                           **dict(zip(("yes", "partial", "no", "applicable"), counts, strict=True)),
                           "m7": value, "m7_partial": with_partial, "thresholds_met": cl.h3a(sub, variant, bound, field)})
    applicable = [r for r in rows if r["source"] != cl.EXCLUDED and r["applicability"] != "N"]
    changes = [{"item": r["id"], "strength": r["strength"], "requirement": r["requirement"], "a": r["a"], "b": r["b"],
                "better": "B" if cl.RATINGS[r["b"]] > cl.RATINGS[r["a"]] else "A"}
               for r in applicable if r["a"] != r["b"]]
    risks = [{"risk": f"CICD-SEC-{n}", "name": name, "items": len(part),
              **{f"{v}_{k}": sum(r[v] == k for r in part) for v in "ab" for k in ("yes", "partial", "no")}}
             for n, name in RISKS.items() for part in [[r for r in applicable if n in risks_of(r)]]]
    sources = [{"source": title, **{f"{v}_{s}": cl.coverage(part, v, s) for v in "ab" for s in cl.THRESHOLDS}}
               for key, title in cl.SOURCES for part in [[r for r in applicable if r["source"] == key]]]
    levels = {"all": slsa_level(slsa, lambda r: r["state"] != "unmet"),
              "base": slsa_level(slsa, lambda r: r["state"] == "met" or r["id"] == "SLSA-0"),
              "strict": slsa_level(slsa, lambda r: r["state"] == "met"),
              "A": slsa_level(slsa, lambda r: r["id"] not in A_UNMET)}
    return {"m7": pd.DataFrame(m7), "changes": pd.DataFrame(changes), "risks": pd.DataFrame(risks), "sources": sources,
            "slsa": pd.DataFrame(slsa), "levels": levels, "digest": digest,
            "missing": {s: missing_items(cl.coverage(applicable, "b", s), t) for s, t in cl.THRESHOLDS.items()},
            "h3a": "potwierdzona" if cl.h3a(applicable, "b") else "odrzucona",
            "h3b": "potwierdzona" if levels["base"] >= H3B_MIN else "odrzucona"}


def share(value):
    return f"{num(100 * value)}%"


def report(r):
    m7 = r["m7"].set_index(["scope", "variant", "strength"])
    main = next(iter(r["m7"].scope))

    def value(scope, variant, strength):
        row = m7.loc[(scope, variant, strength)]
        return f"{row.yes}/{row.applicable} ({share(row.m7)})"

    main_table = table(
        ["Wariant", "Moc", "Spełniona", "Częściowo", "Niespełniona", "M7", "M7′ (opisowo)", "Próg H3a"],
        [[v, s, row.yes, row.partial, row.no, f"{row.yes}/{row.applicable} ({share(row.m7)})", share(row.m7_partial),
          f"≥ {share(cl.THRESHOLDS[s])}"] for v in "BA" for s in cl.THRESHOLDS for row in [m7.loc[(main, v, s)]]],
        "llrrrrrr")
    scope_table = table(
        ["Zakres", "B, MUST", "B, SHOULD", "Progi w B", "A, MUST", "A, SHOULD"],
        [[scope, value(scope, "B", "MUST"), value(scope, "B", "SHOULD"),
          "osiągnięte" if m7.loc[(scope, "B", "MUST")].thresholds_met else "nieosiągnięte",
          value(scope, "A", "MUST"), value(scope, "A", "SHOULD")] for scope in r["m7"].scope.unique()], "lrrlrr")

    def part(counts):
        return f"{counts[0]}/{counts[3]}" if counts[3] else "–"

    source_table = table(
        ["Źródło", "A, MUST", "B, MUST", "A, SHOULD", "B, SHOULD"],
        [[s["source"], *(part(s[f"{v}_{m}"]) for m in cl.THRESHOLDS for v in "ab")] for s in r["sources"]], "lrrrr")
    risk_table = table(
        ["Ryzyko", "Pozycje", "A: spełnione", "A: częściowo", "B: spełnione", "B: częściowo", "B: niespełnione"],
        [[f"{x.risk}, {x.name}", x.items, x.a_yes, x.a_partial, x.b_yes, x.b_partial, x.b_no]
         for x in r["risks"].itertuples(index=False)],
        "lrrrrrr")
    change_table = table(
        ["Pozycja", "Moc", "Wymaganie", "A", "B"],
        [[c.item, c.strength, c.requirement.replace("|", "\\|"), cl.LABELS[c.a], cl.LABELS[c.b]]
         for c in r["changes"].itertuples()], "lllll")
    states = {"met": "spełnione", "reserved": "spełnione z zastrzeżeniem", "unmet": "niespełnione"}
    slsa_table = table(
        ["ID", "Wymaganie", "Poziom", "Stan w B"],
        [[s.id, s.requirement, f"L{s.level}" + ("" if s.mandatory else " (SHOULD)"), states[s.state]]
         for s in r["slsa"].itertuples()], "llll")
    worse = r["changes"][r["changes"].better == "A"].item.tolist()
    levels = r["levels"]
    return f"""<!-- Plik generowany przez experiment/scripts/analyze_compliance.py. Nie edytuj ręcznie. -->
# Zgodność: M7, M8, H3a i H3b

Oceny zatwierdził autor 2026-12-19 (E09-06). Dowód przy każdej pozycji: `experiment/results/compliance.md`, a dla SLSA `docs/ocena-slsa.md`. Definicje: `docs/metodyka.md`, p. 3.2. Reguły: p. 4.3.

**H3a: {r["h3a"]}.** Wariant B spełnia {value(main, "B", "MUST")} pozycji MUST (próg 80%) i {value(main, "B", "SHOULD")} pozycji SHOULD (próg 50%). Do progu SHOULD brakuje pozycji: {r["missing"]["SHOULD"]}.

**H3b: {r["h3b"]}.** Wariant B osiąga SLSA Build L{levels["base"]}, jeśli przyjąć wymaganie SLSA-0 z zastrzeżeniem Z5, jak zdecydował autor. Przy przyjęciu wszystkich zastrzeżeń (własna ocena wymagań, `docs/ocena-slsa.md`) jest to L{levels["all"]}. Wariant A: L{levels["A"]}, bo nie tworzy provenance.

## Pokrycie listy kontrolnej (M7)

{main_table}

M7′ dolicza 0,5 za ocenę „częściowo” i nie rozstrzyga hipotezy.

![Pokrycie listy kontrolnej](fig-coverage.svg)

### Wrażliwość wyniku

{scope_table}

Pozycje sporne mają drugą ocenę, której też da się bronić. Wynik H3a zależy od nich: na korzyść B osiąga oba progi, na niekorzyść żadnego.

### Źródła pozycji

{source_table}

### Ryzyka OWASP Top 10 CI/CD

Jedna pozycja może należeć do kilku ryzyk, a pozycje bez przypisanego ryzyka nie są tu liczone, więc kolumny nie sumują się do całej listy.

{risk_table}

### Co zmienia wariant B

Pozycje z inną oceną w A i w B: {len(r["changes"])}. Gorzej w B: {", ".join(worse) or "brak"}.

{change_table}

## SLSA Build (M8)

{slsa_table}

Odczyty poziomu: {"L" + str(levels["strict"])} przy odrzuceniu wszystkich zastrzeżeń (SLSA-0 obowiązuje od L1), L{levels["base"]} przy przyjęciu tylko zastrzeżenia do SLSA-0, L{levels["all"]} przy przyjęciu wszystkich. Skrypt sprawdza zapisany wynik `gh attestation verify` dla obrazu `sha256:{r["digest"][:8]}…`: typ provenance, digest, runner hostowany, podpis `attest.yml` i wpis w logu przejrzystości.
"""


def main(argv):
    out = Path(argv[0]) if argv else EXPERIMENT / "analysis" / "compliance"
    try:
        results = analyze(*load())
    except (DataError, cl.DataError) as e:
        sys.exit(f"error: {e}")
    out.mkdir(parents=True, exist_ok=True)
    for name in ("m7", "changes", "risks", "slsa"):
        results[name].to_csv(out / f"{name}.csv", index=False, lineterminator="\n", float_format="%.10g")
    (out / "compliance.md").write_text(report(results), encoding="utf-8", newline="\n")
    print(report(results))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
