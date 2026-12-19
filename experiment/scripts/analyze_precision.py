"""Precision of the blocking gates: metric M6 and the rule of H2b (E09-07; docs/metodyka.md, 3.2, 3.3, 4.3).

Usage (repository root):
    uv run --project experiment --locked python experiment/scripts/analyze_precision.py [OUTPUT_DIR]

Reads the labels in experiment/results/triage.csv, after checking that they cover the raw data exactly, and
writes to OUTPUT_DIR (default: experiment/analysis/precision):
    sets.csv        M6 and its pessimistic variant for the blocking findings (H2b) and for wider sets
    tools.csv       tool x class, separately for blocking and excepted findings
    precision.md    the results as tables for the thesis (Polish)

The result is provisional until the blind second classification (docs/metodyka.md, 4.5, TN4).
"""

import sys
from pathlib import Path

import pandas as pd
import triage
from analyze_effectiveness import CONTROL_B, SERIES, TOOLS
from analyze_timings import EXPERIMENT, DataError, num, table

H2B_MIN = 0.5
CLASSES = ("Z_kat", "Z_poza", "Z_FP")
SETS = {"blocking": "**Blokujące, zbiór Z (H2b)**", "blocking_no_gt08": "Blokujące bez GT-08",
        "blocking_gate_key": "Blokujące po kluczu bramki", "excepted_clean": "Wyjątki czystej wersji",
        "excepted": "Wszystkie wyjątki", "all": "Blokujące i wszystkie wyjątki"}


def h2b(base, pessimistic):
    if base < H2B_MIN:
        return "odrzucona"
    return "potwierdzona" if pessimistic >= H2B_MIN else "nierozstrzygnięta"


def flips_needed(total, false_alarms):
    """How many more findings would have to become false alarms to bring M6 below the threshold."""
    return next(k for k in range(total + 1) if (total - false_alarms - k) / total < H2B_MIN)


def count(rows):
    base, pessimistic = triage.precision(rows)
    return {"findings": len(rows), **{c: sum(r["class"] == c for r in rows) for c in CLASSES},
            "doubtful": sum(bool(r["doubtful"]) for r in rows), "m6": base, "m6_pessimistic": pessimistic}


def load(experiment=EXPERIMENT):
    sheet = triage.read_sheet(experiment / "results" / "triage.csv")
    try:
        triage.check(sheet, SERIES, CONTROL_B)
    except triage.DataError as e:
        raise DataError(e) from e
    return sheet


def analyze(sheet):
    blocking = [r for r in sheet if r["status"] == "blocking"]
    excepted = [r for r in sheet if r["status"] == "excepted"]
    by_key = {}
    for r in blocking:
        if by_key.setdefault(r["gate_key"], r)["class"] != r["class"]:
            raise DataError(f"gate key {r['gate_key']} holds findings of two classes")
    rows = {"blocking": blocking, "blocking_no_gt08": [r for r in blocking if r["item"] != "GT-08"],
            "blocking_gate_key": list(by_key.values()),
            "excepted_clean": [r for r in excepted if "control" in r["trials"].split()],
            "excepted": excepted, "all": blocking + excepted}
    sets = pd.DataFrame([{"set": name, **count(rows[name])} for name in SETS])
    tools = pd.DataFrame([{"status": status, "tool": t, **count(found)}
                          for status, part in (("blocking", blocking), ("excepted", excepted))
                          for t in TOOLS for found in [[r for r in part if r["tool"] == t]] if found])
    main = sets.iloc[0]
    return {"sets": sets, "tools": tools, "h2b": h2b(main.m6, main.m6_pessimistic),
            "flips": flips_needed(main.findings, main.Z_FP)}


def share(value):
    return f"{num(100 * value)}%"


def report(r):
    sets = r["sets"].set_index("set").astype(object)  # keeps the counts as integers in a row
    main, clean = sets.loc["blocking"], sets.loc["excepted_clean"]
    set_table = table(
        ["Zbiór", "Zgłoszenia", "Z_kat", "Z_poza", "Z_FP", "Wątpliwe", "M6", "Pesymistycznie"],
        [[SETS[s.set], s.findings, s.Z_kat, s.Z_poza, s.Z_FP, s.doubtful, share(s.m6), share(s.m6_pessimistic)]
         for s in r["sets"].itertuples()], "lrrrrrrr")
    names = {"blocking": "blokujące", "excepted": "wyjątki"}
    tool_table = table(
        ["Zgłoszenia", "Narzędzie", "Z_kat", "Z_poza", "Z_FP", "Precyzja"],
        [[names[t.status], TOOLS[t.tool], t.Z_kat, t.Z_poza, t.Z_FP,
          f"{t.findings - t.Z_FP}/{t.findings} ({share(t.m6)})"] for t in r["tools"].itertuples()], "llrrrr")
    silent = [name for t, name in TOOLS.items() if t not in set(r["tools"].tool)]
    return f"""<!-- Plik generowany przez experiment/scripts/analyze_precision.py. Nie edytuj ręcznie. -->
# Precyzja bramek: M6 i H2b

**Wynik roboczy.** Do wyników końcowych wchodzi klasyfikacja po ponownej, ślepej ocenie autora (TN4), najwcześniej 2027-01-02. Zgłoszenia i klasy: `experiment/results/triage.csv`. Definicje: `docs/metodyka.md`, p. 3.2 i 3.3. Reguła: p. 4.3.

**H2b: {r["h2b"]} (roboczo).** M6 = {main.findings - main.Z_FP}/{main.findings} ({share(main.m6)}), a w wariancie pesymistycznym {share(main.m6_pessimistic)}. Reguła wymaga co najmniej 50% w obu. Ponowna klasyfikacja zmieniłaby wynik dopiero wtedy, gdyby co najmniej {r["flips"]} z {main.findings} zgłoszeń okazało się fałszywymi alarmami.

{set_table}

Z_kat: trafienie z katalogu, Z_poza: prawdziwy problem spoza katalogu, Z_FP: fałszywy alarm. Kolumna „Pesymistycznie” liczy wszystkie wątpliwe jako fałszywe alarmy.

![Klasy zgłoszeń](fig-precision.svg)

## Jak czytać ten wynik

- **M6 opisuje potok po dostrojeniu.** Czysta wersja przed serią nie miała blokad, a każda próba dodawała jedną podatność. Fałszywy alarm mógł więc powstać tylko w miejscu zmienionym przez łatkę.
- **Koszt fałszywych alarmów widać w wyjątkach.** W czystej wersji trzeba było przejrzeć {clean.findings} zgłoszeń ponad progiem, z czego {clean.Z_FP} to fałszywe alarmy (precyzja {share(clean.m6)}, pesymistycznie {share(clean.m6_pessimistic)}).
- **Jedna pozycja dominuje w zbiorze Z.** GT-08 daje {main.findings - sets.loc["blocking_no_gt08"].findings} z {main.findings} zgłoszeń, dlatego obok jest wynik bez niej.

## Narzędzia

{tool_table}

Bez zgłoszeń ponad progiem: {", ".join(silent) or "brak"}.
"""


def main(argv):
    out = Path(argv[0]) if argv else EXPERIMENT / "analysis" / "precision"
    try:
        results = analyze(load())
    except DataError as e:
        sys.exit(f"error: {e}")
    out.mkdir(parents=True, exist_ok=True)
    for name in ("sets", "tools"):
        results[name].to_csv(out / f"{name}.csv", index=False, lineterminator="\n", float_format="%.10g")
    (out / "precision.md").write_text(report(results), encoding="utf-8", newline="\n")
    print(report(results))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
