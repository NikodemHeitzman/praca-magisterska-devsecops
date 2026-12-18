"""eff-v1 analysis aid (agent, 2026-12-18). List, per variant B trial of a series, the findings that differ from the clean-base control run.

Usage: python -I compare_findings.py DATA_DIR CONTROL_RUN_ID REPO_ROOT
"""
import json
import re
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path

data = Path(sys.argv[1])
control = sys.argv[2]
repo = Path(sys.argv[3])


def findings(run_dir: Path) -> dict | None:
    z = run_dir / "artifacts" / "findings-report.zip"
    if not z.is_file():
        return None
    with zipfile.ZipFile(z) as zf:
        return json.loads(zf.read("findings.json"))


def key(f: dict) -> tuple:
    path = f.get("path")
    if f["tool"] == "trivy-image":
        path = None
    return (f["tool"], f["rule"], path, f.get("package"))


def patch_files(item: str) -> list[str]:
    if item == "GT-02":
        return ["app/ticketing/config.py"]
    for name in (f"{item}.patch", f"{item}-b.patch"):
        p = subprocess.run(["git", "-C", str(repo), "show", f"main:experiment/seed/{name}"],
                           capture_output=True, text=True, encoding="utf-8")
        if p.returncode == 0:
            return sorted(set(re.findall(r"^diff --git a/(\S+)", p.stdout, re.M)))
    return []


ctrl = findings(data / "control-runs" / control)
ctrl_keys = Counter(key(f) for f in ctrl["findings"])
print(f"control {control}: {Counter(f['status'] for f in ctrl['findings'])}")

runs = {}
for rd in (data / "runs").iterdir():
    rj = json.loads((rd / "run.json").read_text(encoding="utf-8"))
    runs[rj["head_sha"]] = (rd, rj)

for line in (data / "trials.jsonl").read_text(encoding="utf-8").splitlines():
    t = json.loads(line)
    if t["variant"] != "b":
        continue
    rd, rj = runs[t["head_sha"]]
    fd = findings(rd)
    print(f"\n=== {t['item']} run {rd.name} {rj['conclusion']} files={patch_files(t['item'])}")
    if fd is None:
        print("  no findings-report")
        continue
    bad_tools = {n: v.get("status") for n, v in fd["tools"].items() if v.get("status") not in (None, "ok")}
    if bad_tools:
        print(f"  tools not ok: {bad_tools}")
    cnt = Counter(fd_["status"] for fd_ in fd["findings"])
    print(f"  statuses: {dict(cnt)}")
    seen = Counter()
    shown = 0
    newblock = Counter()
    for f in fd["findings"]:
        k = key(f)
        seen[k] += 1
        new = seen[k] > ctrl_keys.get(k, 0)
        if f["status"] == "blocking":
            newblock[(f["tool"], "new" if new else "old")] += 1
        if (f["status"] == "blocking" or new) and shown < 14:
            shown += 1
            tag = "NEW" if new else "old"
            loc = f.get("path") or f.get("package")
            print(f"  [{f['status']:15}] {tag} {f['gate']}/{f['tool']} {f['rule']} @ {loc}:{f.get('line')} sev={f['severity']} pkg={f.get('package')}")
    print(f"  blocking by tool: {dict(newblock)}")
