# 0051. DAST: ZAP baseline na obrazie z artefaktu `build`

- **Status:** przyjęty
- **Data:** 2026-11-30
- **Decydujący:** autor pracy, po rekomendacjach agenta
- **Powiązane:** [0023](0023-uruchamianie-stosu-docker-compose.md) (compose, losowe sekrety w CI), [0042](0042-projekt-potoku-wariantu-b.md) (krok B20; D2, D6, D8, D9, D13), [0047](0047-skanowanie-iac-checkov-trivy-hadolint.md) (`--skip-check-update` jako wzór DA9), [0048](0048-skanowanie-obrazu-trivy.md) (M2: wyjątki czystej wersji), [0049](0049-sbom-syft.md) (artefakt `image-archive`), [0050](0050-atestacje-i-weryfikacja-przed-wdrozeniem.md) (workflow B, `attest` z `needs` na bramki), [`docs/projekt-potoku.md`](../projekt-potoku.md), [`experiment/PROTOCOL.md`](../../experiment/PROTOCOL.md) (zasada 4, P2), zadanie E07-10, `experiment/ground-truth.yaml` (GT-01, GT-05, GT-12–14), [dziennik 2026-11-30](../log/2026-11-30.md)

## Kontekst

ADR-0042 przewidział krok B20: job `dast` ładuje obraz z artefaktu joba `build` (D2), uruchamia go przez compose w runnerze, a ZAP w trybie baseline skanuje działającą aplikację. Blokują alerty o ryzyku `Medium` i `High`, a próg stosuje osobny krok na raporcie JSON (D8). Metodyka zamroziła tryb baseline (pasywny, z limitem czasu) jako bramkę na każdym PR (`PROTOCOL.md`, zasada 4, decyzja z E03-05), a protokół dodał regułę Replacer z nagłówkiem `Origin` dla reguły CORS 10098 (P2, 2026-11-16). Otwarte były: ryzyko reguł 10020 i 10098 w przypiętej wersji ZAP, zgłoszenia czystej wersji, sposób uruchomienia skanu i zasięg wobec katalogu.

Rozpoznanie agenta (2026-11-30, kod z `main` po `91b9c7e`, lokalnie przez compose, pojedyncze przebiegi, nie pomiar):

- **Wersja ZAP:** najnowsze stabilne wydanie to 2.17.1 z 2026-11-29. Obraz `ghcr.io/zaproxy/zaproxy:2.17.0` ma digest `sha256:9624669d…` i został zbudowany 2026-11-03.
- **Zachowanie `zap-baseline.py` w obrazie 2.17.0** (kod skryptu w obrazie):
  - bez opcji `-silent` w `-z` uruchamia ZAP z `-addonupdate -addoninstall pscanrulesBeta`, czyli przy każdym starcie aktualizuje dodatki i doinstalowuje reguły beta z internetu,
  - kody wyjścia: 0 brak zgłoszeń, 1 reguła `FAIL`, 2 reguła `WARN` (bez `-I`), 3 błąd, np. niedostępny cel,
  - `-D` to opóźnienie na skan pasywny; plan Automation Framework ma `passiveScan-wait` bez limitu.
- **Czysta wersja bez `-silent`:** 4 typy alertów `Medium`, 5 typów `Low` i 3 typy `Informational`, ok. 45 s:
  - `10202` (brak tokenów anty-CSRF, pewność Low) na `/login`,
  - `10055-5` (CSP `script-src 'unsafe-inline'`) na `/docs`,
  - `10055-13` (brak dyrektywy bez wartości domyślnej) na `/docs`,
  - `90003` (brak SRI) na `/docs`.

  Trzy ostatnie dotyczą strony Swagger UI generowanej przez FastAPI (`DOCS_CSP` w `app/ticketing/main.py`, zasoby z jsDelivr).
