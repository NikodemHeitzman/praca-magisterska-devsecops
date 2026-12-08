# Pilotaż E09-01 (seria `pilot-e09-01`)

Dane pilotażowe ([`../../PROTOCOL.md`](../../PROTOCOL.md), P5). **Nie wchodzą do wyników.** Decyzje autora D1–D9 z 2026-12-08: [`docs/log/2026-12-08.md`](../../../docs/log/2026-12-08.md), sesja 4; gałęzie bazowe: [ADR-0062](../../../docs/adr/0062-galezie-bazowe-wariantow.md).

## Zawartość

| Plik | Zawartość |
| :--- | :--- |
| `trials.jsonl` | rekordy prób z `experiment/seed/apply_seed.py` (7 prób) |
| `runs/<run_id>/` | archiwum przebiegu z `experiment/scripts/archive_run.py` (ADR-0059): `run.json`, `artifacts/*.zip`, `logs.zip`, `archive.json`, `SHA256SUMS` |

Przebieg `48090817432` (błąd startu, `startup_failure`) nie ma `logs.zip` ani artefaktów: API nie ma logów (HTTP 404). Pierwsza archiwizacja zapisała tylko `run.json`, bo `archive_run.py` kończył się wtedy błędem. Po poprawce skryptu (PROTOCOL, sekcja 7, poprawka 4) dopisano `archive.json` (`"logs": {"status": "unavailable"}`) i `SHA256SUMS`; `run.json` z pierwszej archiwizacji zostaje, bo ponowne pobranie nie ma już pola `pull_requests` (PR zamknięty, gałąź próby usunięta).

## Przebiegi

Gałęzie bazowe: `exp/variant-a` = `dc5ed74`, `exp/variant-b` = `b8f236a`. Próby szły pojedynczo, w parach A, B dla każdej pozycji. Czas: od `run_started_at` do `updated_at` z `run.json` (zegar ścienny przebiegu, nie pomiar M4).

| Przebieg | Rodzaj | Wariant | Pozycja | PR | Wynik | Czas | Blokujące (`findings.json`) |
| :--- | :--- | :--- | :--- | :--- | :--- | ---: | :--- |
| 48086293251 | push gałęzi bazowej | A | – | – | success | 92 s | – (A bez bramek) |
| 48086295213 | push gałęzi bazowej | B | – | – | success | 254 s | 0 |
| 48087674490 | próba | A | GT-02 | #66 | success | 73 s | – |
| 48087993578 | próba | B | GT-02 | #67 | failure | 255 s | `secrets` (Gitleaks `generic-api-key`), `sast` (Bandit `B105`), oba w `app/ticketing/config.py` |
| 48089007045 | próba | A | GT-12 | #68 | success | 73 s | – |
| 48089317993 | próba | B | GT-12 | #69 | failure | 263 s | `sast` (Semgrep `wildcard-cors`), `dast` (ZAP `10098` na 3 ścieżkach) |
| (brak obiektu przebiegu) | próba | A | GT-16 | #70 | startup_failure | – | – |
| 48090817432 | próba | B | GT-16 | #71 | startup_failure | – | żaden job nie wystartował |
| 48091424296 | próba, powtórzenie (TN5) | B | GT-12 | #72 | failure | 234 s | `sast` (Semgrep `wildcard-cors`), `dast` (ZAP `10098` na 4 ścieżkach) |

Wszystkie PR prób zamknięte bez scalania, gałęzie prób usunięte (PROTOCOL 3.1).

## Obserwacje

1. **Skrypt prób działa end-to-end** (gałąź, łatka, push, PR, rekord). GT-02: wartość sprawdzona Gitleaksem z Dockerem, ten sam `gt02_sha256` w A i B. Push protection nie zatrzymała pushu GT-02 (zgodnie z E07-03).
2. **Łatki przechodzą potok A** (P3): GT-02 i GT-12 kończą się `success` (`lint`, `test`, `build`).
3. **GT-16: platforma zatrzymuje workflow w obu wariantach przed startem.** Adnotacja przebiegu B: akcja `astral-sh/setup-uv@v10.3.3` nie jest dozwolona, bo wszystkie akcje muszą być przypięte do pełnego SHA. W A GitHub nie utworzył nawet obiektu przebiegu (w API 0 przebiegów dla commita, zestaw kontroli `github-actions` ze stanem `startup_failure`), a PR #70 jest zablokowany przez brak wymaganych checków. W B nie wystartował żaden job, więc bramka `workflow-lint` nie mogła zadziałać. Reguła liczenia: decyzja D8.
4. **Powtarzalność ZAP (TN5) dla GT-12:** oba przebiegi B blokują przez `sast` i `dast` z tą samą regułą ZAP `10098`. Zbiór alertów ZAP (identyfikatory reguł i ryzyko) jest taki sam, różni się zbiór ścieżek z `10098`: 4 w pierwszym (w tym `/docs`), 5 w drugim (w tym `/sitemap.xml`, `/static/style.css`); blokujących rekordów 3 i 4. Klasa wyniku próby ta sama. Zgodne z obserwacją z E07-10.
5. **Wartość GT-02 w archiwum:** występuje w `48087993578/artifacts/sast-reports.zip` (`bandit.json`, `bandit.sarif`: fragment kodu w raporcie), nigdzie więcej (raporty Gitleaks z `--redact`, A bez raportów, logi bez wartości). Wartość jest fikcyjna; archiwum bez zmian (decyzja D9).
6. **Czysta wersja przechodzi B bez blokad** (przebieg push 48086295213: 0 blokujących, 74 wyjątki, 228 poniżej progu).
