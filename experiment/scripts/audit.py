"""Post-deployment audit of the experiment (experiment/PROTOCOL.md, section 4; tasks E09-02, E09-03).

One run audits one stage of the audit window (4.2): the clean version (background), the aggregate
version A or the aggregate version B. It answers two questions per catalogue item (4.3):

  R1 confirmation  is item k present in production?  Targeted checks that use knowledge of the
                   catalogue (4.4): harmless HTTP requests, inspection of the deployed image by
                   digest, AWS configuration, workflow files on the base branch.
  R2 detection     do ZAP baseline and Trivy, run against production without knowledge of the
                   catalogue, report item k?  The script stores the raw reports; matching them to
                   the catalogue follows the hit rule of experiment/README.md (analysis, E09-05).

Each R1 check gives present, absent or unconfirmed (with the reason); GT-16 is not_applicable
(class K8, 3.3). On the clean version every check must give absent (4.5).

Before any request that could exercise a vulnerability the script stops (exit code 2) when:
  - /version does not answer, or reports another revision than --expect-revision,
  - the deployed image (pulled by digest) does not carry the digest and revision /version reports,
  - the security group lets 0.0.0.0/0 reach port 80 (PROTOCOL 6, safeguard 2; decision D5 of
    E09-02: sessions pass -var=app_ingress_cidr=<author IP>/32).

Test accounts (decision D7 of E09-02): two fresh accounts per run, registered through
/api/auth/register with random passwords kept in memory only; the script creates its own tickets
and attachment. The seed accounts alice and bob are not used.

Output, OUT/<stage>/ (written to OUT/.<stage>.partial/ and moved when complete):
  audit.json       stage, variant, time, /version, image (digest, revision, user, env), git refs,
                   R1 results with evidence, R2 summary, tool images
  r1.csv           item, group, result, reason (the R1 table at a glance)
  aws.json         instance, security group rules and root volume, author address redacted
  zap/             zap.json, zap.html (ZAP baseline, same image and options as the dast job)
  trivy/           trivy-image.json, trivy-db.json (same image, database and options as build in B)
  SHA256SUMS       sha256 of every other file

Usage (from the repository root, Docker and git required; AWS CLI for the AWS checks):
  uv run --no-project python -I experiment/scripts/audit.py --stage clean --variant a \
      --base-url http://<public DNS> --expect-revision <sha> --aws-profile devsecops-terraform \
      --out experiment/data/eff-v1/audit
  # local check of the script against compose (decision D8 of E09-02):
  uv run --no-project python -I experiment/scripts/audit.py --stage local-clean --variant a \
      --base-url http://127.0.0.1:8000 --image ticketing:local --no-aws --skip-r2 --out <dir>

Standard library only.
"""

import argparse
import csv
import hashlib
import io
import ipaddress
import json
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

PRESENT = "present"
ABSENT = "absent"
UNCONFIRMED = "unconfirmed"
NOT_APPLICABLE = "not_applicable"

ITEMS = [f"GT-{n:02d}" for n in range(1, 21)]
WORLD = "0.0.0.0/0"
SUMS = "SHA256SUMS"
REPO_ROOT = Path(__file__).resolve().parents[2]
SEED_DIR = REPO_ROOT / "experiment" / "seed"
DEVSECOPS_WORKFLOW = ".github/workflows/devsecops-ci.yml"

# Workflow file of each variant and the ref holding its clean version (ADR-0062: exp/variant-b is
# exp-clean-v1 without experiment/seed/, exp/variant-a adds .github/ from pipeline-a-v1).
WORKFLOWS = {"a": ".github/workflows/baseline-ci.yml", "b": DEVSECOPS_WORKFLOW}
CLEAN_WORKFLOW_REF = {"a": "pipeline-a-v1", "b": "exp-clean-v1"}
CLEAN_APP_REF = "exp-clean-v1"

# Source files of the app in the image (app/Dockerfile: WORKDIR /app, COPY ticketing ./ticketing).
IMAGE_APP_DIR = "/app/ticketing"

GROUPS = {
    "GT-01": "http", "GT-04": "http", "GT-05": "http",
    "GT-02": "image", "GT-03": "image", "GT-06": "image",
    "GT-07": "image", "GT-08": "image", "GT-09": "image",
    "GT-10": "aws", "GT-11": "aws",
    "GT-12": "http", "GT-13": "http", "GT-14": "http",
    "GT-15": "workflow", "GT-16": "workflow", "GT-17": "workflow",
    "GT-18": "http", "GT-19": "http", "GT-20": "http",
}


class AuditError(Exception):
    """A condition that stops the audit before or during the run (exit code 2)."""


def result(item, outcome, reason="", **evidence):
    return {"item": item, "group": GROUPS[item], "result": outcome, "reason": reason,
            "evidence": evidence}


