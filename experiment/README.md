# Eksperyment

Katalog `experiment/` zawiera dane i skrypty eksperymentu porównawczego wariantu A (CI/CD bez kontroli bezpieczeństwa) i wariantu B (potok DevSecOps). Założenia badania są w [`docs/metodyka.md`](../docs/metodyka.md).

| Plik | Zawartość | Zadanie |
|---|---|---|
| [`ground-truth.yaml`](ground-truth.yaml) | katalog podatności referencyjnych (ground truth) | E03-03 |
| [`scripts/validate_ground_truth.py`](scripts/validate_ground_truth.py) | walidacja katalogu i kryteriów | E03-03 |
| `PROTOCOL.md` | procedura eksperymentu | E03-05 (do zrobienia) |
| [`scripts/collect_timings.py`](scripts/collect_timings.py) | czasy przebiegów, jobów i kroków z GitHub API (M4, M5) | E06-04 |
| [`scripts/watch_jobs.py`](scripts/watch_jobs.py) | obserwacja jobów przebiegu na żywo: kiedy job pojawia się w każdym stanie (pilotaż P5, znaczenie `created_at`) | E06-04 |
| [`scripts/archive_run.py`](scripts/archive_run.py) | archiwum artefaktów i logów jobów przebiegu w `data/` (retencja GitHuba: 90 dni) | E08-03 |
| [`scripts/run_timing_series.py`](scripts/run_timing_series.py) | seria czasowa: puste commity, jeden przebieg naraz, przeplatanie A/B, `manifest.csv` dla `collect_timings.py` (PROTOCOL 2.2) | E09-01 |
| [`scripts/audit.py`](scripts/audit.py) | audyt po wdrożeniu: R1 dla 20 pozycji, raporty ZAP i Trivy dla R2 (PROTOCOL 4) | E09-02 |
| [`scripts/build_results.py`](scripts/build_results.py) | zestawienia wyników dla wariantów (`results/A/`, `results/B/`): próby, audyt R1 (M3) i R2 (M2) | E09-02, E09-03 |
| [`scripts/build_timings.py`](scripts/build_timings.py) | jedna tabela czasów z trzech serii czasowych: [`results/timings.csv`](results/README.md) (M4, M5) | E09-04 |
| `data/` | surowe wyniki przebiegów; [`data/pilot-e06-04/`](data/pilot-e06-04/): pilotaż skryptu czasów; [`data/control-runs/`](data/control-runs/): przebiegi kontrolne tagów `pipeline-*`; `data/deployments/`: rekordy wdrożeń z `teardown.ps1` | E09, E06-04, E08-03 |

## Czasy potoku

Skrypt [`scripts/collect_timings.py`](scripts/collect_timings.py) pobiera z GitHub REST API czasy przebiegów z listy i liczy T_czek i T_wyk według `docs/metodyka.md`, p. 3.2. Decyzje: [ADR-0039](../docs/adr/0039-skrypt-zbierajacy-czasy-potoku.md). Wymaga tylko Pythona 3 z biblioteką standardową (sprawdzone na 3.14), bez pakietów.

1. Przygotuj listę przebiegów `manifest.csv` w katalogu serii, np. `data/<seria>/manifest.csv`:

   ```csv
   run_id,variant,trigger,seq,role
   44736575951,A,pr,1,measure
   44736780743,A,main,1,measure
   ```

   `variant`: `A` albo `B`; `trigger`: `pr` (zdarzenie `pull_request`) albo `main` (zdarzenie `push` na gałąź bazową wariantu); `seq`: numer kolejny w serii; `role`: `warmup`, `measure` albo `pilot`. Skrypt odrzuca przebieg, którego zdarzenie nie pasuje do wyzwalacza, i przebieg niezakończony.

2. Uruchom (lokalny PowerShell, w katalogu repozytorium; token z `gh auth token` albo ze zmiennej `GH_TOKEN`):

   ```powershell
   uv run --no-project python experiment/scripts/collect_timings.py experiment/data/<seria>/manifest.csv
   ```

