"""Triage sheet of the variant B findings and metric M6 (E09-05; docs/metodyka.md, section 3.3).

Usage (repository root):
    python -I experiment/scripts/triage.py extract SERIES_DIR CONTROL_RUN_ID TRIAGE.csv
    python -I experiment/scripts/triage.py summary SERIES_DIR CONTROL_RUN_ID TRIAGE.csv

`extract` writes one row per unique finding and leaves the label columns empty; labels already present
in TRIAGE.csv are kept. `summary` checks that the sheet covers the raw data and that every row has a
valid label, then prints M6.

A unique finding is (tool, rule, location). Location: file and function (Python), file and Terraform
block (IaC), package and version (dependencies, image), URL path (ZAP), file otherwise. `status`:
    blocking  stopped a trial of variant B; the set Z of M6
    excepted  above the gate threshold but on the exception list; classified apart, not in M6
    audit     only in the post-deployment audit, above the same thresholds; not in M6
Findings below the gate thresholds are out of scope (section 3.3, point 1).

`extract` reads the source of each trial commit from git. If the commits are missing, fetch them with
`git fetch origin "refs/pull/*/head"`.
"""
import ast
import csv
import json
import re
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

LABELS = ["class", "item", "doubtful", "justification"]
FIELDS = ["status", "tool", "rule", "location", "trials", "records", "audit", "gate_key", *LABELS]
CLASSES = {"Z_kat", "Z_poza", "Z_FP"}
STAGES = ["clean", "agg-a", "agg-b"]
PACKAGE_TOOLS = {"pip-audit", "trivy-image"}


class DataError(Exception):
    pass


def python_scope(source, line):
    """Innermost function or class around the line, dotted; empty at module level."""
    names = []
    body = ast.parse(source).body
    while True:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                if first <= line <= node.end_lineno:
                    names.append(node.name)
                    body = node.body
                    break
        else:
            return ".".join(names)


def terraform_block(source, line):
    """Address of the top-level block around the line, e.g. aws_instance.app; empty outside blocks."""
    address = ""
    for number, text in enumerate(source.splitlines(), 1):
        if number > line:
            break
        if re.match(r"\w.*\{", text):
            address = ".".join(re.findall(r'"([^"]+)"', text)) or text.split()[0]
        elif text.startswith("}") and number < line:
            address = ""
    return address


def location(finding, read_source):
    if finding["tool"] in PACKAGE_TOOLS and finding["package"]:
        return finding["package"]
    path, line, scope = finding["path"], finding["line"], ""
    if line and path.endswith(".py"):
        scope = python_scope(read_source(path), line)
    elif line and path.endswith(".tf"):
        scope = terraform_block(read_source(path), line)
    return f"{path}::{scope}" if scope else path


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_runs(series, control):
    """(trial, head commit, findings) of the control run and of every variant B trial with a report."""
    runs = {load_json(p)["head_sha"]: p.parent for p in (series / "runs").glob("*/run.json")}
    lines = (series / "trials.jsonl").read_text(encoding="utf-8").splitlines()
    trials = [(t["item"], runs[t["head_sha"]]) for t in map(json.loads, lines) if t["variant"] == "b"]
    for trial, directory in [("control", series / "control-runs" / control), *trials]:
        report = directory / "artifacts" / "findings-report.zip"
        if report.is_file():
            with zipfile.ZipFile(report) as z:
                findings = json.loads(z.read("findings.json"))["findings"]
            yield trial, load_json(directory / "run.json")["head_sha"], findings


def load_audit(series):
    """{(tool, rule, location): stages} of audit findings above the thresholds of the gates."""
    found = {}
    for stage in STAGES:
        directory = series / "audit" / stage
        for site in load_json(directory / "zap" / "zap.json")["site"]:
            for alert in site["alerts"]:
                if int(alert["riskcode"]) >= 2:
                    for instance in alert["instances"]:
                        path = urlsplit(instance["uri"]).path or "/"
                        found.setdefault(("zap", alert["alertRef"], path), set()).add(stage)
        for result in load_json(directory / "trivy" / "trivy-image.json").get("Results") or []:
            for v in result.get("Vulnerabilities") or []:
                if v.get("Status") == "fixed" and v["Severity"] in ("MEDIUM", "HIGH", "CRITICAL"):
                    key = ("trivy-image", v["VulnerabilityID"], f"{v['PkgName']}=={v['InstalledVersion']}")
                    found.setdefault(key, set()).add(stage)
    return found


def git_source(commit):
    cache = {}

    def read(path):
        if path not in cache:
            p = subprocess.run(["git", "show", f"{commit}:{path}"], capture_output=True, encoding="utf-8")
            if p.returncode:
                raise DataError(f"cannot read {path} at {commit}: {p.stderr.strip()}")
            cache[path] = p.stdout
        return cache[path]

    return read