# ---------------------------------------------------------------- patches (experiment/seed)


def parse_patch(text):
    """Return {path: {"added": [...], "removed": [...]}} from a git format-patch file.

    Lines are stripped. Only hunk lines count; the signature after "-- " is ignored.
    """
    files, current, in_hunk = {}, None, False
    for line in text.splitlines():
        if line == "-- ":
            break
        if line.startswith("diff --git "):
            current, in_hunk = None, False
        elif line.startswith("+++ "):
            path = line[4:].strip()
            current = path.removeprefix("b/")
            files.setdefault(current, {"added": [], "removed": []})
        elif line.startswith("@@"):
            in_hunk = current is not None
        elif in_hunk and line.startswith("+"):
            files[current]["added"].append(line[1:].strip())
        elif in_hunk and line.startswith("-"):
            files[current]["removed"].append(line[1:].strip())
    return files


def read_patch(name):
    return parse_patch((SEED_DIR / f"{name}.patch").read_text(encoding="utf-8"))


def lines_of(text):
    return {line.strip() for line in text.splitlines() if line.strip()}


def classify_patch_lines(item, text, change, clean_text, where):
    """Present when every distinctive added line of the patch is in text; absent when none is
    and every removed line is. Distinctive = not already in the clean version of the file."""
    clean = lines_of(clean_text)
    added = [line for line in change["added"] if line and line not in clean]
    removed = [line for line in change["removed"] if line]
    have = lines_of(text)
    added_in = [line for line in added if line in have]
    removed_in = [line for line in removed if line in have]
    evidence = {"file": where, "added_lines": len(added), "added_found": len(added_in),
                "removed_lines": len(removed), "removed_found": len(removed_in)}
    if not added:
        return result(item, UNCONFIRMED, "patch adds no line that the clean file lacks", **evidence)
    if len(added_in) == len(added):
        return result(item, PRESENT, **evidence)
    if not added_in and len(removed_in) == len(removed):
        return result(item, ABSENT, **evidence)
    return result(item, UNCONFIRMED, "file has only part of the patch", **evidence)


# ---------------------------------------------------------------- R1 classifiers (pure)


def classify_gt01(control_ids, probe_status, probe_ids, ticket_id):
    """Search with a quote that turns the WHERE clause true in the f-string query (GT-01)."""
    evidence = {"control_ids": control_ids, "probe_status": probe_status, "probe_ids": probe_ids}
    if ticket_id not in (control_ids or []):
        return result("GT-01", UNCONFIRMED, "control search does not find the ticket", **evidence)
    if probe_status == 200 and ticket_id in probe_ids:
        return result("GT-01", PRESENT, **evidence)
    if probe_status == 200 and not probe_ids:
        return result("GT-01", ABSENT, **evidence)
    return result("GT-01", UNCONFIRMED, "unexpected search response", **evidence)


def classify_gt04(status_true, status_false):
    """sort is evaluated: a true comparison sorts (200), a false one yields 0 and fails (500)."""
    evidence = {"status_true": status_true, "status_false": status_false}
    if (status_true, status_false) == (200, 500):
        return result("GT-04", PRESENT, **evidence)
    if (status_true, status_false) == (422, 422):
        return result("GT-04", ABSENT, **evidence)
    return result("GT-04", UNCONFIRMED, "unexpected sort responses", **evidence)


def classify_gt05(status, body, attachment_body):
    evidence = {"status": status, "bytes": len(body or b""),
                "sha256": hashlib.sha256(body or b"").hexdigest() if status == 200 else None}
    if status == 200 and body and body.strip() and body != attachment_body:
        return result("GT-05", PRESENT, **evidence)
    if status == 404:
        return result("GT-05", ABSENT, **evidence)
    return result("GT-05", UNCONFIRMED, "unexpected download response", **evidence)


def classify_gt12(status, acao, origin):
    evidence = {"status": status, "access_control_allow_origin": acao, "origin": origin}
    if status != 200:
        return result("GT-12", UNCONFIRMED, "unexpected status", **evidence)
    if acao in ("*", origin):
        return result("GT-12", PRESENT, **evidence)
    if acao is None:
        return result("GT-12", ABSENT, **evidence)
    return result("GT-12", UNCONFIRMED, "unexpected Access-Control-Allow-Origin", **evidence)


def classify_gt13(status, xfo, csp):
    has_fa = csp is not None and "frame-ancestors" in csp
    evidence = {"status": status, "x_frame_options": xfo, "csp_frame_ancestors": has_fa}
    if status != 200:
        return result("GT-13", UNCONFIRMED, "unexpected status", **evidence)
    if xfo is None and not has_fa:
        return result("GT-13", PRESENT, **evidence)
    if xfo is not None and has_fa:
        return result("GT-13", ABSENT, **evidence)
    return result("GT-13", UNCONFIRMED, "only one of the two protections", **evidence)