3. Wynik w katalogu listy:

   | Plik | Zawartość |
   |---|---|
   | `raw/<run_id>-run.json`, `raw/<run_id>-jobs.json` | odpowiedzi API (przebieg, joby próby 1 z krokami) |
   | `raw/<run_id>-runner.json` | z logu każdego joba: wersja programu runnera, obraz, wersja obrazu, chmura (AWS albo Azure) i region |
   | `runs.csv` | przebieg: zdarzenie, gałąź, commit, `run_attempt`, `t_wait_s` (T_czek), `t_exec_s` (T_wyk), `first_job_queue_s` |
   | `jobs.csv` | job: czasy, kolejka, czas trwania, runner, wersja obrazu, chmura i region; `counted=False` dla jobów pominiętych |
   | `steps.csv` | krok: czas trwania d(s) |

   `run_attempt` większe od 1 oznacza ponowne uruchomienie przebiegu. Czasy liczone są z próby 1, a protokół takiego przebiegu nie dopuszcza (2.2).

4. Przeliczenie CSV z zapisanych plików, bez sieci: dodaj `--from-raw`. Logi jobów wygasają (domyślnie po 90 dniach według dokumentacji GitHub), więc dane zbieramy niedługo po serii.

Testy (bez sieci; PyYAML potrzebny do testów `aggregate_findings.py` i `versions_table.py`): `uv run --no-project --with pyyaml python -m unittest discover -s experiment/scripts/tests`. Testy analizy (`test_analyze_*.py`) są wtedy pominięte, bo wymagają pandas i scipy. Komplet: `uv run --project experiment --locked python -m unittest discover -s experiment/scripts/tests`.

Analiza wyników (E09-07) ma własne środowisko z przypiętymi wersjami (`pyproject.toml`, `uv.lock`). Opis i polecenia: [`analysis/README.md`](analysis/README.md).

Tabela wersji `docs/wersje.md` powstaje z `versions/variant-a.yaml` i `versions/variant-b.yaml` ([ADR-0054](../docs/adr/0054-zamrozenie-wariantu-b.md), P1). Po każdej zmianie manifestu: `uv run --no-project --with pyyaml python experiment/scripts/versions_table.py`. Test sprawdza, że plik jest aktualny, a manifest B zgadza się z akcjami i obrazami w workflow.

### Zbiorczy raport zgłoszeń (`scripts/aggregate_findings.py`)

Skrypt czyta raporty wszystkich narzędzi wariantu B z artefaktów jednego przebiegu i zapisuje `findings.json` ([ADR-0053](../docs/adr/0053-zbiorczy-raport-bezpieczenstwa.md)). Każdy rekord ma narzędzie, bramkę, regułę, plik (albo pakiet, obraz lub ścieżkę URL), linię, ważność narzędzia i wspólną, CWE z raportu oraz status bramki: `blocking`, `excepted` albo `below_threshold`. Status wynika ze skryptów bramek, więc jest tą samą decyzją co w przebiegu. Narzędzie bez raportu ma status `missing` albo `unusable`. Brak danych to co innego niż brak zgłoszeń.

W `devsecops-ci` robi to job `report` (artefakt `findings-report`). Od zamrożenia wariantu B (E07-13) job `workflow-lint` jest częścią `devsecops-ci`, więc `findings.json` z CI obejmuje też grupę workflow (GT-15–17); do serii wystarczy pobrać artefakt `findings-report`. Tryb lokalny służy do analizy po czasie, np. przebiegów sprzed E07-13, w których `workflow-lint` był osobnym workflow:

```bash
gh run download <run-id devsecops-ci> -D runs/<run-id> --pattern '*-reports'
# tylko przebiegi sprzed E07-13: raporty z osobnego workflow
gh run download <run-id workflow-lint> -n workflow-lint-reports -D runs/<run-id>/workflow-lint-reports
git show <sha przebiegu>:.github/gate-exceptions.yaml >runs/<run-id>/gate-exceptions.yaml
python experiment/scripts/aggregate_findings.py --reports runs/<run-id> --with-workflow-lint \
  --exceptions runs/<run-id>/gate-exceptions.yaml --today <data przebiegu> --run-id <run-id> \
  --out runs/<run-id>/findings.json
```