def build_rows(runs, audit, source=git_source):
    rows = {}
    for trial, commit, findings in runs:
        read = source(commit)
        for f in findings:
            if f["status"] not in ("blocking", "excepted"):
                continue
            key = (f["tool"], f["rule"], location(f, read))
            row = rows.setdefault(key, {"status": f["status"], "trials": [], "records": 0,
                                        "gate_key": " ".join(map(str, f["gate_key"]))})
            if row["status"] != f["status"]:
                raise DataError(f"{key}: both {row['status']} and {f['status']}")
            row["records"] += 1
            if trial not in row["trials"]:
                row["trials"].append(trial)
    for key in audit:
        rows.setdefault(key, {"status": "audit", "trials": [], "records": 0, "gate_key": " ".join(key)})
    order = ["blocking", "excepted", "audit"]
    result = []
    for key, row in sorted(rows.items(), key=lambda kv: (order.index(kv[1]["status"]), kv[1]["trials"][:1], kv[0])):
        stages = [s for s in STAGES if s in audit.get(key, ())]
        result.append(dict.fromkeys(FIELDS, "") | dict(zip(("tool", "rule", "location"), key)) | row
                      | {"trials": " ".join(row["trials"]), "records": str(row["records"]), "audit": " ".join(stages)})
    return result


def read_sheet(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def key_of(row):
    return row["tool"], row["rule"], row["location"]


def check(sheet, series, control):
    """The sheet holds exactly the records of the raw data, and every label is valid."""
    expected, actual = Counter(), Counter()
    for _, _, findings in load_runs(series, control):
        for f in findings:
            if f["status"] in ("blocking", "excepted"):
                package = f["package"] if f["tool"] in PACKAGE_TOOLS else None
                expected[(f["status"], f["tool"], f["rule"], package or f["path"])] += 1
    for row in sheet:
        if int(row["records"]):
            actual[(row["status"], row["tool"], row["rule"], row["location"].split("::")[0])] += int(row["records"])
    if expected != actual:
        raise DataError(f"sheet differs from the raw data: {(expected - actual) + (actual - expected)}")
    missing = set(load_audit(series)) - {key_of(r) for r in sheet if r["audit"]}
    if missing:
        raise DataError(f"audit findings missing in the sheet: {sorted(missing)}")
    if len({key_of(r) for r in sheet}) != len(sheet):
        raise DataError("a finding occurs more than once")
    for row in sheet:
        valid = (row["class"] in CLASSES and bool(row["item"]) == (row["class"] == "Z_kat")
                 and row["doubtful"] in ("", "yes") and row["justification"].strip())
        if not valid:
            raise DataError(f"missing or invalid label: {key_of(row)}")


def precision(rows):
    """M6 and its pessimistic variant, with every doubtful finding counted as a false alarm."""
    true = [r for r in rows if r["class"] != "Z_FP"]
    return len(true) / len(rows), sum(not r["doubtful"] for r in true) / len(rows)


def line(name, rows):
    if not rows:
        return f"{name}: |Z| = 0"
    classes = Counter(r["class"] for r in rows)
    base, pessimistic = precision(rows)
    return (f"{name}: |Z| = {len(rows)}, Z_kat {classes['Z_kat']}, Z_poza {classes['Z_poza']}, "
            f"Z_FP {classes['Z_FP']}, doubtful {sum(bool(r['doubtful']) for r in rows)}, "
            f"M6 {base:.1%}, pessimistic {pessimistic:.1%}")


def summary(sheet):
    blocking = [r for r in sheet if r["status"] == "blocking"]
    excepted = [r for r in sheet if r["status"] == "excepted"]
    grouped = list({r["gate_key"]: r for r in blocking}.values())
    out = [line("M6", blocking)]
    out += [line(f"  {tool}", [r for r in blocking if r["tool"] == tool])
            for tool in sorted({r["tool"] for r in blocking})]
    out += [line("M6 without GT-08", [r for r in blocking if r["trials"] != "GT-08"]),
            line("M6 per gate key (ADR-0053)", grouped),
            line("Excepted", excepted),
            line("  in the clean version", [r for r in excepted if "control" in r["trials"].split()]),
            line("Blocking and excepted", blocking + excepted),
            line("Audit only", [r for r in sheet if r["status"] == "audit"])]
    return out


def main(argv):
    if len(argv) != 4 or argv[0] not in ("extract", "summary"):
        sys.exit(__doc__)
    series, control, path = Path(argv[1]), argv[2], Path(argv[3])
    try:
        if argv[0] == "summary":
            sheet = read_sheet(path)
            check(sheet, series, control)
            print("\n".join(summary(sheet)))
            return
        rows = build_rows(load_runs(series, control), load_audit(series))
        labels = {key_of(r): {k: r[k] for k in LABELS} for r in read_sheet(path)} if path.is_file() else {}
        lost = set(labels) - {key_of(r) for r in rows}
        if lost:
            raise DataError(f"labelled findings are not in the raw data: {sorted(lost)}")
    except DataError as e:
        sys.exit(f"error: {e}")
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(r | labels.get(key_of(r), {}) for r in rows)
    print(f"{path.as_posix()}: {len(rows)} findings, {dict(Counter(r['status'] for r in rows))}")


if __name__ == "__main__":
    main(sys.argv[1:])
