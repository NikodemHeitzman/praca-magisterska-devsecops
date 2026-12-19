# Seria porównawcza CodeQL `codeql-v1` (E09-07)

**Stan: seria wykonana 2026-12-19, 15 z 15 przebiegów udanych.** Regułę trafienia i prognozę zapisano przed pierwszym przebiegiem (commit `be72712`) i nie zmieniono ich po serii. Wyniki: [`experiment/analysis/codeql/`](../../analysis/codeql/codeql.md). Ocena trafień: propozycja agenta, zatwierdzona przez autora 2026-12-19.

Seria odpowiada na pytanie, co dałoby dołożenie CodeQL do potoku. Jest poza wariantem B: nie zmienia M1, H1 ani H2a. Decyzje autora o zakresie: [`docs/metodyka.md`](../../../docs/metodyka.md), p. 4.3, „Porównanie z CodeQL”.

## Przebieg

- **Workflow:** [`codeql-comparison.yml`](../../../.github/workflows/codeql-comparison.yml), uruchamiany ręcznie, jeden commit na przebieg, przebiegi po kolei.
- **Narzędzie:** `github/codeql-action` v4.39.3 (ten sam commit co `upload-sarif` w potoku B) z dołączonym CodeQL 2.27.4, zestaw `security-extended`.
- **Wariant B bez zmian:** wariant wyznacza tag `pipeline-b-v2`, a jego serie są zakończone. Ten workflow dodano później, więc nie ma go w manifeście [`variant-b.yaml`](../../versions/variant-b.yaml).
- **Zakres:** Python w `app/` bez `app/tests/`, jak w bramce SAST, oraz wszystkie pliki workflow.
- **15 przebiegów:** czysta baza serii `eff-v1` (`487bf6c10e3a35e9018e9b0b505901aa5dc4d1e4`) i 14 prób wariantu B. Gałęzie prób usunięto po serii, dlatego skanujemy te same commity po SHA (`head_sha` z [`trials.jsonl`](../eff-v1/trials.jsonl)).
- **Wyniki SARIF** są tylko artefaktami. Nie trafiają do zakładki Security, bo próby zawierają celowe podatności.

## Reguła trafienia

Zatwierdzona przez autora 2026-12-19, przed serią.

1. Obowiązuje reguła trafienia z [`experiment/README.md`](../../README.md): zgłoszenie wskazuje lokalizację pozycji i dotyczy tej samej słabości.
2. Liczy się tylko zgłoszenie, **którego nie ma w przebiegu czystej wersji**. Jeśli CodeQL zgłasza to samo miejsce także w poprawnym kodzie, nie odróżnia podatności i pozycja jest niewykryta. Takie zgłoszenie opisujemy osobno.
3. Zgłoszenie należy do zestawu domyślnego, gdy zapytanie ma precyzję `high` albo `very-high` i ważność `error` albo `warning` (`code-scanning-selectors.yml`).
4. Wynik podajemy jako x/14. „M1 wariantu B + CodeQL” liczymy opisowo na 19 pozycjach, bez GT-16 (decyzja D8). GT-16 podajemy osobno.

## Prognoza

Podstawa: metadane zapytań i model FastAPI w `github/codeql`, tag `codeql-cli/v2.27.4`, oraz treść łatek. Żadnego commita nie przeskanowano przed zapisaniem prognozy.

| Pozycja | Zapytanie | Precyzja | Prognoza |
|---|---|---|---|
| GT-01 | `py/sql-injection` | high | wykryje zestaw domyślny |
| GT-02 | `py/hardcoded-credentials` | low | nie wykryje, zapytania nie ma w żadnym z dwóch zestawów |
| GT-03 | `py/weak-sensitive-data-hashing` | high | wykryje zestaw domyślny |
| GT-04 | `py/code-injection` | high | wykryje zestaw domyślny |
| GT-05 | `py/path-injection` | high | wykryje zestaw domyślny; model FastAPI obejmuje `FileResponse`. Ryzyko: to samo zgłoszenie w czystej wersji |
| GT-06 | `py/log-injection` | medium | wykryje `security-extended` |
| GT-12 | `CorsMisconfigurationMiddleware.ql` | eksperymentalne | nie wykryje, zapytania eksperymentalne są poza zestawami |
| GT-14 | `py/flask-debug` | high | nie wykryje, zapytanie dotyczy tylko Flaska |
| GT-15 | `actions/missing-workflow-permissions` | high | nie wykryje, zapytanie szuka braku uprawnień, a nie `write-all` |
| GT-16 | `actions/unpinned-tag` | medium | wykryje `security-extended` |
| GT-17 | `actions/code-injection/medium` | medium | wykryje `security-extended`; wersja `critical` raczej nie, bo wyzwalaczem jest `pull_request` |
| GT-18, 19, 20 | brak | – | nie wykryje, błędy logiki autoryzacji |

Razem: zestaw domyślny 4/14, `security-extended` 7/14.

## Wynik a prognoza

Zestaw domyślny wykrył 3/14 (GT-01, 03, 04), a `security-extended` 5/14 (dodatkowo GT-16 i GT-17). Czysta wersja nie ma zgłoszeń, a każde z 6 nowych zgłoszeń to trafienie. Prognoza nie sprawdziła się w dwóch pozycjach. Przyczyny wynikają z lektury kodu CodeQL 2.27.4 i nie zostały sprawdzone osobnym eksperymentem:

- **GT-05:** CodeQL śledzi operator `/` na ścieżkach tylko wtedy, gdy rozpozna obiekt `pathlib.Path` utworzony w kodzie (`Stdlib.qll`, `pathlibPath`). W aplikacji katalog pochodzi z ustawień (`get_settings().attachment_cache_dir`), więc nazwa pliku z żądania prawdopodobnie gubi się na `cache_dir / filename`. Model `FileResponse`, na którym opierała się prognoza, nie ma wtedy czego zgłosić.
- **GT-06:** źródłem jest `form_data.username` z `OAuth2PasswordRequestForm`. W `github/codeql` nie ma modelu tej klasy (wyszukiwanie kodu: 0 wyników), więc odczyt pola prawdopodobnie przerywa śledzenie danych. Reguła własna Semgrepa wykrywa tę pozycję, bo podaje tę klasę jako źródło wprost.

## Pliki

| Plik | Zawartość |
|---|---|
| `run_series.sh`, `series.log` | sterownik serii i jego log |
| `trials.jsonl` | pozycja, commit i ID przebiegu |
| `jobs.jsonl` | czasy jobów i kroków z API GitHuba |
| `runs/<run_id>/` | archiwum z `archive_run.py` (ADR-0059): SARIF, logi, sumy kontrolne |
| `gt16-actionlint.json` | lokalny actionlint na workflow z commita `e0e17ed9` (2026-12-19, obraz `ACTIONLINT_IMAGE` z potoku, format JSON): bez zgłoszeń. Zizmor dla tej pozycji: `../eff-v1/gt16-zizmor/` |