- **Reguły 10020 i 10098 mają ryzyko `Medium`.** Łatka GT-13 daje `10020-1`, a łatka GT-12 daje `10098` z dowodem `access-control-allow-origin: *`, ale tylko z regułą Replacer. Bez niej reguła 10098 przechodzi (jeden przebieg).
- **Zasięg:** wszystkie endpointy API wymagają tokenu Bearer (`get_current_user`), a publiczne są `/`, `/login`, `/docs`, `/health`, `/version` i `POST /api/auth/login`. Baseline nie wysyła ataków (dokumentacja ZAP baseline, `docs/narzedzia.md`), więc wstrzyknięcia SQL (GT-01) i path traversal (GT-05) nie wykryje także po zalogowaniu. Błąd 500 z GT-14 wymaga zalogowania i żądania POST (E04-01).
- **Obraz:** `docker save` i `docker load` zachowują identyfikator obrazu (lokalnie, magazyn containerd). Plik compose nazywa obraz aplikacji `ticketing:local`.

## Czynniki decyzyjne

- skuteczność wobec GT-12 i GT-13 (M1, H1) bez blokowania czystej wersji (M6),
- zgodność z polityką bramek ADR-0042 (D2, D6, D8, D9, D13) i z zamrożonym protokołem (zasada 4, P2),
- odtwarzalność wyniku w serii (K4, K5, zasada 6 w `AGENTS.md`) i powtarzalność skanu (TN5),
- koszt czasu PR (H2a, M5) i prostota konfiguracji,
- TEST-1* [@NIST-SP800-204D], PW.8.1 i PW.8.2 [@NIST-SP800-218], DAST w potoku [@OWASP-DevSecOps-Guideline].

## Rozważane opcje

| Pytanie | Rozważane opcje |
|---|---|
| DA1. 4 alerty `Medium` czystej wersji | wyjątki (D6); poprawka czystej wersji; poprawka 10055 i wyjątki dla reszty; wyłączenie `/docs` |
| DA2. Uwierzytelnienie skanu | bez logowania; token konta startowego przez Replacer |
| DA3. GT-01, GT-05 i GT-14 w B20 | urealnienie projektu; aktywny skan; API scan z OpenAPI |
| DA4. Wersja ZAP | 2.17.0 po digeście; 2.17.1 po karencji |
| DA5. Progi i wyjątki | próg w bramce, wyjątki w `gate-exceptions.yaml`, bez pliku reguł ZAP; dodatkowo `rules.tsv`; tylko `rules.tsv` |
| DA6. Dopasowanie wyjątku | `alertRef` i ścieżka URL; tylko ID reguły |
| DA7. Raporty | JSON i HTML; dodatkowo SARIF |
| DA8. Limity czasu | domyślny pająk i limit czasu joba; pająk AJAX; jawny limit `-T` |
| DA9. Dodatki ZAP | `-silent` (dodatki z obrazu); aktualizacja dodatków przy starcie |
| DA10. Opóźnienie skanu pasywnego | `-D 5`; bez opóźnienia |

## Decyzja

Opcje i rekomendacje przygotował agent. Autor wybrał opcje i wskazał powody z listy w wywiadzie z 2026-11-30. Poniżej są tylko powody autora. We wszystkich pytaniach autor wybrał rekomendację agenta.