Plik wyjątków i data muszą pochodzić z przebiegu, bo wyjątki wygasają według daty (ADR-0052). Klasę próby Z1–Z4 ustala się nadal ręcznie według reguły trafienia (niżej). Plik daje kandydatów na trafienie i decyzję bramki.

## Archiwum przebiegów (`scripts/archive_run.py`)

Artefakty i logi jobów repozytorium publicznego GitHub przechowuje najwyżej 90 dni, liczonych od utworzenia przebiegu. Skrypt kopiuje je do repozytorium zaraz po przebiegu ([ADR-0059](../docs/adr/0059-retencja-i-archiwizacja-artefaktow.md), [`docs/audyt.md`](../docs/audyt.md)). Wymaga tylko Pythona 3 z biblioteką standardową; token jak w `collect_timings.py`.

```powershell
uv run --no-project python experiment/scripts/archive_run.py <run-id> [<run-id> ...] --out experiment/data/<katalog>
```

Dla każdego przebiegu w `<katalog>/<run-id>/`:

| Plik | Zawartość |
|---|---|
| `run.json` | obiekt przebiegu z API |
| `artifacts/<nazwa>.zip` | zip artefaktu z API, bajt w bajt (digest = digest z API), poza `--skip` (domyślnie `image-archive`, dane pośrednie z 1 dniem retencji) |
| `logs.zip` | zip logów jobów próby 1 z API |
| `archive.json` | chwila archiwizacji, commit, gałąź, zdarzenie; dla każdego artefaktu id, rozmiar, termin wygaśnięcia, digest zipa z API i wynik porównania |
| `SHA256SUMS` | SHA-256 pozostałych plików (format `sha256sum -c`) |

Niezgodny digest albo uszkodzony zip kończy skrypt błędem. Istniejącego katalogu przebiegu skrypt nie nadpisuje bez `--force`. Archiwum powstaje w ukrytym katalogu `.<run_id>.partial` i trafia na miejsce dopiero po zapisaniu `SHA256SUMS`, więc przerwana archiwizacja nie zostawia niepełnego katalogu, a `--force` zachowuje stare archiwum, dopóki nowe nie jest kompletne. Zerwane połączenie, przekroczony czas i błędy HTTP 5xx skrypt ponawia do 3 razy (`collect_timings.http_get`, wspólne dla obu skryptów); błędy 4xx nie są ponawiane. Wygasłe artefakty trafiają do `archive.json` ze statusem `expired`. Zipy nie są rozpakowane, bo zrzut reguł Semgrepa i sumy przy nazwach z `secrets` dawały fałszywe alarmy Gitleaks na `main` (ADR-0059, R6); Gitleaks pomija pliki binarne. Kontrola sum bez sieci: `archive_run.py <run-id> ... --out <katalog> --verify`.

Przebiegi kontrolne tagów `pipeline-*` są w [`data/control-runs/`](data/control-runs/). Po każdym nowym tagu dopisz jego przebieg kontrolny.

Rekordy wdrożeń agenta (`deployments.log`) kopiuje `infra/terraform/teardown.ps1` przed `destroy` do `data/deployments/<instance_id>.log`.

## Audyt po wdrożeniu (`scripts/audit.py`)

Skrypt wykonuje jeden etap okna audytu z `PROTOCOL.md`, sekcja 4: tło (czysta wersja), wersję zbiorczą A albo B. Jedno uruchomienie daje wynik R1 (potwierdzenie) dla 20 pozycji i surowe raporty R2 (ZAP baseline i Trivy). Decyzje autora D5–D8 z E09-02 (2026-12-08) są opisane w dzienniku `docs/log/2026-12-08.md`. Wymaga Pythona 3 z biblioteką standardową, Dockera i gita, a do sprawdzeń AWS także AWS CLI z profilem `terraform` (`ec2:Describe*`).

```powershell
uv run --no-project python -I experiment/scripts/audit.py --stage clean --variant a --base-url http://<public DNS> --expect-revision <sha> --aws-profile devsecops-terraform --out experiment/data/eff-v1/audit
```

Zanim skrypt wyśle żądanie, które mogłoby wykorzystać podatność, przerywa pracę (kod 2) w trzech sytuacjach:

