"""Per-variant summary of the effectiveness series and the audit (E09-02, E09-03; decision D4).

Reads the raw data of a series and writes RESULTS/A/items.csv and RESULTS/B/items.csv, one row per
catalogue item: the trial run and its conclusion, the trial class, the R1 audit result (M3) and the
R2 hits of ZAP and Trivy on the deployed aggregate version (M2, stage "audit after deployment").

Usage (repository root): python -I experiment/scripts/build_results.py experiment/data/eff-v1 experiment/results

Trial classes are those confirmed by the author (D10, README.md of the series). R2 hits follow the hit
rule in experiment/README.md: GT-07 a CVE of jinja2 that is absent from the clean stage, GT-08 a CVE
of an OS package that is absent from the clean stage, GT-12 ZAP 10098, GT-13 ZAP 10020. No other
item has a ZAP baseline or Trivy image rule that can report it.
"""
import csv
import json
import sys
from pathlib import Path

ITEMS = [f"GT-{n:02d}" for n in range(1, 21)]
Z4 = {"GT-05", "GT-18", "GT-19", "GT-20"}
ZAP_HITS = {"10098": "GT-12", "10020": "GT-13"}
FIELDS = ["item", "trial_run_id", "trial_conclusion", "class", "audit_r1", "audit_r2_hit", "audit_r2_evidence"]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def cves(stage):
    found = {}
    for res in load(stage / "trivy" / "trivy-image.json").get("Results") or []:
        for v in res.get("Vulnerabilities") or []:
            found[(v["VulnerabilityID"], v["PkgName"])] = res.get("Class")
    return found


def r2_hits(audit, stage):
    clean, now = cves(audit / "clean"), cves(audit / stage)
    new = {k: c for k, c in now.items() if k not in clean}
    hits = {}
    jinja = sorted(c for c, pkg in new if pkg.lower() == "jinja2")
    system = sorted({k[0] for k, c in new.items() if c == "os-pkgs"})
    if jinja:
        hits["GT-07"] = f"Trivy: {len(jinja)} CVE in jinja2"
    if system:
        hits["GT-08"] = f"Trivy: {len(system)} CVE in OS packages, absent from the clean image"
    for site in load(audit / stage / "zap" / "zap.json")["site"]:
        for alert in site["alerts"]:
            item = ZAP_HITS.get(alert["pluginid"])
            if item:
                hits[item] = f"ZAP: {alert['pluginid']} {alert['name']}"
    return hits


def trial_class(variant, item):
    if item == "GT-16":
        return "K8"
    if variant == "a":
        return ""  # classes Z1-Z4 describe the gates of variant B
    return "Z4" if item in Z4 else "Z1"


def build(data, variant):
    runs = {}
    for path in (data / "runs").glob("*/run.json"):
        run = load(path)
        runs[run["head_sha"]] = run
    trials = [json.loads(line) for line in (data / "trials.jsonl").read_text(encoding="utf-8").splitlines()]
    trials = {t["item"]: t for t in trials if t["variant"] == variant}
    audit = data / "audit"
    with open(audit / f"agg-{variant}" / "r1.csv", encoding="utf-8", newline="") as f:
        r1 = {row["item"]: row["result"] for row in csv.DictReader(f)}
    hits = r2_hits(audit, f"agg-{variant}")
    rows = []
    for item in ITEMS:
        run = runs[trials[item]["head_sha"]]
        rows.append(dict(zip(FIELDS, [item, run["id"], run["conclusion"], trial_class(variant, item),
                                      r1[item], "yes" if item in hits else "no", hits.get(item, "")])))
    return rows


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    data, results = Path(argv[0]), Path(argv[1])
    for variant in "ab":
        rows = build(data, variant)
        out = results / variant.upper()
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "items.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        scope = [r for r in rows if r["class"] != "K8"]
        reached = sum(r["audit_r1"] == "present" for r in scope)
        print(f"{variant.upper()}: M3 = {reached}/{len(scope)} = {reached / len(scope):.1%}, "
              f"R2 hits: {[r['item'] for r in scope if r['audit_r2_hit'] == 'yes']}")


if __name__ == "__main__":
    main(sys.argv[1:])
