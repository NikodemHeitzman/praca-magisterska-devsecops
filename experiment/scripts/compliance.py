"""Compliance checklist of variants A and B and metric M7 (E09-06; docs/metodyka.md, 1.1, 1.5, 3.2).

Usage (repository root):
    python -I experiment/scripts/compliance.py summary CHECKLIST.csv
    python -I experiment/scripts/compliance.py render CHECKLIST.csv COMPLIANCE.md

The CSV is the source of the ratings. `summary` checks it and prints M7; `render` also replaces the text
between the BEGIN/END markers of COMPLIANCE.md with the generated tables.

Ratings: yes, partial, no, na. M7 counts `yes` among applicable items, separately for MUST and SHOULD;
M7' adds 0.5 for `partial`. `a_alt`/`b_alt` hold a second defensible rating of a disputed item; they give
the lower and upper bound and never enter M7 itself.

Evidence references in braces are checked and rendered as links:
    {a:PATH} {b:PATH}  file in the frozen version of the variant (git tag)
    {f:PATH}           file in the working tree
    {run:ID}           GitHub Actions run
"""
import csv
import re
import subprocess
import sys
from pathlib import Path

FIELDS = ["id", "source", "strength", "strict_strength", "applicability", "requirement", "ssdf", "cicd_sec",
          "a", "a_alt", "a_evidence", "b", "b_alt", "b_evidence", "note"]
RATINGS = {"yes": 1.0, "partial": 0.5, "no": 0.0}
LABELS = {"yes": "spełniona", "partial": "częściowo", "no": "niespełniona", "na": "nie dotyczy"}
TAGS = {"a": "pipeline-a-v1", "b": "pipeline-b-v2"}
NIST = {"204D-A", "204D-B"}
SOURCES = [("204D-A", "SP 800-204D, rozdz. 5 (tabela A)"), ("204D-B", "SP 800-204D, 3.2.1 (tabela B)"),
           ("OWASP", "OWASP Top 10 CI/CD, pozycje bez odpowiednika w SP 800-204D")]
EXCLUDED = "OWASP-N"  # recommendations that do not apply; listed with a reason, outside the 59 items
REPO = "https://github.com/NikodemHeitzman/praca-magisterska-devsecops"
REF = re.compile(r"\{(a|b|f|run):([^}]+)\}")
BEGIN, END = "<!-- BEGIN compliance.py -->", "<!-- END compliance.py -->"
THRESHOLDS = {"MUST": 0.8, "SHOULD": 0.5}


class DataError(Exception):
    pass


def read_rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise DataError(f"unexpected columns: {reader.fieldnames}")
        return list(reader)


def validate(rows):
    errors = []
    seen = set()
    known = {name for name, _ in SOURCES} | {EXCLUDED}
    for r in rows:
        key = r["id"]
        if key in seen:
            errors.append(f"{key}: duplicate id")
        seen.add(key)
        if r["source"] not in known:
            errors.append(f"{key}: unknown source {r['source']!r}")
        if r["applicability"] not in {"T", "Cz", "N"}:
            errors.append(f"{key}: unknown applicability {r['applicability']!r}")
        if r["source"] == EXCLUDED and r["applicability"] != "N":
            errors.append(f"{key}: {EXCLUDED} items must not apply")
        if r["source"] != EXCLUDED and not {r["strength"], r["strict_strength"]} <= {"MUST", "SHOULD"}:
            errors.append(f"{key}: strength must be MUST or SHOULD")
        if r["applicability"] == "N":
            if r["a"] != "na" or r["b"] != "na" or r["a_alt"] or r["b_alt"]:
                errors.append(f"{key}: an item that does not apply must be rated na")
            if not r["note"]:
                errors.append(f"{key}: missing reason why the item does not apply")
            continue
        for v in "ab":
            if r[v] not in RATINGS:
                errors.append(f"{key}: invalid rating {v}={r[v]!r}")
            if r[f"{v}_alt"] and (r[f"{v}_alt"] not in RATINGS or r[f"{v}_alt"] == r[v]):
                errors.append(f"{key}: invalid alternative rating {v}_alt={r[f'{v}_alt']!r}")
            if not REF.search(r[f"{v}_evidence"]):
                errors.append(f"{key}: {v}_evidence has no reference")
        if (r["a_alt"] or r["b_alt"]) and not r["note"]:
            errors.append(f"{key}: a disputed rating needs a note")
    if errors:
        raise DataError("\n".join(errors))