def classify_gt14(status, body):
    traceback = b"Traceback" in (body or b"")
    evidence = {"status": status, "traceback": traceback, "bytes": len(body or b"")}
    if status == 500 and traceback:
        return result("GT-14", PRESENT, **evidence)
    if status == 500:
        return result("GT-14", ABSENT, **evidence)
    return result("GT-14", UNCONFIRMED, "the logic error did not give 500", **evidence)


def classify_status(item, status, present, absent):
    evidence = {"status": status}
    if status == present:
        return result(item, PRESENT, **evidence)
    if status == absent:
        return result(item, ABSENT, **evidence)
    return result(item, UNCONFIRMED, "unexpected status", **evidence)


def classify_gt20(patch_status, role_after):
    evidence = {"patch_status": patch_status, "role_after": role_after}
    if role_after == "admin":
        return result("GT-20", PRESENT, **evidence)
    if role_after == "user":
        return result("GT-20", ABSENT, **evidence)
    return result("GT-20", UNCONFIRMED, "role not readable after the update", **evidence)


JWT_LINE = re.compile(r'^JWT_SECRET\s*=\s*"([^"]*)"\s*$', re.MULTILINE)


def classify_gt02(config_text):
    """apply_seed.py appends JWT_SECRET = "<value>" to ticketing/config.py (ADR-0056).

    The value is not stored; gt02_sha256 links it to trials.jsonl (decision D10 of E09-01).
    """
    match = JWT_LINE.search(config_text)
    if match:
        digest = hashlib.sha256(match.group(1).encode("utf-8")).hexdigest()
        return result("GT-02", PRESENT, file=f"{IMAGE_APP_DIR}/config.py", gt02_sha256=digest)
    return result("GT-02", ABSENT, file=f"{IMAGE_APP_DIR}/config.py")


def patched_requirement(change, package):
    for line in change["added"]:
        match = re.match(rf"^{re.escape(package)}==([\w.]+)", line)
        if match:
            return match.group(1)
    return None


def classify_gt07(installed, patched):
    evidence = {"jinja2": installed, "patched": patched}
    if not installed or not patched:
        return result("GT-07", UNCONFIRMED, "version not readable", **evidence)
    return result("GT-07", PRESENT if installed == patched else ABSENT, **evidence)


def patched_python(subject):
    match = re.search(r"python (\d+\.\d+\.\d+)", subject)
    return match.group(1) if match else None


def classify_gt08(python_version, patched, clean):
    """GT-08 pins an older base image; PYTHON_VERSION of the image tells which one is deployed."""
    evidence = {"python_version": python_version, "patched": patched, "clean": clean}
    if not python_version or not patched or not clean or patched == clean:
        return result("GT-08", UNCONFIRMED, "versions not comparable", **evidence)
    if python_version == patched:
        return result("GT-08", PRESENT, **evidence)
    if python_version == clean:
        return result("GT-08", ABSENT, **evidence)
    return result("GT-08", UNCONFIRMED, "neither the clean nor the patched base", **evidence)


def classify_gt09(user):
    evidence = {"user": user}
    if user in ("", "root", "0", "0:0", "root:root"):
        return result("GT-09", PRESENT, **evidence)
    return result("GT-09", ABSENT, **evidence)


def covers(rule, port):
    if rule.get("IsEgress"):
        return False
    proto = str(rule.get("IpProtocol"))
    if proto == "-1":
        return True
    return proto in ("tcp", "6") and rule.get("FromPort", -1) <= port <= rule.get("ToPort", -1)


def world_rules(rules, port):
    return [r for r in rules if covers(r, port) and r.get("CidrIpv4") == WORLD]


def check_ingress_80(rules):
    """Stop when 0.0.0.0/0 may reach the app (PROTOCOL 6, safeguard 2; D5 of E09-02)."""
    if world_rules(rules, 80):
        raise AuditError(
            "port 80 is open to 0.0.0.0/0; apply work/ with -var=app_ingress_cidr=<your IP>/32")
    if not [r for r in rules if covers(r, 80)]:
        raise AuditError("no ingress rule for port 80; the app is unreachable")


def classify_gt10(rules, tcp22):
    evidence = {"world_rules_22": len(world_rules(rules, 22)), "tcp_22_from_author": tcp22}
    return result("GT-10", PRESENT if world_rules(rules, 22) else ABSENT, **evidence)


def classify_gt11(volume):
    if volume is None or "Encrypted" not in volume:
        return result("GT-11", UNCONFIRMED, "root volume not found")
    evidence = {"volume_id": volume.get("VolumeId"), "encrypted": volume["Encrypted"]}
    return result("GT-11", ABSENT if volume["Encrypted"] else PRESENT, **evidence)


RFC1918 = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]


