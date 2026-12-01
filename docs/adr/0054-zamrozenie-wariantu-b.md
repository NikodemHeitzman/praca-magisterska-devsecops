# 0054. Zamrożenie wariantu B: tag z adnotacją `pipeline-b-v1`, zakres obejmujący wszystko, co czyta potok, tabela wersji generowana z YAML

- **Status:** proponowany
- **Data:** 2026-12-01
- **Decydujący:** autor pracy, po rekomendacji agenta
- **Powiązane:** [0041](0041-zamrozenie-wariantu-a.md) (zamrożenie A), [0042](0042-projekt-potoku-wariantu-b.md) (D3, D6; lista „TODO: zweryfikować przed zamrożeniem”), [0043](0043-utwardzenie-workflowow.md) (H8), [0046](0046-sca-pip-audit-i-dependabot.md) (Z7), [0050](0050-atestacje-i-weryfikacja-przed-wdrozeniem.md), [0052](0052-polityka-wyjatkow-bramek.md), [0053](0053-zbiorczy-raport-bezpieczenstwa.md) (R3), zadanie E07-13 (kamień milowy M3; w ADR-ach „E07-14”), `experiment/PROTOCOL.md` (P1, P4, K2, K5), [`experiment/versions/variant-b.yaml`](../../experiment/versions/variant-b.yaml), [`docs/wersje.md`](../wersje.md), [dziennik 2026-12-01](../log/2026-12-01.md), PR #49

## Kontekst

Wariant B (potok DevSecOps) jest kompletny:

- jeden workflow `devsecops-ci.yml` z jobami A i bramkami (ADR-0050),
- atestacje i weryfikacja przed wdrożeniem (ADR-0050),
- polityka wyjątków (ADR-0052),
- zbiorczy raport (ADR-0053).

Pilotaż i seria eksperymentu (E09) potrzebują jednej nazwanej wersji B, tak jak wariant A ma `pipeline-a-v1` (ADR-0041). Wariant B różni się od A tym, że jego zachowanie zależy nie tylko od plików workflow, ale też od skryptów bramek, pliku wyjątków, wersji narzędzi z PyPI i reguł własnych. Protokół wymaga zamrożenia progów i konfiguracji bramek przed serią (K5).

Do ustalenia było:

- co obejmuje zamrożenie,
- gdzie żyje tabela wersji z kryterium zadania (`docs/wersje.md`),
- co zrobić z osobnym `workflow-lint.yml` (H8),
- które zaległe weryfikacje zrobić przed tagiem,
- jak przeprowadzić zamrożenie,
- zasada zmian,
- dwie otwarte sprawy: data wpisów Z7 i mapowanie kroku B26.

## Czynniki decyzyjne

- odtwarzalność i uczciwe porównanie A/B (K2, K5),
- spójność z zamrożeniem A (ADR-0041),
- jedno źródło prawdy o wersjach,
- koszt (czas, kredyty AWS),
- przydatność do tekstu pracy (rozdz. 4).

## Rozważane opcje

| Sprawa | Opcje (pierwsza wybrana) |
|---|---|
| P1. Tabela wersji `docs/wersje.md` | generowana skryptem z `variant-a.yaml` i `variant-b.yaml`; pisana ręcznie dla A i B; tylko YAML, bez Markdownu |
| P2. `workflow-lint.yml` | job w `devsecops-ci.yml` z tą samą nazwą checku; zostaje osobnym workflow (odwrócenie H8) |
| P3. Zaległe decyzje | Z7 i B26 teraz, zmiany katalogu (GT-09, GT-12) w pilotażu E09; wszystko teraz (z nową wersją metodyki); wszystko w pilotażu |
| P4. Test idempotencji `user-data.sh` (ADR-0050) | w pilotażu E09; teraz, przed tagiem |
| P5. Zakres zamrożenia | wszystko, co czyta potok; tylko workflow, jak w A |
| P6. Weryfikacje z ADR-0042 | tylko to, co zmienia działanie bramek; wszystko przed tagiem; wszystko w pilotażu |
| P7. Przebieg zamrożenia | dwa PR (zmiany potoku, potem dokumenty) i tag z adnotacją na scaleniu drugiego; jeden PR; dwa PR i tag podpisany |
| P8. Zmiany po zamrożeniu | jak w A, Dependabot dalej na `main`; jak w A, Dependabot wstrzymany; zakaz zmian |
| P9. Data `expires` wpisu Z7 | 2027-05-31, jak pozostałe; data wpisu + 30 dni; koniec serii |
| P10. Mapowanie B26 (`report`) | TEST-1* (raporty) i PO.4.2; bez mapowania, z opisem; tylko PO.4.2 |