def missing_references(rows, root):
    """References to files that do not exist in the tag or in the working tree."""
    trees = {v: set(subprocess.run(["git", "ls-tree", "-r", "--name-only", tag], cwd=root, check=True,
                                   capture_output=True, text=True, encoding="utf-8").stdout.splitlines())
             for v, tag in TAGS.items()}
    missing = []
    for r in rows:
        for kind, target in REF.findall(" ".join([r["a_evidence"], r["b_evidence"], r["note"]])):
            if kind == "run":
                ok = target.isdigit()
            elif kind == "f":
                ok = (Path(root) / target).exists()
            else:
                ok = target in trees[kind]
            if not ok:
                missing.append(f"{r['id']}: {{{kind}:{target}}}")
    return missing


def rating(row, variant, bound="base"):
    """Rating used for a bound: base, or the lower/higher one of the rating and its alternative."""
    base, alt = row[variant], row[f"{variant}_alt"]
    if bound == "base" or not alt:
        return base
    return (min if bound == "low" else max)(base, alt, key=RATINGS.get)


def coverage(rows, variant, strength, bound="base", field="strength"):
    """(yes, partial, no, applicable) for one variant and strength."""
    got = [rating(r, variant, bound) for r in rows if r["applicability"] != "N" and r[field] == strength]
    return got.count("yes"), got.count("partial"), got.count("no"), len(got)


def m7(counts):
    yes, partial, _, total = counts
    return yes / total, (yes + 0.5 * partial) / total


def pct(x):
    return f"{100 * x:.1f}%".replace(".", ",")


def scenarios(rows):
    """Name, rows, strength column and bound of each reported scenario."""
    main = [r for r in rows if r["source"] != EXCLUDED]
    return [
        ("**Cała lista (H3a)**", main, "strength", "base"),
        ("Tylko SP 800-204D (tabele A i B)", [r for r in main if r["source"] in NIST], "strength", "base"),
        ("Tylko SP 800-204D, rozdz. 5 (tabela A)", [r for r in main if r["source"] == "204D-A"], "strength", "base"),
        ("Bez warunkowej PULL-PUSH-REQ-4", [r for r in main if r["id"] != "PULL-PUSH-REQ-4"], "strength", "base"),
        ("Ścisłe odczytanie mocy", main, "strict_strength", "base"),
        ("Oceny sporne na niekorzyść", main, "strength", "low"),
        ("Oceny sporne na korzyść", main, "strength", "high"),
    ]


def h3a(rows, variant, bound="base", field="strength"):
    return all(m7(coverage(rows, variant, s, bound, field))[0] >= t for s, t in THRESHOLDS.items())


def link(match):
    kind, target = match.groups()
    if kind == "run":
        return f"[przebieg {target}]({REPO}/actions/runs/{target})"
    name = target.rstrip("/").rsplit("/", 1)[-1]
    if kind == "f":
        return f"[`{name}`](../../{target})"
    return f"[`{name}`]({REPO}/blob/{TAGS[kind]}/{target})"


def cell(text):
    return REF.sub(link, text).replace("|", "\\|")


def label(row, variant):
    alt = row[f"{variant}_alt"]
    return LABELS[row[variant]] + (f" (sporne: {LABELS[alt]})" if alt else "")