| # | Decyzja | Powody autora |
|---|---|---|
| DA1 | 4 alerty `Medium` czystej wersji idą na listę wyjątków `zap`; aplikacja bez zmian | spójne z D6 i M2 (ADR-0048), aplikacja bez zmian, mniejszy koszt |
| DA1a | Uzasadnienia wyjątków: `/docs` to CSP i zasoby Swagger UI z FastAPI, a zmiana wymaga zmiany czystej wersji, czego D6 nie dopuszcza przed serią; `/login`: API uwierzytelnia tokenem Bearer w nagłówku, nie ciasteczkiem (jak wyjątek Semgrep z E07-04) | zatwierdzone przez autora |
| DA2 | Skan bez logowania: publiczne strony i endpoint logowania | baseline jest pasywny, bez sekretów w ZAP, prostota konfiguracji |
| DA3 | B20 deklaruje tylko GT-12 i GT-13. GT-01, GT-05 i GT-14 zostają przy SAST, a ograniczenie DAST trafia do 5.3 | PROTOCOL v1 zamrożony, krótszy czas PR, uczciwy opis |
| DA4 | ZAP 2.17.0, obraz po digeście | karencja 7 dni (jak `gh` 2.105.0 w ADR-0050), wersja już sprawdzona |
| DA5 | Próg D8 w `.github/scripts/dast_gate.py`, wyjątki w `.github/gate-exceptions.yaml`, ZAP z domyślnymi poziomami reguł (bez `rules.tsv`) | jedno miejsce wyjątków, zgodne z D8, pełny raport dla M1 |
| DA6 | Wyjątek po `alertRef` i ścieżce URL | wąski wyjątek, spójne z Trivy, czytelna lista |
| DA7 | Raporty JSON i HTML w artefakcie `dast-reports`, bez SARIF | wystarcza do kryterium, brak tej opcji w baseline, mniej konfiguracji |
| DA8 | Domyślny pająk tradycyjny (`-m 1`), bez pająka AJAX, limit czasu joba 15 min | krótki skan, prostota |
| DA9 | `-silent`: ZAP nie aktualizuje i nie doinstalowuje dodatków, więc reguły wynikają z digestu obrazu (bez `pscanrulesBeta`) | rekomendacja agenta przyjęta bez wskazania dodatkowych powodów |
| DA10 | `-D 5`: 5 s na dokończenie skanu pasywnego | rekomendacja agenta przyjęta bez wskazania dodatkowych powodów |

Decyzje agenta (techniczne, w ramach decyzji autora i ADR-0042):

- **Job `dast` w `devsecops-ci.yml`:**
  - `needs: build` i `if: !cancelled()`, jak `sbom`, więc DAST działa także wtedy, gdy bramka obrazu blokuje, o ile archiwum zostało wysłane,
  - `attest` ma `needs` także na `dast` (D3).
- **Uruchomienie aplikacji:**
  - obraz z archiwum `image-archive` dostaje tag `ticketing:local`,
  - `sh scripts/ci-env.sh` (losowe sekrety, ADR-0023), potem `docker compose up --no-build --wait`,
  - identyfikator skanowanego obrazu trafia do podsumowania przebiegu (zasada 4),
  - ZAP działa w sieci compose (`ticketing_default`) z celem `http://app:8000`.
- **Reguła Replacer** dodaje `Origin: https://zap.example` do każdego żądania (P2). Ta sama konfiguracja dla czystej i podatnej wersji.
- **Kod wyjścia ZAP:** `-I` daje 0 przy alertach, a każdy inny kod (3: błąd, niedostępny cel) przerywa job (fail closed).
- **Bramka `dast_gate.py`** (wzór `image_gate.py`):
  - ryzyko `Medium` lub `High` blokuje niezależnie od pewności alertu,
  - zgłoszenie to para (`alertRef`, ścieżka URL bez schematu, hosta i zapytania),
  - kod 2 (fail closed): brak albo nieczytelny raport, raport bez listy `site`, raport innej wersji ZAP niż `ZAP_VERSION`, raport bez skanowanego hosta, niekompletny wpis wyjątku, nieznany `riskcode`,
  - nieużyty wyjątek daje ostrzeżenie; tabela w podsumowaniu przebiegu.
- **PyPI dla bramki:** `.github/tools/dast.in` i `dast.txt` (PyYAML 6.0.3 z hashami, `uv pip compile --exclude-newer 2026-11-23`).
- **Artefakt `dast-reports`:** `zap.json`, `zap.html`, `zap.yaml` (plan Automation Framework), `app.log`; retencja 90 dni. Log aplikacji sprawdzony lokalnie: nie zawiera sekretów z `.env`.

## Konsekwencje

