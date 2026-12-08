# Pilotaż E09-01 (seria `pilot-e09-01`)

Dane pilotażowe ([`../../PROTOCOL.md`](../../PROTOCOL.md), P5). **Nie wchodzą do wyników.** Decyzje autora D1–D9 z 2026-12-08: [`docs/log/2026-12-08.md`](../../../docs/log/2026-12-08.md), sesja 4; gałęzie bazowe: [ADR-0062](../../../docs/adr/0062-galezie-bazowe-wariantow.md).

## Zawartość

| Plik | Zawartość |
| :--- | :--- |
| `trials.jsonl` | rekordy prób z `experiment/seed/apply_seed.py` (7 prób) |
| `runs/<run_id>/` | archiwum przebiegu z `experiment/scripts/archive_run.py` (ADR-0059): `run.json`, `artifacts/*.zip`, `logs.zip`, `archive.json`, `SHA256SUMS` |
| `timing-main-a/`, `timing-main-b/` | przebiegi main z sesji AWS: `manifest.csv` i `series.jsonl` z `experiment/scripts/run_timing_series.py`, `runs.csv`, `jobs.csv`, `steps.csv` i `raw/` z `experiment/scripts/collect_timings.py` |
| `aws/check-host-variant-a.txt` | wynik `infra/terraform/check-host.sh` z CloudShell (instancja wariantu A), wklejony przez autora |
| `aws/cloudtrail-summary.txt` | zdarzenia CloudTrail z sesji: logowanie Owner, CloudShell, SSM, wolumen zdarzeń według tożsamości (bez ID konta) |

Rekordy wdrożeń obu instancji (`deployments.log`, eksport `teardown.ps1`) są w [`../deployments/`](../deployments/).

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

## Sesja AWS (2026-12-08, decyzja D3)

Jedna sesja w `eu-north-1`, warstwa `work/` od `apply` 18:56:46 do `destroy` ok. 19:27 UTC (ok. 30 min). Pojedyncze pomiary, bez powtórzeń.

| Krok | Wynik |
| :--- | :--- |
| `apply` wariantu A (`deploy_branch=exp/variant-a`) | 32 zasoby w 29 s; pierwsze wdrożenie potwierdzone przez `/version` i `/health` 75 s po starcie `apply`, rewizja `dc5ed74`, digest `sha256:a0df6e0d…` (ten sam co w przebiegu kontrolnym 48086293251) |
| idempotencja `user-data.sh` (`check-host.sh`, CloudShell, Owner) | pierwsze uruchomienie 16 zmian (`config-scripts_user` 34,2 s, cloud-init 40,7 s), drugie 0 zmian, poniżej 1 s; port 22 bez nasłuchu |
| `syslog` agenta wdrożenia w grupie `host` | linie `ticketing-deploy` (`deploy: new image`, `deploy: deployed … in 29s`) i strumień `deployments.log` obecne |
| przełączenie na B (`deploy_branch=exp/variant-b`) | wymiana instancji i harmonogramu (2 dodane, 2 usunięte) w 58 s; pierwsze wdrożenie 88 s po starcie `apply`, rewizja `b8f236a`, digest `sha256:944bd872…` (jak w przebiegu kontrolnym 48086295213); w `syslog` linia `verify: provenance … verified` |
| CloudTrail, logowanie Owner (AWS Builder ID) | `ConsoleLogin` (`signin.amazonaws.com`, `us-east-1`, `Success`) jako `AssumedRole` z rolą `AccountFullAccessRole`, `MFAUsed = No`, choć Builder ID ma MFA TOTP (TODO: zweryfikować, czy MFA Builder ID trafia do zdarzeń CloudTrail); `CreateSession` (CloudShell) i `SendCommand` (SSM) z tej samej roli. Wolumen: 346 zdarzeń w 3 h, w tym 191 użytkownika `terraform` (`aws/cloudtrail-summary.txt`) |
| digest po `docker save`/`docker load` (B, przebieg 48140454408) | `build`, `attest` i `/version` instancji: ten sam `sha256:1d46b778…` |
| `teardown.ps1 -AutoApprove` | krok 0: 3 rekordy wdrożeń z każdej instancji do `experiment/data/deployments/`; `destroy` 32 zasobów w 31 s; kontrola OK po 46 s |

### Przebiegi main (`run_timing_series.py`, rozgrzewka i 1 pomiar na wariant)

Puste commity bezpośrednio na gałęziach bazowych przez obejście rulesetu dla admina (PROTOCOL 2.2): `exp/variant-a` ma teraz wierzchołek `6dd2470`, `exp/variant-b` `d351734`, drzewa bez zmian (`dc5ed74`, `b8f236a`). Slot: od wypchnięcia commita do potwierdzenia wdrożenia przez `/version`.

| Przebieg | Wariant | Rola | Wynik | T_czek | T_wyk | Joby | Slot | Koniec przebiegu → `/version` |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| 48136631196 | A | warmup | success | 89 s | 87 s | 3 | 124 s | 32 s |
| 48137070984 | A | measure | success | 90 s | 88 s | 3 | 139 s | 46 s |
| 48139487543 | B | warmup | success | 270 s | 269 s | 13 | 283 s | 9 s |
| 48140454408 | B | measure | success | 250 s | 248 s | 13 | 265 s | 12 s |

Od wypchnięcia do utworzenia pierwszego joba: 3–4 s. W A wdrożenie kończy się 32–46 s po przebiegu (timer agenta co minutę). W B agent czeka na atestację z joba `attest`, więc wdrożenie kończy się 9–12 s po przebiegu.

### Obserwacje z sesji AWS

7. **Skrypt serii czasowej działa na przebiegach main** w obu wariantach: wyszukiwanie po `head_sha`, oczekiwanie na `/version`, `manifest.csv` przyjęty przez `collect_timings.py`.
8. **`archive_run.py` przerwał archiwizację 48139487543 na pobieraniu `logs.zip`** (`http.client.IncompleteRead` po 196 KB, zerwane połączenie). Katalog z `run.json` i artefaktami został bez `archive.json` i `SHA256SUMS`; ponowienie z `--force` przeszło, `--verify` OK dla czterech przebiegów. Skrypt nie łapał tego wyjątku (traceback zamiast komunikatu). Poprawione po sesji: ponawianie przy błędach sieci i zapis archiwum przez katalog tymczasowy (PROTOCOL, sekcja 7, poprawka 13).
9. **Alarm `iam-policy-changes`** przeszedł w ALARM po `apply` (polityki ról), zgodnie z ADR-0058. Alarm `unauthorized-api-calls` został w OK: odmowy agenta (`cloudtrail:LookupEvents`, którego użytkownik `terraform` nie ma, oraz zła ścieżka grupy logów w Git Bash) były poniżej progu 5 w oknie.
