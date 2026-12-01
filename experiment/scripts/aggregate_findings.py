"""Aggregate the reports of all variant B tools into one findings.json per run (task E07-12).

Decisions: docs/adr/0053-zbiorczy-raport-bezpieczenstwa.md (R1-R8).

Input: a directory with one subdirectory per artifact, as `actions/download-artifact` (without
merging) and `gh run download` lay them out:
  secrets-reports/gitleaks.json        sast-reports/semgrep.json, bandit.json, semgrep-ruleset.json
  sca-reports/pip-audit.json           iac-reports/checkov.json, trivy-config.json, hadolint.json
  image-scan-reports/trivy-image.json, trivy-db.json
  dast-reports/zap.json
  workflow-lint-reports/zizmor.json, actionlint.json   (only with --with-workflow-lint, R3; set
                                                        in devsecops-ci since E07-13, H8)

Output: findings.json (one record per finding, schema below) and a table in the job summary.

Status of a finding (R1): the threshold comes from the gate scripts in .github/scripts, imported
here, and the exceptions from gate_exceptions.py with the matching rule of each gate:
  blocking         above the threshold and no active exception (also when the only matching
                   exception has expired, then `exception.state` is `expired`),
  excepted         above the threshold, matched by an active exception,
  below_threshold  in the report, but the gate lets it pass.
Gitleaks, actionlint and zizmor have their gates inline in the workflows (any finding; zizmor
above informational) and no entries in gate-exceptions.yaml; zizmor marks findings ignored by
.github/zizmor.yml, which are `excepted`.

One record per finding (R5): every finding of the report, duplicates removed (pip-audit lists each
vulnerability twice); Trivy image per (vulnerability, package), ZAP per (alertRef, URL path).
`gate_key` is the unit the gate counts, so M6 can be grouped as the gate groups it. Severity:
the tool's value and a common scale from SEVERITY (R6); `unknown` when the tool has none. CWE:
only what the report gives, as `CWE-<n>` (R7). Secret values and commit authors are never copied.

A missing report does not fail this script (R4): the tool is listed with status `missing` (or
`unusable` when the report cannot be read), with a warning, so no data is not read as no findings.
An unusable exceptions file fails it (exit 2): no status could be trusted.

Usage:
  python experiment/scripts/aggregate_findings.py --reports DIR [--out findings.json]
      [--exceptions .github/gate-exceptions.yaml] [--today YYYY-MM-DD] [--with-workflow-lint]
      [--run-id ID] [--sha SHA] [--event EVENT] [--ref REF]
In CI the run fields default to the GITHUB_* variables. For a run analysed later, pass --today with
the date of the run: exceptions expire by date (ADR-0052). Requires PyYAML (gate_exceptions).
Exit code: 0 report written, 2 unusable input of this script.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / ".github" / "scripts"))

import dast_gate  # noqa: E402
import gate_exceptions  # noqa: E402
import iac_gate  # noqa: E402
import image_gate  # noqa: E402
import sast_gate  # noqa: E402
import sca_gate  # noqa: E402

SCHEMA = "findings/1"
SCA_PATH = "app/requirements.txt"  # --path of sca_gate.py in devsecops-ci.yml
ZAP_TARGET = "http://app:8000"  # ZAP_TARGET of the dast job
WORKFLOW_PREFIX = "/repo/"  # zizmor and actionlint run with the repository mounted at /repo

# tool -> (gate job, artifact directory, report file)
TOOLS = {
    "gitleaks": ("secrets", "secrets-reports", "gitleaks.json"),
    "semgrep": ("sast", "sast-reports", "semgrep.json"),
    "bandit": ("sast", "sast-reports", "bandit.json"),
    "pip-audit": ("sca", "sca-reports", "pip-audit.json"),
    "checkov": ("iac", "iac-reports", "checkov.json"),
    "trivy-config": ("iac", "iac-reports", "trivy-config.json"),
    "hadolint": ("iac", "iac-reports", "hadolint.json"),
    "trivy-image": ("build", "image-scan-reports", "trivy-image.json"),
    "zap": ("dast", "dast-reports", "zap.json"),
    "zizmor": ("workflow-lint", "workflow-lint-reports", "zizmor.json"),
    "actionlint": ("workflow-lint", "workflow-lint-reports", "actionlint.json"),
}
WORKFLOW_LINT = ("zizmor", "actionlint")

# Common severity scale (R6): tool value (upper case) -> common value; anything else is unknown.
# Semgrep: legacy ERROR/WARNING/INFO next to the newer scale (E07-04); hadolint: lint levels.
COMMON = ("critical", "high", "medium", "low", "info", "unknown")
SEVERITY = {
    "semgrep": {
        "CRITICAL": "critical",
        "HIGH": "high",
        "ERROR": "high",
        "MEDIUM": "medium",
        "WARNING": "medium",
        "LOW": "low",
        "INFO": "info",
    },
    "bandit": {"HIGH": "high", "MEDIUM": "medium", "LOW": "low"},
    "trivy-config": {"CRITICAL": "critical", "HIGH": "high", "MEDIUM": "medium", "LOW": "low"},
    "trivy-image": {"CRITICAL": "critical", "HIGH": "high", "MEDIUM": "medium", "LOW": "low"},
    "hadolint": {"ERROR": "high", "WARNING": "medium", "INFO": "low", "STYLE": "info"},
    "zap": {"HIGH": "high", "MEDIUM": "medium", "LOW": "low", "INFORMATIONAL": "info"},
    "zizmor": {"HIGH": "high", "MEDIUM": "medium", "LOW": "low", "INFORMATIONAL": "info"},
}
CWE_RE = re.compile(r"CWE-(\d+)", re.IGNORECASE)


class ReportError(Exception):
    """A report exists but cannot be used."""


# ----------------------------------------------------------------------------- helpers


def common_severity(tool, native):
    if native is None:
        return "unknown"
    return SEVERITY.get(tool, {}).get(str(native).upper(), "unknown")


def cwe_list(values):
    """CWE ids as `CWE-<n>` from strings like 'CWE-89: ...', ints or lists of them (R7)."""
    if values is None:
        return []
    if not isinstance(values, list):
        values = [values]
    out = []
    for v in values:
        if isinstance(v, bool):
            continue
        if isinstance(v, int):
            ids = [str(v)] if v > 0 else []
        else:
            text = str(v).strip()
            ids = CWE_RE.findall(text) or ([text] if text.isdigit() and int(text) > 0 else [])
        out += [f"CWE-{i}" for i in ids if f"CWE-{i}" not in out]
    return out


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise ReportError(f"{path.name}: {e}") from e


def record(
    tool,
    rule,
    path,
    line=None,
    *,
    severity_native=None,
    confidence=None,
    cwe=None,
    package=None,
    blocks=True,
    gate_key=None,
):
    return {
        "tool": tool,
        "gate": TOOLS[tool][0],
        "rule": str(rule),
        "path": path,
        "line": line,
        "package": package,
        "severity": common_severity(tool, severity_native),
        "severity_native": None if severity_native is None else str(severity_native),
        "confidence": None if confidence is None else str(confidence),
        "cwe": cwe or [],
        "blocks": blocks,
        "gate_key": list(gate_key) if gate_key else [tool, str(rule), path],
    }


# ----------------------------------------------------------------------------- parsers
# Each parser returns (records, info); `blocks` comes from the gate script (R1).


def parse_gitleaks(path):
    data = load_json(path)
    if not isinstance(data, list):
        raise ReportError("gitleaks.json: not a list")
    # Secret, Match, Line, Author and Email are never copied.
    return [
        record(
            "gitleaks",
            f.get("RuleID"),
            f.get("File"),
            f.get("StartLine"),
            gate_key=("gitleaks", f.get("RuleID"), f.get("File")),
        )
        for f in data
    ], {}


def parse_semgrep(path):
    report = load_json(path)
    if not isinstance(report, dict) or not isinstance(report.get("results"), list):
        raise ReportError("semgrep.json: no 'results' list")
    try:
        gated = list(sast_gate.semgrep_findings(report))
    except (AttributeError, KeyError, TypeError) as e:
        raise ReportError(f"semgrep.json: {e}") from e
    records = []
    for raw, g in zip(report["results"], gated, strict=True):
        meta = (raw.get("extra") or {}).get("metadata") or {}
        records.append(
            record(
                "semgrep",
                g["rule"],
                g["path"],
                g["line"],
                severity_native=(raw.get("extra") or {}).get("severity"),
                confidence=meta.get("confidence"),
                cwe=cwe_list(meta.get("cwe")),
                blocks=g["blocks"],
            )
        )
    info = {"version": report.get("version"), "partial_errors": len(report.get("errors") or [])}
    return records, info


def parse_bandit(path):
    report = load_json(path)
    if not isinstance(report, dict) or not isinstance(report.get("results"), list):
        raise ReportError("bandit.json: no 'results' list")
    try:
        gated = list(sast_gate.bandit_findings(report))
    except (AttributeError, KeyError, TypeError) as e:
        raise ReportError(f"bandit.json: {e}") from e
    records = [
        record(
            "bandit",
            g["rule"],
            g["path"],
            g["line"],
            severity_native=raw.get("issue_severity"),
            confidence=raw.get("issue_confidence"),
            cwe=cwe_list((raw.get("issue_cwe") or {}).get("id")),
            blocks=g["blocks"],
        )
        for raw, g in zip(report["results"], gated, strict=True)
    ]
    return records, {"partial_errors": len(report.get("errors") or [])}


def parse_pip_audit(path):
    try:
        report = sca_gate.load_report(str(path))
    except sca_gate.InputError as e:
        raise ReportError(str(e)) from e
    found, raw = sca_gate.findings(report)  # unique (package, version, id)
    records = [
        record(
            "pip-audit",
            f["id"],
            SCA_PATH,
            package=f"{f['package']}=={f['version']}",
            cwe=[],
            gate_key=("pip-audit", f["id"], SCA_PATH),
        )
        | {"aliases": f["aliases"], "fix_versions": f["fix_versions"]}
        for f in found
    ]
    return records, {"raw_entries": raw, "duplicates": raw - len(found)}


def parse_iac(tool, path):
    func = {
        "checkov": iac_gate.checkov_findings,
        "trivy-config": iac_gate.trivy_findings,
        "hadolint": iac_gate.hadolint_findings,
    }[tool]
    try:
        gated = func(str(path))
    except (iac_gate.InputError, KeyError, TypeError) as e:
        raise ReportError(str(e)) from e
    records = []
    for g in gated:
        # Checkov gives no severity; its level is the check result (failed, suppressed in code).
        native = None if tool == "checkov" else g["level"]
        r = record(
            tool, g["rule"], g["path"], g["line"], severity_native=native, blocks=g["blocks"]
        )
        if tool == "checkov":
            r["result"] = g["level"]
        records.append(r)
    info = {}
    if tool == "checkov":
        data = load_json(path)
        blocks = data if isinstance(data, list) else [data]
        info["version"] = next(
            (b.get("summary", {}).get("checkov_version") for b in blocks if b.get("summary")), None
        )
    return records, info


def parse_trivy_image(path, db_path):
    try:
        report = image_gate.load_report(str(path))
    except image_gate.InputError as e:
        raise ReportError(str(e)) from e
    records = []
    for result in report["Results"]:
        sources = {
            p.get("ID"): p.get("SrcName") or p.get("Name") for p in result.get("Packages") or []
        }
        for v in result.get("Vulnerabilities") or []:
            source = sources.get(v.get("PkgID")) or v["PkgName"]
            gate_path = f"{result.get('Type')}/{source}"
            records.append(
                record(
                    "trivy-image",
                    v["VulnerabilityID"],
                    result.get("Target"),
                    package=f"{v['PkgName']}=={v.get('InstalledVersion')}",
                    severity_native=v.get("Severity"),
                    cwe=cwe_list(v.get("CweIDs")),
                    blocks=v.get("Severity") in image_gate.BLOCKING_SEVERITIES
                    and image_gate.is_fixed(v),
                    gate_key=("trivy-image", v["VulnerabilityID"], gate_path),
                )
                | {"fixed_version": v.get("FixedVersion") or None}
            )
        target = result.get("Target")
        if target == report.get("ArtifactName"):
            target = image_gate.IMAGE_CONFIG
        for s in result.get("Secrets") or []:  # Match and Code hold the secret: not copied
            records.append(
                record(
                    "trivy-image",
                    s.get("RuleID"),
                    target,
                    s.get("StartLine"),
                    severity_native=s.get("Severity"),
                    gate_key=("trivy-image", s.get("RuleID"), target),
                )
                | {"kind": "secret"}
            )
    info = {"version": (report.get("Trivy") or {}).get("Version")}
    if db_path.is_file():
        db = load_json(db_path)
        info["db"] = {k: db.get(k) for k in ("UpdatedAt", "Repository")}
    return records, info


def parse_zap(path, target, version):
    data = load_json(path)
    try:
        _, sites = dast_gate.load_report(str(path), target, version or data.get("@version"))
    except dast_gate.InputError as e:
        raise ReportError(str(e)) from e
    records = []
    for site in sites:
        for alert in site.get("alerts") or []:
            risk = str(alert.get("riskcode"))
            if risk not in dast_gate.RISKS:
                raise ReportError(f"alert {alert.get('alertRef')}: unknown riskcode {risk!r}")
            ref = alert.get("alertRef") or alert.get("pluginid")
            for instance in alert.get("instances") or []:
                url_path = dast_gate.url_path(instance.get("uri", ""))
                records.append(
                    record(
                        "zap",
                        ref,
                        url_path,
                        severity_native=dast_gate.RISKS[risk],
                        confidence={
                            "0": "False Positive",
                            "1": "Low",
                            "2": "Medium",
                            "3": "High",
                            "4": "Confirmed",
                        }.get(str(alert.get("confidence"))),
                        cwe=cwe_list(alert.get("cweid")),
                        blocks=risk in dast_gate.BLOCKING_RISKS,
                    )
                )
    return records, {"version": data.get("@version")}


def parse_zizmor(path):
    data = load_json(path)
    if not isinstance(data, list):
        raise ReportError("zizmor.json: not a list")
    records = []
    for f in data:
        det = f.get("determinations") or {}
        loc = (f.get("locations") or [{}])[0]
        key = (loc.get("symbolic") or {}).get("key") or {}
        file = ((key.get("Local") or {}).get("verbatim_path") or "").removeprefix(WORKFLOW_PREFIX)
        row = ((loc.get("concrete") or {}).get("location") or {}).get("start_point") or {}
        severity = det.get("severity")
        r = record(
            "zizmor",
            f.get("ident"),
            file,
            row["row"] + 1 if isinstance(row.get("row"), int) else None,
            severity_native=severity,
            confidence=det.get("confidence"),
            # workflow-lint gate: --min-severity low (above informational)
            blocks=str(severity).upper() not in ("INFORMATIONAL", "UNKNOWN"),
        )
        if f.get("ignored"):
            r["exception"] = {"source": ".github/zizmor.yml", "state": "active"}
        records.append(r)
    return records, {}


def parse_actionlint(path):
    data = load_json(path)
    if not isinstance(data, list):
        raise ReportError("actionlint.json: not a list")
    return [
        record(
            "actionlint",
            e.get("kind"),
            (e.get("filepath") or "").removeprefix(WORKFLOW_PREFIX),
            e.get("line"),
        )
        for e in data
    ], {}


# ----------------------------------------------------------------------------- status


def exception_index(exceptions):
    """Entries per tool; the matching rule differs by gate, see match_exception."""
    index = {}
    for e in exceptions:
        index.setdefault(e["tool"], []).append(e)
    return index


def match_exception(r, entries):
    """The exception entry the gate would apply to this finding, or None (rules as in the gates)."""
    tool = r["tool"]
    for e in entries.get(tool, []):
        if tool == "pip-audit":
            ok = e["path"] == SCA_PATH and e["rule"] in {r["rule"], *r.get("aliases", [])}
        elif tool in ("trivy-image", "zap"):
            ok = e["rule"] == r["gate_key"][1] and e["path"] == r["gate_key"][2]
        else:  # sast and iac: tool + rule + path
            ok = e["rule"] == r["rule"] and e["path"] == r["path"]
        if ok:
            return e
    return None


def apply_status(records, active, expired):
    act, exp = exception_index(active), exception_index(expired)
    for r in records:
        if "exception" in r:  # zizmor: ignored in .github/zizmor.yml
            r["status"] = "excepted" if r["blocks"] else "below_threshold"
            continue
        r["exception"] = None
        if not r["blocks"]:
            r["status"] = "below_threshold"
            continue
        e = match_exception(r, act)
        if e:
            r["status"] = "excepted"
            r["exception"] = {
                "owner": e["owner"],
                "expires": e["expires"].isoformat(),
                "state": "active",
            }
            continue
        r["status"] = "blocking"
        e = match_exception(r, exp)
        if e:
            r["exception"] = {
                "owner": e["owner"],
                "expires": e["expires"].isoformat(),
                "state": "expired",
            }


def dedupe(records):
    seen, out = set(), []
    for r in records:
        key = (r["tool"], r["rule"], r["path"], r["line"], r["package"])
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out, len(records) - len(out)


# ----------------------------------------------------------------------------- main


def collect(reports, tools, zap_target, zap_version):
    status, records, metadata = {}, [], {}
    for tool in tools:
        gate, artifact, name = TOOLS[tool]
        path = reports / artifact / name
        entry = {"gate": gate, "report": f"{artifact}/{name}", "status": "ok"}
        if not path.is_file():
            entry["status"] = "missing"
            status[tool] = entry
            continue
        try:
            if tool == "gitleaks":
                found, info = parse_gitleaks(path)
            elif tool == "semgrep":
                found, info = parse_semgrep(path)
            elif tool == "bandit":
                found, info = parse_bandit(path)
            elif tool == "pip-audit":
                found, info = parse_pip_audit(path)
            elif tool in ("checkov", "trivy-config", "hadolint"):
                found, info = parse_iac(tool, path)
            elif tool == "trivy-image":
                found, info = parse_trivy_image(path, path.parent / "trivy-db.json")
            elif tool == "zap":
                found, info = parse_zap(path, zap_target, zap_version)
            elif tool == "zizmor":
                found, info = parse_zizmor(path)
            else:
                found, info = parse_actionlint(path)
        except ReportError as e:
            entry["status"] = "unusable"
            entry["error"] = str(e)
            status[tool] = entry
            continue
        found, dup = dedupe(found)
        if "db" in info:
            metadata["trivy_db"] = info.pop("db")
        entry.update(info)
        entry["duplicates"] = entry.get("duplicates", 0) + dup
        status[tool] = entry
        records += found
    ruleset = reports / "sast-reports" / "semgrep-ruleset.json"
    if ruleset.is_file():
        try:
            rs = load_json(ruleset)
            metadata["semgrep_ruleset"] = {
                k: rs.get(k) for k in ("ruleset", "rule_count", "sha256_canonical")
            }
        except ReportError:
            metadata["semgrep_ruleset"] = None
    return status, records, metadata


def counts(records, tool_status):
    out = {}
    for tool, entry in tool_status.items():
        out[tool] = entry
        if entry["status"] != "ok":  # no data: no counts, not zeros (R4)
            continue
        mine = [r for r in records if r["tool"] == tool]
        entry["findings"] = len(mine)
        for s in ("blocking", "excepted", "below_threshold"):
            entry[s] = sum(r["status"] == s for r in mine)
        entry["expired_exceptions"] = sum(
            (r.get("exception") or {}).get("state") == "expired" for r in mine
        )
    return out


def summary_lines(doc):
    tools = doc["tools"]
    lines = [
        "### Security findings of the run (all tools, E07-12)",
        "",
        f"Exceptions applied as of {doc['exceptions']['date']}; "
        "full data in the `findings-report` artifact (`findings.json`).",
        "",
        "| tool | gate | report | findings | blocking | excepted | below threshold |",
        "|---|---|---|---|---|---|---|",
    ]
    for tool, e in tools.items():
        if e["status"] == "ok":
            lines.append(
                f"| {tool} | {e['gate']} | ok | {e['findings']} | {e['blocking']} | "
                f"{e['excepted']} | {e['below_threshold']} |"
            )
        else:
            lines.append(f"| {tool} | {e['gate']} | **{e['status']}** | - | - | - | - |")
    total = doc["findings"]
    lines += [
        f"| **all** | | | {len(total)} | {sum(r['status'] == 'blocking' for r in total)} | "
        f"{sum(r['status'] == 'excepted' for r in total)} | "
        f"{sum(r['status'] == 'below_threshold' for r in total)} |",
        "",
        "| severity (common scale) | " + " | ".join(COMMON) + " |",
        "|---|" + "---|" * len(COMMON),
        "| findings | "
        + " | ".join(str(sum(r["severity"] == s for r in total)) for s in COMMON)
        + " |",
        "| blocking | "
        + " | ".join(
            str(sum(r["severity"] == s and r["status"] == "blocking" for r in total))
            for s in COMMON
        )
        + " |",
    ]
    gaps = [f"`{t}` ({e['status']})" for t, e in tools.items() if e["status"] != "ok"]
    if gaps:
        lines += ["", "No data (not the same as no findings): " + ", ".join(gaps)]
    blocking = [r for r in total if r["status"] == "blocking"]
    if blocking:
        lines += ["", f"Blocking findings: {len(blocking)}", ""]
        for r in blocking[:30]:
            where = r["path"] + (f":{r['line']}" if r["line"] else "")
            pkg = f" {r['package']}" if r["package"] else ""
            note = ", exception expired" if r["exception"] else ""
            lines.append(f"- `{r['tool']}` `{r['rule']}` `{where}`{pkg} ({r['severity']}{note})")
        if len(blocking) > 30:
            lines.append(f"- … {len(blocking) - 30} more in findings.json")
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--reports", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=Path("findings.json"))
    parser.add_argument(
        "--exceptions", type=Path, default=REPO / ".github" / "gate-exceptions.yaml"
    )
    parser.add_argument("--today", type=datetime.date.fromisoformat, default=None)
    parser.add_argument("--with-workflow-lint", action="store_true")
    parser.add_argument("--zap-target", default=ZAP_TARGET)
    parser.add_argument("--zap-version", default=None, help="default: the version in the report")
    parser.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID"))
    parser.add_argument("--sha", default=os.environ.get("GITHUB_SHA"))
    parser.add_argument("--event", default=os.environ.get("GITHUB_EVENT_NAME"))
    parser.add_argument("--ref", default=os.environ.get("GITHUB_REF"))
    args = parser.parse_args(argv)

    if not args.reports.is_dir():
        print(f"::error::reports directory {args.reports} does not exist")
        return 2
    today = args.today or gate_exceptions.today_utc()
    try:
        active, expired = gate_exceptions.load(str(args.exceptions), gate_exceptions.TOOLS, today)
        exceptions_sha = hashlib.sha256(args.exceptions.read_bytes()).hexdigest()
    except (gate_exceptions.ExceptionsError, OSError) as e:
        print(f"::error::exceptions file unusable, no status can be trusted: {e}")
        return 2

    tools = [t for t in TOOLS if args.with_workflow_lint or t not in WORKFLOW_LINT]
    tool_status, records, metadata = collect(args.reports, tools, args.zap_target, args.zap_version)
    apply_status(records, active, expired)
    doc = {
        "schema": SCHEMA,
        "generated_at": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
        "run": {
            "id": args.run_id,
            "sha": args.sha,
            "event": args.event,
            "ref": args.ref,
            "attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        },
        "exceptions": {
            "file": ".github/gate-exceptions.yaml",
            "sha256": exceptions_sha,
            "date": today.isoformat(),
            "active": len(active),
            "expired": len(expired),
        },
        "metadata": metadata,
        "tools": counts(records, tool_status),
        "findings": records,
    }
    for r in records:
        del r["blocks"]  # the gate decision is in `status`

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    for tool, e in doc["tools"].items():
        if e["status"] != "ok":
            detail = f": {e['error']}" if e.get("error") else ""
            print(f"::warning::{tool} report {e['status']} ({e['report']}){detail}")
    lines = summary_lines(doc)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nwrote {args.out} ({len(records)} findings)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