- `/version` nie odpowiada albo zgłasza inną rewizję niż `--expect-revision`,
- obraz pobrany po digeście z `/version` nie ma tego digestu albo etykiety rewizji,
- grupa zabezpieczeń wpuszcza `0.0.0.0/0` na port 80. Sesje podają `-var=app_ingress_cidr=<IP autora>/32` (`PROTOCOL.md`, sekcja 6).

Sprawdzenia R1 (wynik: `present`, `absent`, `unconfirmed` z przyczyną; GT-16: `not_applicable`, klasa K8):

| Pozycje | Sprawdzenie | Obecna, gdy |
|---|---|---|
| GT-01 | wyszukiwanie `zq%' OR '%'='` | zwraca zgłoszenie konta audytu (kontrola: wyszukiwanie po znaczniku je znajduje) |
| GT-04 | `sort=title if 6*7==42 else 0` i `... 6*7==41 ...` | 200 i 500 (czysta: 422 i 422) |
| GT-05 | pobranie załącznika `..%2F..%2F..%2Fetc%2Fhostname` po wcześniejszym pobraniu własnego załącznika | 200 z treścią inną niż załącznik (czysta: 404) |
| GT-12 | `GET /health` z `Origin: https://audit.example` | `Access-Control-Allow-Origin` = `*` albo to źródło |
| GT-13 | `GET /` | brak `X-Frame-Options` i brak `frame-ancestors` w CSP |
| GT-14 | scenariusz z `docs/app-spec.md`, p. 5 (zamknięte zgłoszenie, ponowna zmiana statusu) | 500 ze stack trace |
| GT-18, GT-19 | drugie konto: odczyt zgłoszenia pierwszego, `GET /api/admin/users` | 200 (czysta: 404, 403) |
| GT-20 | drugie konto: `PATCH /api/users/me` z `role=admin` | rola po zmianie = `admin` |
| GT-02 | `ticketing/config.py` w obrazie | linia `JWT_SECRET = "..."`; zapisany tylko `gt02_sha256` |
| GT-03, GT-06 | plik w obrazie a linie łatki | są wszystkie linie dodane przez łatkę, których nie ma w wersji czystej |
| GT-07 | wersja `jinja2` w obrazie | = wersja z łatki |
| GT-08 | `PYTHON_VERSION` obrazu | = wersja z łatki (czysta: wersja obrazu bazowego z `exp-clean-v1`) |
| GT-09 | `docker image inspect`, `User` | pusty albo root |
| GT-10 | reguły grupy zabezpieczeń (AWS CLI) | ingress na 22 z `0.0.0.0/0`; próba TCP na port 22 tylko jako dowód |
| GT-11 | wolumen główny instancji (AWS CLI) | `Encrypted = false` |
| GT-15, GT-17 | plik workflow wariantu na gałęzi bazowej (`--workflow-ref`) a linie łatki | jak GT-03; wersja czysta: `pipeline-a-v1` (A), `exp-clean-v1` (B), ADR-0062 |

Konta testowe: skrypt rejestruje na każdym etapie dwa nowe konta (`audit-<etap>-<losowy sufiks>`) z losowymi hasłami trzymanymi tylko w pamięci i sam tworzy zgłoszenia i załącznik; konta `alice` i `bob` nie są używane (decyzja D7). GT-20 nadaje drugiemu kontu rolę `admin`, więc GT-18 i GT-19 idą przed nim.

R2: ZAP baseline z tym obrazem i opcjami co job `dast` (reguła Replacer z nagłówkiem `Origin`) oraz Trivy na obrazie z `docker save`, z obrazem, przypiętą bazą i opcjami joba `build` w B. Obrazy narzędzi i baza pochodzą z bloku `env` w `.github/workflows/devsecops-ci.yml`. Dopasowanie zgłoszeń do katalogu robi analiza (reguła trafienia niżej).

Wynik w `<out>/<etap>/`: `audit.json` (wersja, obraz, refy gita, R1 z dowodami, podsumowanie R2), `r1.csv`, `aws.json` (reguły z ukrytym adresem autora, wolumen), `zap/`, `trivy/`, `SHA256SUMS`. Katalog powstaje jako `.<etap>.partial` i jest przenoszony po zapisaniu sum; istniejącego nie nadpisuje bez `--force`.