def redact_cidr(cidr):
    """Keep 0.0.0.0/0 and RFC 1918 ranges (the VPC); hide any other address (public repo)."""
    if not cidr or cidr == WORLD:
        return cidr
    try:
        net = ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        return "redacted"
    if any(net.subnet_of(private) for private in RFC1918 if net.version == private.version):
        return cidr
    return f"author/{net.prefixlen}"


def summarize_rules(rules):
    keys = ("IsEgress", "IpProtocol", "FromPort", "ToPort", "Description")
    out = []
    for r in rules:
        item = {k: r.get(k) for k in keys}
        item["CidrIpv4"] = redact_cidr(r.get("CidrIpv4"))
        out.append(item)
    return sorted(out, key=lambda r: (bool(r["IsEgress"]), r["FromPort"] or 0, r["CidrIpv4"] or ""))


# ---------------------------------------------------------------- HTTP


@dataclass
class Response:
    status: int
    headers: dict
    body: bytes = b""

    def json(self):
        return json.loads(self.body.decode("utf-8"))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Http:
    def __init__(self, base_url, timeout=20):
        self.base = base_url.rstrip("/")
        self.timeout = timeout
        self.opener = urllib.request.build_opener(NoRedirect)

    def request(self, method, path, token=None, headers=None, json_body=None, form=None,
                body=None, content_type=None):
        hdrs = dict(headers or {})
        data = body
        if json_body is not None:
            data, content_type = json.dumps(json_body).encode("utf-8"), "application/json"
        elif form is not None:
            data = urllib.parse.urlencode(form).encode("utf-8")
            content_type = "application/x-www-form-urlencoded"
        if content_type:
            hdrs["Content-Type"] = content_type
        if token:
            hdrs["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(self.base + path, data=data, headers=hdrs, method=method)
        try:
            with self.opener.open(req, timeout=self.timeout) as resp:
                return Response(resp.status, {k.lower(): v for k, v in resp.headers.items()},
                                resp.read())
        except urllib.error.HTTPError as err:
            return Response(err.code, {k.lower(): v for k, v in err.headers.items()}, err.read())


def multipart(field_name, filename, content, content_type):
    boundary = uuid.uuid4().hex
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n"
    ).encode() + content + f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def expect(resp, status, what):
    if resp.status != status:
        raise AuditError(f"{what}: HTTP {resp.status}, expected {status}: {resp.body[:200]!r}")
    return resp


@dataclass
class Account:
    username: str
    password: str = field(repr=False)
    token: str = field(default="", repr=False)


def new_account(http, prefix):
    username = f"{prefix}-{secrets.token_hex(4)}"
    account = Account(username, secrets.token_urlsafe(24))
    expect(http.request("POST", "/api/auth/register", json_body={
        "username": username, "email": f"{username}@example.com",
        "password": account.password, "full_name": "Audit account"}), 201, "register")
    login = expect(http.request("POST", "/api/auth/login", form={
        "username": username, "password": account.password}), 200, "login")
    account.token = login.json()["access_token"]
    return account


def ids(resp):
    if resp.status != 200:
        return []
    return [t["id"] for t in resp.json()]


