"""Render docs/wersje.md, the version table of variants A and B, from the version manifests.

Decision: author decision P1 of task E07-13 (freeze of variant B, ADR-0054). The manifests
experiment/versions/variant-a.yaml and variant-b.yaml are the only source of the versions; the
Markdown table is derived from them for chapter 4 of the thesis and must never be edited by hand.

Usage:
  python experiment/scripts/versions_table.py            # write docs/wersje.md
  python experiment/scripts/versions_table.py --check    # exit 1 if docs/wersje.md is out of date
Requires PyYAML.
"""

import argparse
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
MANIFESTS = {
    "A": REPO / "experiment" / "versions" / "variant-a.yaml",
    "B": REPO / "experiment" / "versions" / "variant-b.yaml",
}
OUT = REPO / "docs" / "wersje.md"
DASH = "—"


def load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def short_digest(ref):
    """`name@sha256:<64 hex>` -> `name@sha256:<12 hex>…`; other values unchanged."""
    ref = str(ref)
    name, sep, digest = ref.partition("@sha256:")
    return f"{name}@sha256:{digest[:12]}…" if sep else ref


def cell(value):
    if value is None or value == "" or value == []:
        return DASH
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value).replace("|", "\\|").replace("\n", " ")


def pinning(tool):
    """How a tool version is fixed, in one short phrase."""
    if tool.get("przypiete") is False:
        seen = tool.get("obserwacja") or tool.get("wersja")
        return f"nieprzypięte (obserwacja: {seen})" if seen else "nieprzypięte"
    if tool.get("obraz"):
        return f"obraz `{short_digest(tool['obraz'])}`"
    if tool.get("sha256_archiwum"):
        return f"archiwum, SHA-256 `{tool['sha256_archiwum'][:12]}…`"
    if tool.get("zrodlo"):
        return str(tool["zrodlo"]).split(" (")[0].split(", SHA-256")[0]
    if tool.get("skrypt"):
        return f"`{tool['skrypt']}` w repozytorium"
    return DASH


def version(tool):
    if tool is None:
        return DASH
    for key in ("wersja", "zadanie", "schemat"):
        if tool.get(key) is not None:
            return str(tool[key])
    return "nieznana"  # used by the variant, version not recorded (e.g. Docker of the runner image)


def jobs(tool):
    value = tool.get("job") if tool else None
    return cell(value)


def control_run(m):
    run = m.get("przebieg_kontrolny") or {}
    if not run.get("run_id"):
        return DASH
    return f"[{run['run_id']}]({run['url']}) (`{str(run.get('commit', ''))[:7]}`)"


def runner(m):
    r = m.get("runner") or {}
    seen = (r.get("obserwacja") or {}).get("obraz")
    return f"{r.get('etykieta', DASH)}" + (f" (obserwacja: {seen})" if seen else "")


def render(a, b):
    out = [
        "# Wersje wariantów A i B",
        "",
        (
            "> Plik generowany przez `experiment/scripts/versions_table.py` z "
            "`experiment/versions/variant-a.yaml` i `variant-b.yaml`. Nie edytuj go ręcznie: "
            "zmień manifest i uruchom skrypt ponownie (ADR-0054, P1). `—` oznacza, że wariant "
            "nie używa danej pozycji."
        ),
        "",
        "## Zamrożenie",
        "",
        "| | Wariant A | Wariant B |",
        "|---|---|---|",
        f"| Tag | `{a['tag']}` | `{b['tag']}` |",
        f"| Data zamrożenia | {a['data_zamrozenia']} | {b['data_zamrozenia']} |",
        f"| Przebieg kontrolny | {control_run(a)} | {control_run(b)} |",
        f"| Runner | {runner(a)} | {runner(b)} |",
        (
            f"| Workflow | {cell([w['plik'].rsplit('/', 1)[-1] for w in a['workflow']])} "
            f"| {cell([w['plik'].rsplit('/', 1)[-1] for w in b['workflow']])} |"
        ),
        "",
        "## Akcje GitHub",
        "",
        "Wszystkie akcje są przypięte do pełnego SHA commita.",
        "",
        "| Akcja | A | B | SHA (B) | Joby B |",
        "|---|---|---|---|---|",
    ]
    a_actions = {x["nazwa"]: x for x in a.get("akcje", [])}
    b_actions = {x["nazwa"]: x for x in b.get("akcje", [])}
    for name in sorted(set(a_actions) | set(b_actions)):
        xa, xb = a_actions.get(name), b_actions.get(name)
        sha = (xb or xa)["sha"]
        out.append(
            f"| `{name}` | {version(xa)} | {version(xb)} | `{sha[:12]}…` | {cell((xb or {}).get('joby'))} |"
        )

    out += [
        "",
        "## Narzędzia",
        "",
        "| Narzędzie | A | B | Przypięcie | Job (B) |",
        "|---|---|---|---|---|",
    ]
    a_tools, b_tools = a.get("narzedzia", {}), b.get("narzedzia", {})
    for key in list(a_tools) + [k for k in b_tools if k not in a_tools]:
        ta, tb = a_tools.get(key), b_tools.get(key)
        out.append(
            f"| {key} | {version(ta)} | {version(tb)} | {cell(pinning(tb or ta))} | {jobs(tb)} |"
        )

    out += [
        "",
        "## Obrazy aplikacji",
        "",
        "Należą do aplikacji, którą zamraża tag czystej wersji (P1), a nie tag potoku.",
        "",
        "| Obraz | Plik | A | B |",
        "|---|---|---|---|",
    ]
    a_img = {(x["nazwa"], x["plik"]): x["digest"] for x in a.get("obrazy", [])}
    b_img = {(x["nazwa"], x["plik"]): x["digest"] for x in b.get("obrazy", [])}
    for name, path in sorted(set(a_img) | set(b_img)):
        da, db = a_img.get((name, path)), b_img.get((name, path))
        out.append(
            f"| `{name}` | `{path}` | {f'`{da[:19]}…`' if da else DASH} | {f'`{db[:19]}…`' if db else DASH} |"
        )

    za, zb = a.get("zaleznosci", {}), b.get("zaleznosci", {})
    out += [
        "",
        "## Zależności aplikacji",
        "",
        "| | A | B |",
        "|---|---|---|",
        (
            f"| `{zb.get('lockfile', za.get('lockfile'))}`, SHA-256 | `{str(za.get('sha256'))[:12]}…` "
            f"| `{str(zb.get('sha256'))[:12]}…` |"
        ),
        f"| Liczba pakietów | {za.get('liczba_pakietow', DASH)} | {zb.get('liczba_pakietow', DASH)} |",
        "",
    ]
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check", action="store_true", help="exit 1 if the file is out of date"
    )
    args = parser.parse_args(argv)
    text = render(load(MANIFESTS["A"]), load(MANIFESTS["B"]))
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != text:
            print(
                f"{OUT.relative_to(REPO)} is out of date: run experiment/scripts/versions_table.py"
            )
            return 1
        print(f"{OUT.relative_to(REPO)} is up to date")
        return 0
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