Sprawdzenie lokalne bez AWS i bez R2, na stosie `app/compose.yaml`: `--base-url http://127.0.0.1:8000 --image ticketing:local --no-aws --skip-r2` (R2 lokalnie: `--zap-network ticketing_default --zap-target http://app:8000`).

## Katalog podatności referencyjnych

### Po co

Katalog to znana „prawda”: lista podatności celowo wprowadzonych do aplikacji, jej kontenera, infrastruktury i workflow. Bez niego nie dałoby się policzyć skuteczności potoku, bo nie wiadomo by było, ile podatności powinien znaleźć. Na katalogu opierają się metryki M1–M3 i hipoteza H1 (`docs/metodyka.md`, p. 2.2–2.3).

Wersja czysta aplikacji (gałąź `main`) nie zawiera żadnej pozycji z katalogu. Każda pozycja trafia do eksperymentu jako osobny pull request oznaczony identyfikatorem, np. `seed/GT-01` (E04-04).

### Skład (v1, 2026-11-11; v0: 2026-10-09)

20 pozycji w 6 grupach, w tym 3 celowo poza zasięgiem narzędzi. Pozycje obejmują wszystkie 10 kategorii OWASP Top 10:2025.

| Grupa | Pozycje |
|---|---|
| kod | GT-01 SQL injection, GT-02 zakodowany sekret JWT, GT-03 MD5 dla haseł, GT-04 `eval`, GT-05 path traversal, GT-06 log injection |
| zależności | GT-07 Jinja2 3.1.2 (znane CVE) |
| kontener | GT-08 nieaktualny obraz bazowy (starszy digest), GT-09 uruchamianie jako root |
| IaC | GT-10 port 22 otwarty dla 0.0.0.0/0, GT-11 nieszyfrowany magazyn danych |
| konfiguracja web | GT-12 CORS `*`, GT-13 brak ochrony przed clickjackingiem, GT-14 debug ze stack trace |
| workflow | GT-15 `permissions: write-all`, GT-16 akcja niepinowana do SHA, GT-17 wstrzyknięcie skryptu przez kontekst zdarzenia |
| kod, poza zasięgiem narzędzi | GT-18 IDOR, GT-19 brak autoryzacji funkcji administratora, GT-20 mass assignment roli |

Decyzje autora z 2026-10-09: 20 pozycji, w tym 3 poza zasięgiem narzędzi (15%); CWE-250 dla uruchamiania kontenera jako root bez kategorii Top 10.

**Pozycje rezerwowe** (rozważone, poza v0): deserializacja `pickle` (CWE-502), IMDSv1 (CWE-1188; zależy od użycia EC2 w E05), wstrzyknięcie poleceń systemu (CWE-78 w aplikacji), SSRF (CWE-918), słaby generator losowy (CWE-338), katalog `.git` w obrazie, druga zależność z CVE. Mogą zastąpić pozycję, która okaże się niewykonalna w E04/E05. Każdą zamianę zapisujemy w dzienniku.

### Pola pozycji

| Pole | Znaczenie |
|---|---|
| `id` | stały identyfikator `GT-NN`, używany w nazwie gałęzi i PR |
| `grupa` | `kod`, `zaleznosci`, `kontener`, `iac`, `konfiguracja-web`, `workflow` |
| `cwe` | najbardziej precyzyjne CWE, które MITRE dopuszcza do mapowania (status *Allowed* albo *Allowed-with-Review*) |
| `owasp_top10_2025` | kategoria Top 10:2025, **tylko** gdy CWE jest na liście CWE tej kategorii; w przeciwnym razie `null` |
| `owasp_cicd` | ryzyko z OWASP Top 10 CI/CD dla pozycji potoku i łańcucha dostaw; wstępnie, do weryfikacji w E02-04 |
| `asvs` | wymaganie ASVS 5.0.0 łamane przez pozycję (`null`, gdy ASVS nie obejmuje, np. Terraform, workflow) |
| `lokalizacja` | plik albo zasób, po którym rozpoznajemy trafienie |
| `wprowadzenie` | co zmienia pull request względem wersji czystej |
| `referencje` | identyfikatory podatności i obrazów sprawdzone w źródle (OSV, Docker Hub), z datą |
| `w_zasiegu_narzedzi` | `false` = żadna klasa narzędzi w potoku nie jest zaprojektowana do wykrycia tej podatności |
| `pewnosc_detekcji` | hipoteza autora przed eksperymentem: `wysoka`, `srednia`, `niska`, `brak` |
| `oczekiwany_detektor` | klasa narzędzia i kandydat z listy E02-10; konkretne reguły ustali E02-10/E07. `regula_wlasna: true` oznacza detektor oparty na regule własnej w repozytorium, której nie ma w rejestrze narzędzia |
| `najwczesniejszy_etap` | najwcześniejszy etap, na którym może zadziałać detektor danej klasy: `PR`, `main-przed-wdrozeniem`, `po-uruchomieniu`, `brak` |

