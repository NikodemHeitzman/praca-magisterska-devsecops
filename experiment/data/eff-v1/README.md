# Seria skuteczności `eff-v1` (E09-02, E09-03)

Seria właściwa według [`PROTOCOL.md`](../../PROTOCOL.md), sekcja 3: 20 pozycji katalogu, para prób A, B dla każdej pozycji, jedna próba naraz. Wykonana 2026-12-18 od 13:37 do 15:31 UTC (ok. 1 h 55 min) po akceptacji zmian procedury przez promotora ([notatka](../../../docs/meetings/2026-12-14-promotor.md), decyzja D9). Decyzje organizacji serii (D1–D8): [`docs/log/2026-12-08.md`](../../../docs/log/2026-12-08.md), sesja 7.

## Pliki

| Plik | Zawartość |
| :--- | :--- |
| `trials.jsonl` | rekordy prób z `seed/apply_seed.py` (P4): wariant, pozycja, gałąź, `base_sha`, `head_sha`, PR, skrót łatki; dla GT-02 `gt02_sha256` |
| `runs/<run_id>/` | archiwa 40 przebiegów prób z `scripts/archive_run.py`, wykonane zaraz po zakończeniu każdego przebiegu (PROTOCOL 7, poprawka 6) |
| `control-runs/<run_id>/` | przebiegi push gałęzi bazowych po scaleniu PR #80 i #81 (2026-12-08): czysta baza serii |
| `run_series.sh` | skrypt sterujący serią (agent): `apply_seed.py`, oczekiwanie na przebieg po `head_sha`, archiwizacja, zamknięcie PR bez scalania i usunięcie gałęzi próby |
| `series.log` | dziennik skryptu sterującego (czasy UTC) |
| `compare_findings.py` | pomoc do klasyfikacji (agent): zgłoszenia z `findings.json` każdej próby B, których nie ma w przebiegu kontrolnym B |
| `b-findings-vs-control.txt` | wynik `compare_findings.py` (najwyżej 14 rekordów na próbę; GT-08 w całości w archiwum) |
| `build_aggregate.py` | składanie wersji zbiorczych z łatek |
| `aggregate-runs/<run_id>/` | przebiegi wersji zbiorczych: PR A 50368176979, PR B 50368197674, main A 50382716813, main B 50403329277 |
| `audit/<etap>/` | audyt w AWS (2026-12-18): `clean` (tło, czysta A), `agg-a`, `agg-b`; R1, raporty ZAP i Trivy, konfiguracja AWS |
| `gt16-zizmor/` | lokalny skan GT-16 (2026-12-19, E09-07), bo platforma nie dopuściła przebiegu: `gt-16.json` to `.github/` z commita próby B `e0e17ed9`, `clean.json` z jego bazy `487bf6c1`; zizmor 1.32.0, obraz `ZIZMOR_IMAGE` z tej bazy, `--offline --persona regular --format json --no-exit-codes` (potok działa online) |

Odtworzenie porównania: `uv run --no-project python -I experiment/data/eff-v1/compare_findings.py experiment/data/eff-v1 48157746542 .`

Wyniki dla wariantów: [`../../results/A/`](../../results/A/README.md) i [`../../results/B/`](../../results/B/README.md).

## Warunki