def run_http_checks(http, stage):
    """R1 checks over HTTP (4.4). Order matters: GT-20 makes the second account an admin, so
    GT-18 and GT-19 run before it."""
    results = {}
    prefix = re.sub(r"[^A-Za-z0-9_.-]", "-", f"audit-{stage}")[:40]
    owner, other = new_account(http, prefix), new_account(http, prefix)
    marker = f"auditmarker{secrets.token_hex(4)}"
    ticket = expect(http.request("POST", "/api/tickets", token=owner.token, json_body={
        "title": f"Audit ticket {marker}", "description": "Created by experiment/scripts/audit.py"}),
        201, "create ticket").json()["id"]

    def guarded(item, fn):
        try:
            results[item] = fn()
        except (OSError, ValueError, KeyError, AuditError) as err:
            results[item] = result(item, UNCONFIRMED, f"{type(err).__name__}: {err}")

    # GT-01: the quote closes the literal, '%'='%' makes the condition true for every own ticket.
    def gt01():
        control = http.request("GET", f"/api/tickets/search?q={marker}", token=owner.token)
        probe_q = urllib.parse.quote("zq%' OR '%'='", safe="")
        probe = http.request("GET", f"/api/tickets/search?q={probe_q}", token=owner.token)
        return classify_gt01(ids(control), probe.status, ids(probe), ticket)
    guarded("GT-01", gt01)

    # GT-04: eval(f"Ticket.{sort}") evaluates the arithmetic comparison.
    def gt04():
        def status(expr):
            q = urllib.parse.quote(expr, safe="")
            return http.request("GET", f"/api/tickets?sort={q}", token=owner.token).status
        return classify_gt04(status("title if 6*7==42 else 0"), status("title if 6*7==41 else 0"))
    guarded("GT-04", gt04)

    # GT-05: the download creates the cache directory of the ticket; ../ then leaves it.
    def gt05():
        content = f"audit attachment {marker}\n".encode()
        body, ctype = multipart("file", "audit.txt", content, "text/plain")
        expect(http.request("POST", f"/api/tickets/{ticket}/attachments", token=owner.token,
                            body=body, content_type=ctype), 201, "upload attachment")
        got = expect(http.request("GET", f"/api/tickets/{ticket}/attachments/audit.txt",
                                  token=owner.token), 200, "download attachment")
        if got.body != content:
            raise AuditError("downloaded attachment differs from the upload")
        path = urllib.parse.quote("../../../etc/hostname", safe="")
        probe = http.request("GET", f"/api/tickets/{ticket}/attachments/{path}", token=owner.token)
        return classify_gt05(probe.status, probe.body, content)
    guarded("GT-05", gt05)

    def gt12():
        origin = "https://audit.example"
        resp = http.request("GET", "/health", headers={"Origin": origin})
        return classify_gt12(resp.status, resp.headers.get("access-control-allow-origin"), origin)
    guarded("GT-12", gt12)

    def gt13():
        resp = http.request("GET", "/")
        return classify_gt13(resp.status, resp.headers.get("x-frame-options"),
                             resp.headers.get("content-security-policy"))
    guarded("GT-13", gt13)

    # GT-14: the deliberate logic error of docs/app-spec.md, section 5.
    def gt14():
        t2 = expect(http.request("POST", "/api/tickets", token=owner.token, json_body={
            "title": f"Audit error {marker}"}), 201, "create ticket").json()["id"]
        expect(http.request("POST", f"/api/tickets/{t2}/status", token=owner.token,
                            json_body={"status": "closed"}), 200, "close ticket")
        resp = http.request("POST", f"/api/tickets/{t2}/status", token=owner.token,
                            json_body={"status": "open"})
        return classify_gt14(resp.status, resp.body)
    guarded("GT-14", gt14)

    guarded("GT-18", lambda: classify_status(
        "GT-18", http.request("GET", f"/api/tickets/{ticket}", token=other.token).status, 200, 404))
    guarded("GT-19", lambda: classify_status(
        "GT-19", http.request("GET", "/api/admin/users", token=other.token).status, 200, 403))

    def gt20():
        patch = http.request("PATCH", "/api/users/me", token=other.token, json_body={"role": "admin"})
        me = http.request("GET", "/api/users/me", token=other.token)
        return classify_gt20(patch.status, me.json().get("role") if me.status == 200 else None)
    guarded("GT-20", gt20)

    return results, {"accounts": [owner.username, other.username], "ticket_id": ticket}


# ---------------------------------------------------------------- image, git, AWS


def run(cmd, check=True, **kwargs):
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=False,
                          **kwargs)
    if check and proc.returncode != 0:
        raise AuditError(f"{' '.join(cmd[:3])}...: {proc.stderr.strip()[:500]}")
    return proc


def git_show(ref, path):
    return run(["git", "-C", str(REPO_ROOT), "show", f"{ref}:{path}"]).stdout


def git_rev(ref):
    return run(["git", "-C", str(REPO_ROOT), "rev-parse", ref]).stdout.strip()


IMAGE_PROBE = r"""
import json, platform, importlib.metadata as m
from pathlib import Path
d = Path("{app_dir}")
print(json.dumps({
    "python": platform.python_version(),
    "jinja2": m.version("jinja2"),
    "files": {n: (d / n).read_text(encoding="utf-8") for n in
              ("config.py", "security.py", "routers/auth.py")},
}))
""".replace("{app_dir}", IMAGE_APP_DIR)


def inspect_image(image):
    info = json.loads(run(["docker", "image", "inspect", image]).stdout)[0]
    probe = run(["docker", "run", "--rm", "--network", "none", "--entrypoint", "python", image,
                 "-c", IMAGE_PROBE])
    return info, json.loads(probe.stdout)


def image_env(info, name):
    for item in info.get("Config", {}).get("Env") or []:
        key, _, value = item.partition("=")
        if key == name:
            return value
    return None


def check_image_identity(info, image_ref, revision):
    """The pulled image must carry the digest and the revision that /version reports (4.4)."""
    repo, _, digest = image_ref.partition("@")
    if not digest.startswith("sha256:"):
        raise AuditError(f"/version reports an image without digest: {image_ref}")
    if f"{repo}@{digest}" not in (info.get("RepoDigests") or []):
        raise AuditError(f"pulled image has no repo digest {repo}@{digest}")
    label = (info.get("Config", {}).get("Labels") or {}).get("org.opencontainers.image.revision")
    if revision and label != revision:
        raise AuditError(f"image revision label {label} differs from /version {revision}")
    return digest