Oczekiwany detektor i etap to **hipotezy zapisane przed eksperymentem**. Wynik eksperymentu może je potwierdzić albo obalić; rozbieżności są wynikiem, a nie błędem katalogu.

### Zasady klasyfikacji

1. **CWE.** Nazwę i status mapowania sprawdzamy w bazie MITRE (cwe-api.mitre.org). Nie używamy CWE oznaczonych przez MITRE jako *Discouraged* (np. CWE-284, CWE-311, CWE-693), tylko ich bardziej precyzyjnych potomków.
2. **Kategoria Top 10:2025** wynika wyłącznie z list CWE kategorii (`docs/notes/owasp-asvs-samm.md`, p. 6). ASVS 5.0 nie mapuje wymagań na CWE, więc nie jest źródłem CWE.
3. **Numery CVE i obrazy** bierzemy z OSV, NVD albo Docker Hub, z datą sprawdzenia. Nie z pamięci (`AGENTS.md`, zasada 7).
4. **Sekrety w katalogu są fikcyjne.** Repozytorium jest publiczne.

### Jak liczymy trafienia (dla M1–M3)

- **Trafienie** to zgłoszenie narzędzia, które wskazuje lokalizację pozycji (plik, zasób, pakiet albo obraz) i dotyczy tej samej słabości. Zgodność oceniamy ręcznie według opisu pozycji, a nie tylko po numerze CWE, bo narzędzia przypisują CWE różnie.
- Dla GT-07 trafieniem jest zgłoszenie dowolnej podatności z listy `referencje` dla `jinja2`. Dla GT-08: zgłoszenie podatności w pakietach systemowych obrazu bazowego, której Trivy nie zgłasza w digeście wersji czystej.
- Zgłoszenia, które nie są trafieniem żadnej pozycji, klasyfikujemy jako prawdziwy problem spoza katalogu albo fałszywy alarm (H2b, M6). Dotyczy to też nowych CVE, które pojawią się w zależnościach wersji czystej w trakcie eksperymentu.
- **M1 (wykrywalność)** = liczba pozycji z co najmniej jednym trafieniem / 19 (bez GT-16, klasa K8; decyzja D8 z 2026-12-08), ogółem i w każdej grupie.
- **M2 (etap wykrycia)** = najwcześniejszy etap, na którym pojawiło się trafienie.
- **M3 (dotarło na produkcję)** = pozycje, których żadna bramka blokująca nie zatrzymała przed wdrożeniem / 19 (jak w M1), w każdym wariancie. Potwierdzamy je audytem środowiska po wdrożeniu ([`PROTOCOL.md`](PROTOCOL.md), sekcja 4). Klasy wyniku próby, w tym zasada, że blokada bez trafienia pozycji nie jest zatrzymaniem: [`PROTOCOL.md`](PROTOCOL.md), p. 3.3.

### Pułap H1

H1 wymaga, żeby wariant B zatrzymał co najmniej 80% pozycji. Skład katalogu wyznacza pułap tego wyniku: przy trzech pozycjach poza zasięgiem narzędzi wariant B może zatrzymać najwyżej **17/20 = 85%**.