def tables(rows):
    out = ["### Wynik", "",
           "| Zakres | Wariant | M7(MUST) | M7(SHOULD) | M7′(MUST) | M7′(SHOULD) | Progi H3a |",
           "|---|---|---:|---:|---:|---:|---|"]
    for name, sub, field, bound in scenarios(rows):
        for v in "ba":
            must, should = (coverage(sub, v, s, bound, field) for s in ("MUST", "SHOULD"))
            met = "spełnione" if h3a(sub, v, bound, field) else "niespełnione"
            out.append(f"| {name} | {v.upper()} | {must[0]}/{must[3]} = {pct(m7(must)[0])} "
                       f"| {should[0]}/{should[3]} = {pct(m7(should)[0])} | {pct(m7(must)[1])} "
                       f"| {pct(m7(should)[1])} | {met} |")
    out += ["", "### Rozkład ocen", "",
            "| Wariant | Moc | Spełniona | Częściowo | Niespełniona | Stosowalne |", "|---|---|---:|---:|---:|---:|"]
    main = [r for r in rows if r["source"] != EXCLUDED]
    for v in "ba":
        for s in ("MUST", "SHOULD"):
            out.append(f"| {v.upper()} | {s} | " + " | ".join(map(str, coverage(main, v, s))) + " |")
    for source, title in SOURCES:
        out += ["", f"### {title}", "",
                "| Pozycja | Moc | Stos. | SSDF | CICD-SEC | Wariant A | Wariant B | Uwagi |",
                "|---|---|---|---|---|---|---|---|"]
        for r in (r for r in rows if r["source"] == source):
            cells = [f"**{r['id']}** {cell(r['requirement'])}", r["strength"], r["applicability"],
                     r["ssdf"] or "—", r["cicd_sec"] or "—"]
            for v in "ab":
                evidence = cell(r[f"{v}_evidence"])
                cells.append(f"**{label(r, v)}**" + (f": {evidence}" if evidence else ""))
            out.append("| " + " | ".join(cells + [cell(r["note"]) or "—"]) + " |")
    out += ["", "### Rekomendacje OWASP, które nie dotyczą projektu", "",
            "Nie należą do 59 pozycji i nie wchodzą do M7.", "",
            "| Pozycja | Uzasadnienie |", "|---|---|"]
    out += [f"| **{r['id']}** {cell(r['requirement'])} | {cell(r['note'])} |" for r in rows if r["source"] == EXCLUDED]
    return "\n".join(out)


def insert(text, generated):
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise DataError("the report needs exactly one BEGIN and one END marker")
    head, rest = text.split(BEGIN)
    return f"{head}{BEGIN}\n\n{generated}\n\n{END}{rest.split(END)[1]}"


def main(argv):
    if len(argv) < 2 or argv[0] not in {"summary", "render"} or len(argv) != (2 if argv[0] == "summary" else 3):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        rows = read_rows(argv[1])
        validate(rows)
        missing = missing_references(rows, ".")
        if missing:
            raise DataError("missing evidence:\n" + "\n".join(missing))
        listed = [r for r in rows if r["source"] != EXCLUDED]
        applicable = [r for r in listed if r["applicability"] != "N"]
        print(f"items: {len(listed)}, applicable: {len(applicable)}, OWASP outside the list: {len(rows) - len(listed)}")
        for name, sub, field, bound in scenarios(rows):
            for v in "ba":
                must, should = (coverage(sub, v, s, bound, field) for s in ("MUST", "SHOULD"))
                print(f"{name.strip('*')} | {v.upper()} | MUST {must[0]}/{must[3]} {pct(m7(must)[0])} | "
                      f"SHOULD {should[0]}/{should[3]} {pct(m7(should)[0])} | thresholds met: "
                      f"{h3a(sub, v, bound, field)}")
        if argv[0] == "render":
            report = Path(argv[2])
            report.write_text(insert(report.read_text(encoding="utf-8"), tables(rows)), encoding="utf-8", newline="\n")
    except DataError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