- (+) Krok B20 z `docs/projekt-potoku.md` jest zrealizowany. Zamknięte TODO z ADR-0042: ryzyko reguł 10020 i 10098 w przypiętej wersji (`Medium`).
- (+) Test lokalny (2026-11-30): replika joba z tymi samymi obrazami po digeście (build, `docker save`, `docker load`, compose `--no-build`, ZAP, bramka), compose pod osobną nazwą projektu. Skan ZAP trwa 13–24 s, start stosu ok. 16 s.

  | Scenariusz | Alerty `Medium` (alertRef, ścieżka) | Bramka |
  |---|---|---|
  | czysta wersja, 2 przebiegi | 4 i 3, wszystkie na liście wyjątków (w drugim `10055-13` nie wystąpił: ostrzeżenie o nieużytym wyjątku) | przechodzi (kod 0) |
  | GT-12 (`allow_origins=["*"]`) | `10098` na 5 ścieżkach, blokujące | blokuje (kod 1) |
  | GT-13 (bez `frame-ancestors` i `X-Frame-Options`) | `10020-1` na `/`, `/login`, `/docs` oraz `10055-13` na `/`, `/login`, blokujące | blokuje (kod 1) |
  | brak raportu, raport nie z ZAP, inna wersja ZAP, inny host, wpis wyjątku bez `reason`, brak pliku wyjątków | — | kod 2 |
  | niedostępny cel | — | ZAP kończy się kodem 3 |

  Powtarzalność z `-silent` i `-D 5`: GT-12 i GT-13 wykryte w 3 z 3 powtórzeń. actionlint i zizmor (`regular`, od `low`) bez uwag.
- (+) Test w CI (2026-11-30):
  - **PR #41** (czysta wersja, `568c7c7`, przebieg `devsecops-ci` 46481868205): wszystkie checki zielone, `attest` i `verify` pominięte (PR).
    - `dast` przechodzi: 3 alerty `Medium`, wszystkie na liście wyjątków, ostrzeżenie o nieużytym wyjątku `10202 /login`.
    - Job trwa około 86 s: pobranie obrazów narzędzi około 21 s, start stosu z archiwum około 30 s, ZAP około 18 s, bramka około 3 s. Pojedynczy przebieg.
  - **PR #42** (szkic, łatki GT-12 i GT-13; zamknięty bez scalania, przebieg 46481931682):
    - `dast` blokuje 8 zgłoszeń: `10098` (GT-12) na `/`, `/login` i `/static/style.css`, `10020-1` (GT-13) na `/`, `/docs` i `/login`, `10055-13` na `/` i `/login`. 4 zgłoszenia mają wyjątki,
    - `sast` blokuje GT-12 (Semgrep `python.fastapi.security.wildcard-cors.wildcard-cors`), zgodnie z katalogiem,
    - pozostałe joby zielone.
  - Artefakt `dast-reports` (`zap.json`, `zap.html`, `zap.yaml`, `app.log`) jest w obu przebiegach.
