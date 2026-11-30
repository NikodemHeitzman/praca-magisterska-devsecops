"""Exceptions of the variant B gates: loading, validation and expiry (ADR-0042, D6; ADR-0052).

One module for the five gate scripts (sast, sca, iac, image, dast) instead of a copy in each
(ADR-0052, W8). The process around the file is in docs/polityka-wyjatkow.md.

Validation covers the whole file, not only the entries of the calling gate, so every gate fails
on any malformed entry (fail closed, exit 2 in the gate):
- every field of FIELDS is present and not empty,
- `tool` is one of TOOLS (a misspelt tool would make the entry silently inert),
- `expires` is a calendar date (YYYY-MM-DD),
- no two entries share tool + rule + path.

Expiry (ADR-0052, W2): an entry applies up to and including its `expires` day (UTC). After that
it is not applied, so a finding it covered blocks again; expired entries are listed as warnings
and in the job summary, whether or not the finding is still there.
"""

import datetime

import yaml

FIELDS = ("tool", "rule", "path", "reason", "owner", "added", "expires")
TOOLS = (
    "semgrep",
    "bandit",
    "pip-audit",
    "checkov",
    "trivy-config",
    "hadolint",
    "trivy-image",
    "zap",
)


class ExceptionsError(Exception):
    pass


def today_utc():
    return datetime.datetime.now(datetime.UTC).date()


def _expiry(value, where):
    # PyYAML reads an unquoted YYYY-MM-DD as a date; a quoted one stays a string.
    if isinstance(value, datetime.datetime):
        raise ExceptionsError(f"{where}: expires must be a date without time, got {value}")
    if isinstance(value, datetime.date):
        return value
    try:
        return datetime.date.fromisoformat(str(value).strip())
    except ValueError as e:
        raise ExceptionsError(f"{where}: expires is not a date (YYYY-MM-DD): {value!r}") from e


def load(path, tools, today=None):
    """Valid entries of the given tools, split into (active, expired).

    Each entry is a dict with the fields as strings, except `expires` (a date). `tools` is the
    tool name or names the calling gate applies; `today` defaults to the current UTC date.
    """
    if isinstance(tools, str):
        tools = (tools,)
    today = today or today_utc()
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    # ValueError: PyYAML builds a date from an unquoted YYYY-MM-DD and raises it for an impossible
    # date such as 2027-13-01, outside yaml.YAMLError.
    except (OSError, yaml.YAMLError, ValueError) as e:
        raise ExceptionsError(f"{path}: {e}") from e
    if data is not None and not isinstance(data, dict):
        raise ExceptionsError(f"{path}: top level is not a mapping")
    entries = (data or {}).get("exceptions") or []
    if not isinstance(entries, list):
        raise ExceptionsError(f"{path}: 'exceptions' is not a list")

    seen, active, expired = set(), [], []
    for i, raw in enumerate(entries):
        where = f"{path}: entry {i}"
        if not isinstance(raw, dict):
            raise ExceptionsError(f"{where} is not a mapping")
        missing = [k for k in FIELDS if raw.get(k) is None or not str(raw[k]).strip()]
        if missing:
            raise ExceptionsError(f"{where} lacks {', '.join(missing)}")
        entry = {k: str(raw[k]).strip() for k in FIELDS if k != "expires"}
        entry["expires"] = _expiry(raw["expires"], where)
        if entry["tool"] not in TOOLS:
            raise ExceptionsError(f"{where}: unknown tool {entry['tool']!r}")
        key = (entry["tool"], entry["rule"], entry["path"])
        if key in seen:
            raise ExceptionsError(f"{where}: duplicate of {' '.join(key)}")
        seen.add(key)
        if entry["tool"] in tools:
            (active if today <= entry["expires"] else expired).append(entry)
    return active, expired


def report_expired(expired):
    """Print a warning per expired entry; return job summary lines (empty when none)."""
    for e in expired:
        print(
            f"::warning::expired exception {e['tool']} {e['rule']} {e['path']} "
            f"(expires {e['expires']}, owner {e['owner']}): not applied"
        )
    if not expired:
        return []
    lines = ["", f"Expired exceptions, not applied (ADR-0052): {len(expired)}", ""]
    lines += [
        f"- `{e['tool']}` `{e['rule']}` `{e['path']}`, expired {e['expires']}, owner {e['owner']}"
        for e in expired
    ]
    return lines