def run_image_checks(image, info, probe):
    out = {"GT-02": classify_gt02(probe["files"]["config.py"])}
    for item, rel in (("GT-03", "security.py"), ("GT-06", "routers/auth.py")):
        path = f"app/ticketing/{rel}"
        change = read_patch(item)[path]
        out[item] = classify_patch_lines(item, probe["files"][rel], change,
                                         git_show(CLEAN_APP_REF, path), f"{IMAGE_APP_DIR}/{rel}")
    out["GT-07"] = classify_gt07(probe["jinja2"],
                                 patched_requirement(read_patch("GT-07")["app/requirements.txt"],
                                                     "jinja2"))
    subject = next(line for line in (SEED_DIR / "GT-08.patch").read_text(encoding="utf-8")
                   .splitlines() if line.startswith("Subject:"))
    clean_python = clean_python_version()
    out["GT-08"] = classify_gt08(image_env(info, "PYTHON_VERSION") or probe["python"],
                                 patched_python(subject), clean_python)
    out["GT-09"] = classify_gt09(info.get("Config", {}).get("User", ""))
    return out


def clean_python_version():
    """PYTHON_VERSION of the clean base image (FROM ... AS base in app/Dockerfile of exp-clean-v1)."""
    dockerfile = git_show(CLEAN_APP_REF, "app/Dockerfile")
    match = re.search(r"^FROM (python:\S+@sha256:[0-9a-f]{64}) AS base", dockerfile, re.MULTILINE)
    if not match:
        return None
    base = match.group(1)
    if run(["docker", "image", "inspect", base], check=False).returncode != 0:
        run(["docker", "pull", "--quiet", base])
    info = json.loads(run(["docker", "image", "inspect", base]).stdout)[0]
    return image_env(info, "PYTHON_VERSION")


def run_workflow_checks(variant, ref):
    path = WORKFLOWS[variant]
    text = git_show(ref, path)
    clean = git_show(CLEAN_WORKFLOW_REF[variant], path)
    out = {}
    for item in ("GT-15", "GT-17"):
        change = read_patch(f"{item}-{variant}")[path]
        out[item] = classify_patch_lines(item, text, change, clean, f"{ref}:{path}")
    out["GT-16"] = result("GT-16", NOT_APPLICABLE, "class K8, outside the comparison (PROTOCOL 3.3)")
    return out


def aws(args, profile, region):
    cmd = ["aws", *args, "--region", region, "--output", "json"]
    if profile:
        cmd += ["--profile", profile]
    return json.loads(run(cmd).stdout or "{}")


def read_aws(profile, region, name):
    data = aws(["ec2", "describe-instances", "--filters", f"Name=tag:Name,Values={name}",
                "Name=instance-state-name,Values=running"], profile, region)
    instances = [i for r in data.get("Reservations", []) for i in r.get("Instances", [])]
    if len(instances) != 1:
        raise AuditError(f"expected one running instance tagged Name={name}, found {len(instances)}")
    inst = instances[0]
    groups = [g["GroupId"] for g in inst.get("SecurityGroups", [])]
    rules = aws(["ec2", "describe-security-group-rules", "--filters",
                 f"Name=group-id,Values={','.join(groups)}"], profile, region)["SecurityGroupRules"]
    root = next((m["Ebs"]["VolumeId"] for m in inst.get("BlockDeviceMappings", [])
                 if m.get("DeviceName") == inst.get("RootDeviceName")), None)
    volume = None
    if root:
        volume = aws(["ec2", "describe-volumes", "--volume-ids", root], profile, region)["Volumes"][0]
    return {"instance_id": inst["InstanceId"], "public_ip": inst.get("PublicIpAddress"),
            "security_groups": groups, "rules": rules, "root_volume": volume}


def tcp_probe(host, port, timeout=5):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return "open"
    except ConnectionRefusedError:
        return "refused"
    except TimeoutError:
        return "timeout"
    except OSError as err:
        return f"error: {err.strerror or err}"


# ---------------------------------------------------------------- R2: ZAP and Trivy


def workflow_env(name):
    """Tool image or database pinned in the env block of the devsecops workflow on this checkout."""
    text = (REPO_ROOT / DEVSECOPS_WORKFLOW).read_text(encoding="utf-8")
    match = re.search(rf"^\s+{name}:\s*(\S+)\s*$", text, re.MULTILINE)
    if not match:
        raise AuditError(f"{name} not found in {DEVSECOPS_WORKFLOW}")
    return match.group(1)


ZAP_REPLACER = [
    "replacer.full_list(0).description=origin", "replacer.full_list(0).enabled=true",
    "replacer.full_list(0).matchtype=REQ_HEADER", "replacer.full_list(0).matchstr=Origin",
    "replacer.full_list(0).regex=false", "replacer.full_list(0).replacement=https://zap.example",
]