- (+) Bez logowania ZAP nie dostaje haseł kont startowych. Sekrety środowiska testowego są losowe i istnieją tylko w jobie (ADR-0023).
- (−) **`-silent` zmienia zestaw reguł względem rozpoznania.** Bez reguł beta nie działają m.in. 10063 (Permissions Policy), 90004 (nagłówki Cross-Origin-*) i 10049 (cache). Żadna z nich nie jest oczekiwanym detektorem pozycji katalogu. Wersje dodatków w obrazie: TODO: zweryfikować (`zap.sh -suppinfo`) i zapisać w manifeście przy zamrożeniu.
- (−) **Wynik skanu nie jest w pełni powtarzalny (TN5).**
  - Bez opóźnienia alerty ze strony `/login` (10202, 10111) wystąpiły lokalnie w 3 z 4 przebiegów czystej wersji, z `-D 5` w 5 z 5. W CI (PR #41) `10202` nie wystąpił mimo `-D 5`, więc opóźnienie zmniejsza zmienność, ale jej nie usuwa.
  - `10055-13` na `/docs` wystąpił w 3 z 5 przebiegów z `-D 5`.
  - Zestaw ścieżek z alertem 10098 albo 10020 różni się między powtórzeniami, choć pozycja jest wykryta w każdym.

  Przyczyna: TODO: zweryfikować. Dla bramki czystej wersji zmienność daje tylko ostrzeżenie o nieużytym wyjątku. Dla serii potwierdza potrzebę powtórzeń GT-12–14 (`PROTOCOL.md`, pilotaż). Materiał do 5.3.
- (−) **Zasięg DAST jest wąski.** Bez logowania i bez ataków ZAP sprawdza tylko konfigurację odpowiedzi HTTP publicznych stron. Katalog (`ground-truth.yaml`, v1 zamrożona) nadal wymienia ZAP jako hipotetyczny detektor GT-01 i GT-05. Hipotezy nie zmieniamy, a wynik pokaże seria. Pułap H1 się nie zmienia, bo GT-01 i GT-05 mają detektory SAST. Opis GT-12 w katalogu („ZAP działa bez dodawania nagłówka Origin”) jest nieaktualny po P2. Zmiana tekstu katalogu wymaga wpisu w dzienniku, więc zostaje do decyzji autora (TODO).
- (−) Wyjątki zawierają zgłoszenia w zasobach FastAPI (Swagger UI), których projekt nie kontroluje bez zmiany czystej wersji. Po serii można je usunąć: zasoby lokalne z SRI, `form-action` w `DOCS_CSP`.
- Na PR obraz z archiwum nie trafia do rejestru, więc zasada 4 dotyczy przebiegu push. Sprawdzone w przebiegu push 46484263760 (`9dccfd8`): archiwum `image-archive`, które ładuje `dast`, ma ten sam digest konfiguracji obrazu (`sha256:5570327e…`, czyli identyfikator obrazu z listą warstw nieskompresowanych) co manifest wypchnięty przez `build`. Digesty manifestów się różnią: archiwum ma manifest OCI z warstwami nieskompresowanymi (`sha256:0d585148…`), a GHCR manifest Docker v2 z warstwami skompresowanymi przy pushu (`sha256:65109814…`). „Ten sam digest” z zasady 4 trzeba więc rozumieć jako ten sam obraz (konfiguracja i warstwy), a nie ten sam digest manifestu. Materiał do 4.3.
- (−) Konfiguracja bramki jest w repozytorium, więc PR może ją zmienić (ryzyko resztkowe, `docs/projekt-potoku.md` 4.6).
- Kolejne kroki:
  - ~~**po scaleniu:** `dast` jako wymagany check w rulesetach `main` i `exp-variant-b` (`settings.sh apply` za zgodą autora)~~ wykonane 2026-11-30: PR #41 scalony (`9dccfd8`), szkic PR #42 zamknięty bez scalania, `apply` zaktualizował rulesety `main`, `tags` i `exp-variant-b`; API potwierdza `dast` jako wymagany check w `main` i `exp-variant-b`. Przebieg na pushu do `main` (`devsecops-ci` 46484263760): wszystkie joby zielone, w tym `dast`, `attest` i `verify`; `workflow-lint` też,
  - **E07-11:** wpisy `zap` dostają datę wygaśnięcia,
  - **E07-12:** zbiorczy raport czyta `zap.json` z artefaktu `dast-reports`,
  - **zamrożenie B:** wersje dodatków ZAP w manifeście, decyzja o tekście GT-12 w katalogu,
  - **po serii:** przegląd wyjątków `/docs`, aktualizacja ZAP.

## Źródła

- [@NIST-SP800-204D]: TEST-1*; notatki `docs/notes/nist-800-204d.md`.
- [@NIST-SP800-218]: PW.8.1, PW.8.2; notatki `docs/notes/nist-ssdf.md`.
- [@OWASP-DevSecOps-Guideline]: DAST w potoku, „fail closed”; notatki `docs/notes/owasp-devsecops.md`.
- Dokumentacja techniczna (poza rejestrem źródeł, dostęp 2026-11-30):
  - ZAP baseline scan: https://www.zaproxy.org/docs/docker/baseline-scan/
  - kod `zap-baseline.py` i `zap_common.py` w obrazie 2.17.0 (`-addonupdate`, `-silent`, `-D`, kody wyjścia),
  - wydania ZAP: https://github.com/zaproxy/zaproxy/releases (v2.17.1 z 2026-11-29),
  - wersje obrazu: pakiet `zaproxy` w GHCR (tag `2.17.0`, `20261103-stable`).