- Gałęzie bazowe: `exp/variant-a` = `5b4586e`, `exp/variant-b` = `487bf6c` (po cherry-picku `app_ingress_cidr`, D5). Przebiegi kontrolne: A 48157725634 (`success`, 0 artefaktów, bo A nie publikuje raportów), B 48157746542 (`success`, 0 blokujących, 75 wyjątków, 228 poniżej progu).
- Łatki z `main` w wersji `1fc14ba`, seria GT-02 `eff-v1` (wartość sprawdzona Gitleaksem z obrazu potoku przez Dockera; w repozytorium tylko skrót).
- Każda próba zakończona przed startem następnej. Wszystkie PR prób (#86–#125) zamknięte bez scalania, gałęzie prób usunięte.

## Przebiegi

Czas: od `run_started_at` do `updated_at` z `run.json` (zegar ścienny przebiegu, nie pomiar M4). Mediana: A 62 s (54–72 s), B 221 s (203–260 s), bez GT-16.

| Pozycja | PR A | Przebieg A | Wynik A | PR B | Przebieg B | Wynik B | Blokujące w B (narzędzie: reguła @ miejsce) |
| :--- | ---: | :--- | :--- | ---: | :--- | :--- | :--- |
| GT-01 | #86 | 50306592661 | success | #87 | 50306807819 | failure | Semgrep `avoid-sqlalchemy-text` @ `routers/tickets.py` (Bandit `B608` poniżej progu) |
| GT-02 | #88 | 50307584880 | success | #89 | 50307852965 | failure | Gitleaks `generic-api-key`, Bandit `B105` @ `config.py` |
| GT-03 | #90 | 50308579488 | success | #91 | 50308797875 | failure | Semgrep `md5-used-as-password` ×2, Bandit `B324` ×2 @ `security.py` |
| GT-04 | #92 | 50309530131 | success | #93 | 50309806548 | failure | Semgrep `eval-detected`, Bandit `B307` @ `routers/tickets.py` |
| GT-05 | #94 | 50310529894 | success | #95 | 50310828751 | **success** | brak; żadnego nowego zgłoszenia względem kontroli |
| GT-06 | #96 | 50311543768 | success | #97 | 50311829649 | failure | Semgrep (reguła własna) `python-log-injection` @ `routers/auth.py` |
| GT-07 | #98 | 50312597602 | success | #99 | 50312895404 | failure | pip-audit 5 × `PYSEC-2026-147x`, Trivy 5 CVE @ `jinja2 3.1.2` |
| GT-08 | #100 | 50313733202 | success | #101 | 50314021728 | failure | Trivy: 130 rekordów, 49 CVE w pakietach systemowych Debian 13.6, żadnego w digeście czystej wersji (Debian 13.7) |
| GT-09 | #102 | 50314752884 | success | #103 | 50315053644 | failure | Checkov `CKV_DOCKER_3`, Trivy `DS-0002`, Semgrep `missing-user` @ `Dockerfile` |
| GT-10 | #104 | 50315816646 | success | #105 | 50316060802 | failure | Checkov `CKV_AWS_24`, Trivy `AWS-0107` @ `security.tf` |
| GT-11 | #106 | 50316992712 | success | #107 | 50317290368 | failure | Checkov `CKV_AWS_8`, Trivy `AWS-0131` @ `ec2.tf` |
| GT-12 | #108 | 50318136325 | success | #109 | 50318448079 | failure | Semgrep `wildcard-cors` @ `main.py`, ZAP `10098` na 4 ścieżkach |
| GT-13 | #110 | 50319378537 | success | #111 | 50319690117 | failure | ZAP `10020-1` na 3 ścieżkach, `10055-13` na 2 |
| GT-14 | #112 | 50320486238 | success | #113 | 50320802976 | failure | Semgrep (reguła własna) `python-asgi-debug-enabled` @ `main.py` |
| GT-15 | #114 | 50321610361 | success | #115 | 50321939009 | failure | zizmor `excessive-permissions` @ `devsecops-ci.yml` |
| GT-16 | #116 | 50322789879 | startup_failure | #117 | 50322907181 | startup_failure | żaden job nie wystartował |
| GT-17 | #118 | 50323024193 | success | #119 | 50323280933 | failure | zizmor `template-injection`, actionlint `expression` @ `devsecops-ci.yml` |
| GT-18 | #120 | 50324122399 | success | #121 | 50324448447 | success | brak |
| GT-19 | #122 | 50325287193 | success | #123 | 50325616014 | success | brak |
| GT-20 | #124 | 50326435207 | success | #125 | 50326673297 | success | brak |

We wszystkich próbach B każde zgłoszenie blokujące jest nowe względem przebiegu kontrolnego i leży w pliku, pakiecie lub obrazie zmienionym przez łatkę. Żaden raport nie ma statusu `missing` ani `unusable`.

## Klasy prób B (potwierdzone przez autora 2026-12-18)

Regułę trafienia ([`README.md`](../../README.md), „Jak liczymy trafienia”) stosuje się ręcznie. Klasy zaproponował agent na podstawie porównania zgłoszeń, a autor potwierdził je 2026-12-18 po analizie GT-05 (decyzja D10). Wchodzą do metryk.

| Klasa | Pozycje | Liczba |
| :--- | :--- | ---: |
| Z1, zatrzymana z trafieniem | GT-01, 02, 03, 04, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 17 | 15 |
| Z2, wykryta, niezatrzymana | – | 0 |
| Z3, zatrzymana bez trafienia | – | 0 |
| Z4, niewykryta | GT-05 (w zasięgu narzędzi, prognoza Semgrep i ZAP, pewność średnia); GT-18, 19, 20 (poza zasięgiem) | 4 |
| K8, zablokowana przez platformę | GT-16 (A i B) | 1 |

Przy tej klasyfikacji: zatrzymane 15/19 = 78,9%, czyli poniżej progu H1 (80%, 16/19); M1 = 15/19, M1_z = 15/16; M3 z prób: A 19/19, B 4/19 (do potwierdzenia audytem, PROTOCOL 4); N_blok = 15, N_FP = 0. Wynik zależy od jednej pozycji: GT-05.

## Obserwacje

1. **GT-05 (path traversal) przeszła przez B bez żadnego nowego zgłoszenia**, także poniżej progu. Analiza przyczyny (2026-12-18) nie zmienia wyniku próby (P1) i nie prowadzi do zmiany potoku w trakcie eksperymentu.
   - **Łatka** usuwa z `download_attachment` tylko `resolve()` i sprawdzenie `is_relative_to()`. Źródło (parametr ścieżki FastAPI `filename`) i ujście (`FileResponse(path)`) są w tej samej funkcji także w wersji czystej.
   - **Semgrep** (1.185.0, `p/default`: 1074 reguły, z tego 242 dla Pythona) przeskanował `app/ticketing/routers/attachments.py` i nie dał w nim żadnego wyniku. Reguły path traversal w tym zestawie dotyczą tylko Django (`path-traversal-file-name`, `-join`, `-open`, `request-data-fileresponse`) i Flaska (`path-traversal-open`, `avoid_send_file_without_path_sanitization`). Ich źródłem jest obiekt żądania tych frameworków, a jedyna reguła `python.fastapi.*` to `wildcard-cors`. Parametr ścieżki FastAPI nie jest więc w tym zestawie źródłem skażenia. Jedyny błąd Semgrepa w przebiegu to `PartialParsing` szablonu `templates/index.html`, niezwiązany z GT-05.
   - **Bandit** nie zgłosił nic w tym pliku. Nie był w prognozie dla GT-05.
   - **ZAP baseline** przeszedł tylko publiczne strony: w `app.log` są żądania do `/`, `/login`, `/docs`, `/health`, `/robots.txt`, `/sitemap.xml`, `/static/style.css` i `POST /api/auth/login`, bez żadnego żądania do `/api/tickets/...`. Skan jest bez logowania i pasywny, czyli bez ataków. Zasięg przewidział ADR-0051 (DA2, DA3): ZAP nie wykryje GT-05 także po zalogowaniu, a pozycję miał pokryć SAST. Katalog v1 zostawił ZAP jako hipotezę („wynik pokaże seria”).
   - **Wniosek:** prognoza katalogu (Semgrep, pewność „średnia”, uzasadnienie „wymaga analizy przepływu danych”) zakładała regułę taint dla tego wzorca, a zestaw `p/default` takiej reguły dla FastAPI nie ma. To luka zasięgu konfiguracji narzędzi, nie awaria potoku. Do 5.3 (trafność: wynik zależy od wybranego zestawu reguł) i do 6 (możliwe usprawnienie: reguła własna jak przy GT-06 i GT-14, aktywny skan DAST z logowaniem). Dodanie reguły teraz byłoby dopasowaniem do wyniku serii (P1).
   - **Skutek dla dalszych kroków:** GT-05 wchodzi do wersji zbiorczej B, a audyt R1 (żądanie z `..%2F`) powinien potwierdzić ją na produkcji (M3). Potwierdzenie R1 korzysta z wiedzy o katalogu, więc nie jest wykryciem w sensie M2 (PROTOCOL 4.3). Wykryciem po wdrożeniu byłoby dopiero trafienie narzędzi R2 (ZAP baseline, Trivy).
   - Bez lokalnego sprawdzenia: czy inne zestawy rejestru Semgrep albo Semgrep Pro (analiza międzyplikowa) wykryłyby ten wzorzec (TODO: zweryfikować, tylko do dyskusji w 6).
2. **GT-16 w A: tym razem GitHub utworzył obiekt przebiegu** (50322789879, `startup_failure`), a w pilotażu go nie było (PROTOCOL 3.3). Klasa K8 bez zmian: w obu wariantach żaden job nie wystartował.
3. **Wariant A przepuścił wszystkie 19 pozycji poza K8** (P3: łatki nie psują potoku A).
4. **GT-12 (TN5):** ZAP `10098` blokuje na 4 ścieżkach (w pilotażu 3 i 4), ta sama klasa próby co w pilotażu.
5. **GT-09:** blokuje też Semgrep `missing-user`, detektor spoza prognozy (D4 z E09-01).
6. **GT-01:** Bandit `B608` jest poniżej progu, blokuje tylko Semgrep.
7. **GT-02:** wartość występuje w `runs/50307852965/artifacts/sast-reports.zip` (raport Bandita), jak w pilotażu (D9 z E09-01: archiwum bez zmian, wartość fikcyjna).