## Decyzja

Opcje i rekomendacje przygotował agent. Autor wybrał rekomendację w każdej sprawie i wskazał swoje powody (wywiad 2026-12-01, zapis na tablicy zadań przy E07-13).

| # | Decyzja | Powody autora |
|---|---|---|
| P1 | `docs/wersje.md` generuje `experiment/scripts/versions_table.py` z obu manifestów; test pilnuje, że plik jest aktualny | jedno źródło prawdy, gotowe do rozdz. 4, mały koszt |
| P2 | Job `workflow-lint` w `devsecops-ci.yml` pod tą samą nazwą (wymagany check bez zmian), `report` i `attest` czekają na niego, `workflow-lint.yml` usunięty (PR #49) | cały wariant B w jednym pliku, pomiar M4 w jednym przebiegu, zgodnie z H8 |
| P3 | Z7 i B26 rozstrzygnięte teraz; poprawki katalogu (tekst GT-12, Semgrep jako detektor GT-09) w pilotażu E09 | należą do potoku B, pilotaż jest od poprawiania procedury, tag nie czeka |
| P4 | Test idempotencji `user-data.sh` w pilotażu E09 | poza zakresem tagu, pilotaż i tak stawia AWS, koszt kredytów i czasu |
| P5 | Zamrożenie obejmuje wszystko, co czyta potok: `.github/` (workflows, scripts, tools, `gate-exceptions.yaml`, `zizmor.yml`, `dependabot.yml`, `CODEOWNERS`), `semgrep-rules/`, `experiment/scripts/aggregate_findings.py` i `infra/terraform/work/verify-attestation.sh`. Lista w `variant-b.yaml` (`zakres_zamrozenia`) | odtwarzalność, uczciwe porównanie |
| P6 | Przed tagiem tylko weryfikacje, które zmieniają decyzję bramki: poziomy ważności, wyłączenie komentarzy, kody wyjścia, wersje za digestami, dodatki ZAP | wpływ na wynik, mniejsze zadanie, uczciwy opis (reszta jawnie jako TODO) |
| P7 | PR 1 zmienia potok, a zielony push na `main` po nim jest przebiegiem kontrolnym. PR 2 zmienia tylko dokumenty (manifest, `docs/wersje.md`, ten ADR). Tag z adnotacją `pipeline-b-v1` na commicie scalenia PR 2 | przebieg kontrolny zapisany w tagu, spójnie z A, mały PR do przeglądu |
| P8 | Zmiana B po zamrożeniu tylko przed serią właściwą: PR, tag `pipeline-b-v<N>`, wpis w dzienniku, aktualizacja manifestu; po starcie serii P1. Dependabot działa dalej na `main`, bo gałąź `exp/variant-b` bierze workflow z tagu | ślad zmian, realizm, bezpieczeństwo `main`, spójnie z A |
| P9 | Wpis dodany w serii według Z7 dostaje `expires: 2027-05-31` | nie wygaśnie w serii, jeden przegląd, spójność z W3/W5, prostota |
| P10 | B26 → TEST-1* (część o raportach) [@NIST-SP800-204D] i PO.4.2 [@NIST-SP800-218] | najbliższe treścią, pełna tabela zgodności, oba kody już w notatkach z lektur |

Decyzje agenta:

- **Rodzaj tagu:** z adnotacją, jak w A. Autor wybrał to w P7, a decyzja nie wymaga kluczy.
- **Wyniki weryfikacji P6** są w `variant-b.yaml`, sekcja `kontrola_zamrozenia`, tak jak sekcja o tej samej nazwie w `variant-a.yaml`.
- **Manifest B przejmuje części wspólne z A:** runner, uv, Python CI, Docker, `setup-uv`, zależności, obrazy aplikacji i publikację. Dzięki temu diff A/B pokazuje różnice bez sięgania do drugiego pliku. Zależności i obrazy aplikacji zostają poza zakresem tagu potoku, bo zamraża je tag czystej wersji (P1).
- **Testy (`experiment/scripts/tests/test_versions_table.py`)** sprawdzają manifest z workflow:
  - każda akcja przypięta w `.github/workflows/` ma w manifeście ten sam SHA,
  - każdy obraz narzędzia z `devsecops-ci.yml` jest w manifeście,
  - lista plików workflow się zgadza.

### Wynik weryfikacji P6 (2026-12-01)

Kontrolę wykonano lokalnie w Dockerze, na obrazach z digestów workflow. Semgrep, Bandit i Checkov zainstalowano z plików `.github/tools/*.txt` z hashami. Każde narzędzie uruchomiono na małych próbkach syntetycznych: czystej, ze zgłoszeniem i z nieistniejącym celem. Szczegóły są w `variant-b.yaml` (`kontrola_zamrozenia`).

- **Wersje za digestami** są zgodne z komentarzami w workflow. ADR-0042 podawał Semgrep 1.181.0, a potok od E07-04 używa 1.185.0.
- **Poziomy ważności** wszystkich narzędzi są zgodne z progami bramek. Semgrep 1.185.0 oddaje w raporcie obie skale bez zmian (`ERROR`, `WARNING`, `INFO` oraz `CRITICAL`…`LOW`). zizmor 1.32.0 ma poziomy `informational`, `low`, `medium` i `high`.
- **Wyłączenie komentarzy (D13):**
  - `--disable-nosem` i `--ignore-nosec` działają, komentarz nie ukrywa zgłoszenia,
  - hadolint 2.15.1 ma opcję `--disable-ignore-pragma`.
- **Kody wyjścia** są zgodne z komentarzami w workflow. Dwa przypadki z kodem 0 przy nieistniejącym celu:
  - Bandit: job `sast` i tak kończy się błędem na wcześniejszym kroku Semgrepa (kod 2),
  - Checkov: bramka `iac` odrzuca raport bez wyników.
- **Dodatki ZAP** załadowane z obrazu 2.17.0 (`-suppinfo`) zapisano w manifeście.
- **Z3 z oceny SLSA:** `devsecops-ci.yml` nadal nie ma `workflow_dispatch`, `inputs` ani `vars`.
- Pewność B105 (ADR-0045) i ryzyko reguł ZAP 10020 i 10098 (ADR-0051) zostały już ustalone wcześniej. Przy tej kontroli tylko je potwierdzono.

## Konsekwencje

- (+) Wariant B ma jedną nazwaną wersję. Seria i pilotaż odwołują się do `pipeline-b-v1`, a gałąź `exp/variant-b` (E09) bierze z niego workflow.
- (+) Tag zamraża także progi, wyjątki i wersje narzędzi (K5), a nie tylko joby. Zmiana progu w czasie serii wymaga nowego tagu, więc nie przejdzie niezauważona.
- (+) `findings.json` z CI obejmuje wszystkie 11 narzędzi, także grupę workflow (GT-15…17). Tryb lokalny agregatora służy już tylko do analizy starszych przebiegów.
- (+) Tabela do rozdz. 4 nie rozjedzie się z manifestem. Test wykrywa też akcję albo obraz zmieniony w workflow bez wpisu w manifeście.
- (−) Tag nie jest podpisany, jak w A. Autentyczność opiera się na dostępie do repozytorium i rulesecie tagów (bez usuwania i przesuwania, ADR-0043 H11).
- (−) Części zachowania nie da się zamrozić:
  - zestaw reguł Semgrepa `p/default` (pobierany w każdym przebiegu, ślad w `semgrep-ruleset.json`),
  - baza OSV (Z7),
  - obraz runnera,
  - wersja łatkowa Pythona w CI.

  Materiał do 5.3 (odtwarzalność).
- (−) Dependabot zmienia `main` po zamrożeniu. Tag się nie zmienia, ale `main` odjeżdża od `pipeline-b-v1`. Do serii liczy się tag (P8).
- Do pilotażu (E09):
  - poprawki katalogu GT-09 i GT-12 (wymagają zgody promotora, bo katalog jest zamrożony w `methodology-v1`),
  - test idempotencji `user-data.sh`,
  - zachowanie digestu przy `docker save`/`docker load` (E07-01),
  - push protection a GT-02.

## Źródła

- [@NIST-SP800-204D]: TEST-1* (mapowanie B26, P10).
- [@NIST-SP800-218]: PO.4.2 (mapowanie B26, P10).
- Materiał wewnętrzny:
  - `experiment/PROTOCOL.md` (P1, P4, K2, K5),
  - ADR-0041–ADR-0053,
  - `docs/notes/nist-800-204d.md`, `docs/notes/nist-ssdf.md`,
  - przebiegi 46599413936 (PR #49) i 46600121078 (push na `main`, przebieg kontrolny).
