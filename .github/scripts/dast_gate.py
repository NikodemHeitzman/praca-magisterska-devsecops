"""Gate of the dast job (devsecops-ci.yml, ADR-0051): applies the ADR-0042 threshold to the ZAP baseline JSON report.

Threshold (ADR-0042, D8): alerts with risk Medium or High block; Low and Informational are kept
in the report only. The confidence of an alert does not change the decision. The exit code of
zap-baseline.py is not used: the scan runs with -I and every rule at its default level (WARN),
so the report holds every alert (M1) and only this script decides (ADR-0051, DA5).

Exceptions come only from .github/gate-exceptions.yaml (D6): tool `zap`, rule = the alertRef of
the alert as in the report (e.g. `10055-5`; rules with one alert type use the plugin id), path =
the URL path of the instance, without scheme, host and query (e.g. `/docs`; the root is `/`).
One finding is one (alertRef, path); an exception hides that alert on that path only (DA6).

Fail closed: a missing or unreadable report, a report of another ZAP version, or a report
without the scanned site fail the gate (exit 2), as does an incomplete exception entry.

Usage: python dast_gate.py --report reports/zap.json --target http://app:8000 \
           --zap-version 2.17.0 --exceptions .github/gate-exceptions.yaml
Exit code: 0 pass, 1 blocking findings, 2 unusable input.
"""

import argparse
import json
import os
import sys
from urllib.parse import urlsplit

import yaml

TOOL = "zap"
EXCEPTION_FIELDS = ("tool", "rule", "path", "reason", "added")
RISKS = {"0": "Informational", "1": "Low", "2": "Medium", "3": "High"}
BLOCKING_RISKS = ("2", "3")


class InputError(Exception):
    pass


def load_report(path, target, version):
    try:
        with open(path, encoding="utf-8") as f:
            report = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise InputError(f"{path}: {e}") from e
    if not isinstance(report, dict) or not isinstance(report.get("site"), list):
        raise InputError(f"{path}: not a ZAP JSON report (no 'site' list)")
    if report.get("@version") != version:
        raise InputError(f"{path}: ZAP version {report.get('@version')!r}, expected {version!r}")
    host = urlsplit(target).hostname
    sites = [s for s in report["site"] if s.get("@host") == host]
    if not sites:
        raise InputError(f"{path}: no site for {target}, the target was not scanned")
    return report, sites


def load_exceptions(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except (OSError, yaml.YAMLError) as e:
        raise InputError(f"{path}: {e}") from e
    entries = (data or {}).get("exceptions") or []
    for i, entry in enumerate(entries):
        missing = [k for k in EXCEPTION_FIELDS if not str(entry.get(k) or "").strip()]
        if missing:
            raise InputError(f"{path}: entry {i} lacks {', '.join(missing)}")
    return [e for e in entries if e["tool"] == TOOL]


def url_path(uri):
    return urlsplit(uri).path or "/"


def findings(sites):
    """Gate candidates, unique by (alertRef, path), and alert counts per risk for the summary."""
    unique = {}
    counts = {name: 0 for name in RISKS.values()}
    for site in sites:
        for alert in site.get("alerts") or []:
            risk = str(alert.get("riskcode"))
            if risk not in RISKS:
                raise InputError(f"alert {alert.get('alertRef')}: unknown riskcode {risk!r}")
            counts[RISKS[risk]] += 1
            if risk not in BLOCKING_RISKS:
                continue
            ref = alert.get("alertRef") or alert.get("pluginid")
            for instance in alert.get("instances") or []:
                key = (ref, url_path(instance.get("uri", "")))
                entry = unique.setdefault(
                    key,
                    {
                        "rule": key[0],
                        "path": key[1],
                        "risk": RISKS[risk],
                        "name": alert.get("name"),
                        "methods": set(),
                    },
                )
                entry["methods"].add(instance.get("method") or "?")
    return list(unique.values()), counts


def summary(lines):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--zap-version", required=True)
    parser.add_argument("--exceptions", required=True)
    args = parser.parse_args()

    try:
        report, sites = load_report(args.report, args.target, args.zap_version)
        exceptions = load_exceptions(args.exceptions)
        found, counts = findings(sites)
    except InputError as e:
        print(f"::error::dast gate input unusable: {e}")
        return 2

    used = set()
    blocking, excepted = [], []
    for f in found:
        match = next(
            (
                i
                for i, e in enumerate(exceptions)
                if str(e["rule"]) == f["rule"] and e["path"] == f["path"]
            ),
            None,
        )
        if match is None:
            blocking.append(f)
        else:
            used.add(match)
            excepted.append(f)

    for i, e in enumerate(exceptions):
        if i not in used:
            print(f"::warning::unused exception {TOOL} {e['rule']} {e['path']}")
    for f in sorted(blocking, key=lambda x: (x["path"], x["rule"])):
        methods = ",".join(sorted(f["methods"]))
        print(f"::error::{f['risk']} {f['rule']} {f['name']} at {methods} {f['path']}")

    summary(
        [
            "### DAST gate (ZAP baseline)",
            "",
            f"ZAP {report['@version']}, target `{args.target}`, report generated "
            f"{report.get('@generated')}",
            "",
            "| | count |",
            "|---|---|",
            *(f"| alerts {k} | {v} |" for k, v in counts.items()),
            f"| gate findings Medium+ (unique alertRef, path) | {len(found)} |",
            f"| blocking | {len(blocking)} |",
            f"| excepted (gate-exceptions.yaml) | {len(excepted)} |",
            "",
            f"Result: **{'FAIL' if blocking else 'PASS'}**",
        ]
    )
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
