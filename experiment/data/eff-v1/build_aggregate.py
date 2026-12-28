"""Build an aggregate version of a variant locally (PROTOCOL 4.1, experiment/seed/README.md), nothing is pushed.

Usage: python -I build_aggregate.py WORKTREE VARIANT ITEM...
WORKTREE is a clean worktree on a new branch that starts at exp/variant-<v>. Patches are read from the
local main in ascending ID order; GT-02 uses the eff-v1 value and is checked against trials.jsonl.
"""
import hashlib, json, os, sys
from pathlib import Path
wt, variant, items = sys.argv[1], sys.argv[2], sys.argv[3:]
os.chdir(wt); sys.path.insert(0, str(Path("experiment/seed").resolve()))
sys.dont_write_bytecode = True
import subprocess
src = subprocess.run(["git", "show", "main:experiment/seed/apply_seed.py"], capture_output=True, check=True).stdout
ns = {"__name__": "apply_seed"}; exec(compile(src, "apply_seed.py", "exec"), ns)
for it in sorted(items):
    if it == "GT-02":
        f = ns["get_gt02_secret_file"]("eff-v1"); assert f.is_file(), "no state file"
        v = f.read_text(encoding="utf-8").strip()
        rec = [json.loads(l) for l in subprocess.run(["git", "show", "main:experiment/data/eff-v1/trials.jsonl"], capture_output=True, check=True).stdout.decode().splitlines()]
        want = {r["gt02_sha256"] for r in rec if r["item"] == "GT-02"}
        assert want == {hashlib.sha256(v.encode()).hexdigest()}, "GT-02 value differs from the series"
        ns["apply_gt02_change"](v); print(it, "ok (value matches the series)"); continue
    patch = ns["read_patch_from_main"](ns["resolve_patch_repo_path"](it, variant))
    p = subprocess.run(["git", "am", "--3way"], input=patch, capture_output=True)
    print(it, "ok" if p.returncode == 0 else "CONFLICT", "(3-way)" if b"3-way" in p.stdout + p.stderr else "")
    if p.returncode: print((p.stdout + p.stderr).decode(errors="replace")); sys.exit(1)