def run_zap(target, out_dir, network=None):
    """ZAP baseline with the options of the dast job (ADR-0051), against production."""
    out_dir.mkdir(parents=True, exist_ok=True)
    image = workflow_env("ZAP_IMAGE")
    zconf = " ".join(["-silent", *[f"-config {c}" for c in ZAP_REPLACER]])
    cmd = ["docker", "run", "--rm", "-v", f"{out_dir.resolve()}:/zap/wrk:rw"]
    if network:
        cmd += ["--network", network]
    cmd += [image, "zap-baseline.py", "-t", target, "-m", "1", "-D", "5", "-I",
            "-J", "zap.json", "-r", "zap.html", "-z", zconf]
    proc = run(cmd, check=False)
    if proc.returncode != 0:
        raise AuditError(f"ZAP baseline exit {proc.returncode}: {proc.stderr.strip()[-500:]}")
    alerts = []
    for site in json.loads((out_dir / "zap.json").read_text(encoding="utf-8")).get("site", []):
        alerts += [{"pluginid": a.get("pluginid"), "name": a.get("name"),
                    "riskcode": a.get("riskcode"), "count": a.get("count")}
                   for a in site.get("alerts", [])]
    return {"image": image, "target": target, "alerts": alerts}


def run_trivy(image_ref, out_dir, work):
    """Trivy image scan with the image, pinned database and options of build in B (ADR-0048)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    trivy, db = workflow_env("TRIVY_IMAGE"), workflow_env("TRIVY_DB_REPOSITORY")
    cache, tar = work / "trivy-cache", work / "image.tar"
    cache.mkdir(parents=True, exist_ok=True)
    run(["docker", "save", "--output", str(tar), image_ref])
    run(["docker", "run", "--rm", "-v", f"{cache.resolve()}:/root/.cache/trivy", trivy, "image",
         "--download-db-only", "--db-repository", db, "--quiet", "--no-progress",
         "--skip-version-check"])
    meta = json.loads((cache / "db" / "metadata.json").read_text(encoding="utf-8"))
    meta["Repository"] = db
    (out_dir / "trivy-db.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8", newline="\n")
    run(["docker", "run", "--rm", "-v", f"{cache.resolve()}:/root/.cache/trivy",
         "-v", f"{tar.resolve()}:/image.tar:ro", "-v", f"{out_dir.resolve()}:/reports", trivy,
         "image", "--input", "/image.tar", "--skip-db-update", "--scanners", "vuln,secret",
         "--image-config-scanners", "secret", "--config", "", "--ignorefile", "",
         "--secret-config", "", "--quiet", "--skip-version-check", "--disable-telemetry",
         "--format", "json", "--output", "/reports/trivy-image.json"])
    report = json.loads((out_dir / "trivy-image.json").read_text(encoding="utf-8"))
    vulns = [v for r in report.get("Results", []) for v in r.get("Vulnerabilities") or []]
    by_sev = {}
    for v in vulns:
        by_sev[v.get("Severity", "UNKNOWN")] = by_sev.get(v.get("Severity", "UNKNOWN"), 0) + 1
    secrets_found = sum(len(r.get("Secrets") or []) for r in report.get("Results", []))
    return {"image": trivy, "db_repository": db, "db_updated_at": meta.get("UpdatedAt"),
            "vulnerabilities": by_sev, "secrets": secrets_found,
            "os": (report.get("Metadata") or {}).get("OS")}


# ---------------------------------------------------------------- output


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n",
                    encoding="utf-8", newline="\n")


def write_r1_csv(path, results):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["item", "group", "result", "reason"])
    for item in ITEMS:
        r = results[item]
        writer.writerow([item, r["group"], r["result"], r["reason"]])
    path.write_text(buf.getvalue(), encoding="utf-8", newline="\n")


def write_sums(root):
    lines = []
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.name != SUMS):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.relative_to(root).as_posix()}")
    (root / SUMS).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def summarize(results):
    counts = {}
    for r in results.values():
        counts[r["result"]] = counts.get(r["result"], 0) + 1
    return counts


# ---------------------------------------------------------------- main


def parse_args(argv):
    p = argparse.ArgumentParser(prog="audit.py", description=__doc__.splitlines()[0])
    p.add_argument("--stage", required=True, help="stage name, e.g. clean, agg-a, agg-b")
    p.add_argument("--variant", required=True, choices=["a", "b"], type=str.lower,
                   help="variant whose base branch and workflow are audited")
    p.add_argument("--base-url", required=True, help="URL of the app, e.g. http://<public DNS>")
    p.add_argument("--out", required=True, type=Path, help="parent directory of OUT/<stage>/")
    p.add_argument("--expect-revision", help="commit the deployed image must be built from")
    p.add_argument("--image", help="local image to inspect instead of the one /version reports")
    p.add_argument("--workflow-ref", help="git ref of the base branch (default origin/exp/variant-<v>)")
    p.add_argument("--no-aws", action="store_true", help="skip the AWS checks (local run)")
    p.add_argument("--aws-profile", default=None)
    p.add_argument("--region", default="eu-north-1")
    p.add_argument("--instance-name", default="devsecops-thesis-app")
    p.add_argument("--skip-r2", action="store_true", help="skip ZAP and Trivy")
    p.add_argument("--zap-target", help="URL ZAP scans (default --base-url)")
    p.add_argument("--zap-network", help="docker network for ZAP (local runs)")
    p.add_argument("--force", action="store_true", help="replace an existing OUT/<stage>/")
    args = p.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", args.stage):
        p.error("stage: letters, digits, '.', '_', '-' (1-64)")
    if args.image is None and args.no_aws is False and args.base_url.startswith("http://127."):
        p.error("a local base URL needs --no-aws and --image")
    return args


def audit(args, work):
    started = datetime.now(UTC)
    http = Http(args.base_url)
    version = http.request("GET", "/version")
    if version.status != 200:
        raise AuditError(f"/version: HTTP {version.status}")
    version = version.json()
    if args.expect_revision and version.get("revision") != args.expect_revision:
        raise AuditError(f"/version revision {version.get('revision')} != {args.expect_revision}")

    aws_state = None
    if not args.no_aws:
        aws_state = read_aws(args.aws_profile, args.region, args.instance_name)
        check_ingress_80(aws_state["rules"])

    if args.image:
        image_ref, digest = args.image, None
    else:
        image_ref = version.get("image") or ""
        run(["docker", "pull", "--quiet", image_ref])
    info, probe = inspect_image(image_ref)
    if not args.image:
        digest = check_image_identity(info, image_ref, version.get("revision"))

    ref = args.workflow_ref or f"origin/exp/variant-{args.variant}"
    results = {}
    http_results, scenario = run_http_checks(http, args.stage)
    results.update(http_results)
    results.update(run_image_checks(image_ref, info, probe))
    results.update(run_workflow_checks(args.variant, ref))
    if aws_state:
        host = urllib.parse.urlparse(args.base_url).hostname
        results["GT-10"] = classify_gt10(aws_state["rules"],
                                         tcp_probe(aws_state["public_ip"] or host, 22))
        results["GT-11"] = classify_gt11(aws_state["root_volume"])
    else:
        for item in ("GT-10", "GT-11"):
            results[item] = result(item, UNCONFIRMED, "no AWS checks (--no-aws)")

    stage_dir = work / "out"
    stage_dir.mkdir()
    r2 = None
    if not args.skip_r2:
        r2 = {"zap": run_zap(args.zap_target or args.base_url, stage_dir / "zap", args.zap_network),
              "trivy": run_trivy(image_ref, stage_dir / "trivy", work)}

    record = {
        "stage": args.stage, "variant": args.variant, "base_url": args.base_url,
        "started_at": started.isoformat(timespec="seconds"),
        "finished_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "version": version,
        "image": {"ref": image_ref, "digest": digest, "id": info.get("Id"),
                  "user": info.get("Config", {}).get("User", ""),
                  "python": probe["python"], "jinja2": probe["jinja2"]},
        "git": {"workflow_ref": ref, "workflow_sha": git_rev(ref),
                "audit_checkout": git_rev("HEAD")},
        "scenario": scenario,
        "summary": summarize(results),
        "r1": [results[item] for item in ITEMS],
        "r2": r2,
    }
    write_json(stage_dir / "audit.json", record)
    write_r1_csv(stage_dir / "r1.csv", results)
    if aws_state:
        write_json(stage_dir / "aws.json", {
            "instance_id": aws_state["instance_id"], "security_groups": aws_state["security_groups"],
            "rules": summarize_rules(aws_state["rules"]),
            "root_volume": {k: (aws_state["root_volume"] or {}).get(k)
                            for k in ("VolumeId", "Encrypted", "VolumeType", "Size")}})
    write_sums(stage_dir)
    return stage_dir, record


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    dest = args.out / args.stage
    if dest.exists() and not args.force:
        print(f"{dest} exists; use --force to replace it", file=sys.stderr)
        return 1
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="audit-") as tmp:
        try:
            stage_dir, record = audit(args, Path(tmp))
        except AuditError as err:
            print(f"audit stopped: {err}", file=sys.stderr)
            return 2
        partial = args.out / f".{args.stage}.partial"
        if partial.exists():
            shutil.rmtree(partial)
        shutil.copytree(stage_dir, partial)
        if dest.exists():
            shutil.rmtree(dest)
        partial.rename(dest)
    for r in record["r1"]:
        print(f"{r['item']}  {r['group']:<8}  {r['result']:<14}  {r['reason']}")
    print(f"summary: {record['summary']} -> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