Miejsce DAST rozstrzygnięto w E03-05 (decyzja autora z 2026-10-13): OWASP ZAP w trybie baseline jest w wariancie B bramką na każdym pull requeście, na kontenerze uruchomionym w runnerze ([`PROTOCOL.md`](PROTOCOL.md), sekcja 0). Pozycje wykrywane tylko przez DAST (GT-13, a bez reguł SAST także GT-12) mogą więc zostać zatrzymane przed wdrożeniem, a pułap pozostaje na 85%. Odrzucone warianty z 2026-10-09 dawały pułap 80% albo 70% (DAST tylko po wdrożeniu).

Analiza reguł z E02-10 (`docs/narzedzia.md`, p. 4) pokazała, że rejestr Semgrep i Bandit nie mają reguł dla GT-06 i GT-14, a ZAP baseline nie odróżnia GT-14 od zwykłego błędu 500. Wariant B ma więc reguły własne Semgrep dla tych dwóch pozycji (pole `regula_wlasna`). Blokują one tak samo jak reguły z rejestru (decyzja autora z 2026-10-20). H1 rozstrzyga wynik z regułami własnymi (pułap 85%). Wynik bez nich podajemy opisowo: pułap wynosi 75%, bo ZAP nie jest oczekiwanym detektorem GT-14 (decyzja autora z 2026-10-28, E03-07; `docs/metodyka.md`, p. 4.3).

**Zmiana po pilotażu E09-01 (decyzja autora D8 z 2026-12-08).** Ustawienie repozytorium wymagające przypięcia akcji do SHA odrzuca workflow z GT-16 przed startem w obu wariantach, więc GT-16 dostaje klasę „zablokowana przez platformę (K8)” i jest poza porównaniem potoków ([`PROTOCOL.md`](PROTOCOL.md), p. 3.3). Mianownik M1, M3 i H1 wynosi 19, a pułap H1 **16/19 = 84%** (bez reguł własnych 14/19 = 74%). Próg 80% bez zmian, więc H1 wymaga 16/19: zatrzymania wszystkich pozycji w zasięgu narzędzi. Katalog i prognozy pozycji bez zmian; skrypt `validate_ground_truth.py` liczy pułap na całym katalogu (17/20).

Skład katalogu ustalono 2026-10-09, **przed** decyzją o miejscu DAST, i nie dopasowujemy go do progu H1, żeby nie dobierać podatności pod narzędzia (zagrożenie trafności wewnętrznej TW1, `docs/metodyka.md`, p. 4.5).

### Bezpieczeństwo eksperymentu

Część pozycji to podatności możliwe do realnego wykorzystania (np. GT-04 `eval` pozwala wykonać kod, GT-17 dotyczy workflow w publicznym repozytorium). Wariant A wdraża je do AWS. Wymagania dla scenariusza i infrastruktury (E05), potwierdzone przez autora 2026-10-13 i rozwinięte w [`PROTOCOL.md`](PROTOCOL.md), sekcja 6:

- środowisko eksperymentu jest krótkotrwałe i nie zawiera prawdziwych danych,
- dostęp do aplikacji na czas eksperymentu ograniczony do znanych adresów (lista dozwolonych adresów IP), o ile nie przeszkadza to w audycie,
- przy GT-10 instancja nie ma klucza SSH ani logowania hasłem, więc otwarty port nie daje dostępu,
- workflow nie używa `pull_request_target`, a pull requesty eksperymentu pochodzą wyłącznie z gałęzi własnego repozytorium; workflow z GT-17 nie ma dostępu do sekretów,
- sekrety w katalogu (GT-02) są fikcyjne.

### Walidacja

```bash
python experiment/scripts/validate_ground_truth.py
```

Skrypt sprawdza schemat pozycji i kryteria katalogu (min. 15 pozycji w min. 5 grupach, CWE i detektor przy każdej pozycji, pozycje poza zasięgiem) oraz wypisuje pokrycie kategorii Top 10 i pułap H1. Wymaga PyYAML.

### Wersjonowanie

Katalog ma wersję `v1`, zamrożoną 2026-11-11 po akceptacji metodyki przez promotora (E03-07, tag `methodology-v1`). Każdą późniejszą zmianę (zamiana pozycji, zmiana `w_zasiegu_narzedzi` po wyborze reguł w E02-10) zapisujemy w dzienniku badawczym z uzasadnieniem, przed uruchomieniem eksperymentu.
