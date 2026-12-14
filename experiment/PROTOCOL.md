# Protokół eksperymentu

Wersja: v1, zamrożona 2026-11-11 razem z metodyką po akceptacji promotora (E03-07, [notatka](../docs/meetings/2026-11-11-promotor.md), tag `methodology-v1`). Każdą późniejszą zmianę zapisujemy w dzienniku badawczym z uzasadnieniem. Poprawki po pilotażu E09-01 (2026-12-08) zebrano w sekcji 7. Promotor przyjął je bez uwag 2026-12-14 ([notatka](../docs/meetings/2026-12-14-promotor.md)).

Protokół opisuje, jak porównujemy wariant A (CI/CD bez kontroli bezpieczeństwa) z wariantem B (potok DevSecOps). Pytania badawcze, hipotezy i metryki są w [`docs/metodyka.md`](../docs/metodyka.md), a katalog podatności referencyjnych w [`ground-truth.yaml`](ground-truth.yaml) i [`README.md`](README.md).

## 0. Zasady scenariusza

Decyzje autora z 2026-10-13 (uzasadnienia i odrzucone opcje: [`docs/log/2026-10-13.md`](../docs/log/2026-10-13.md)).

1. **Dwie serie.** Seria skuteczności wprowadza pozycje katalogu i mierzy, co potok zatrzymuje (M1–M3, M6). Seria czasowa mierzy czas potoku na czystym kodzie (M4, M5).
2. **Jedna pozycja = jedna próba.** Każda próba to pull request od czystej wersji aplikacji, który wprowadza dokładnie jedną pozycję katalogu. Daje to 20 prób na wariant, razem 40. Blokadę przypisujemy jednoznacznie jednej pozycji.
3. **Rozdzielenie wariantów.** Jedno repozytorium, dwie gałęzie bazowe `exp/variant-a` i `exp/variant-b`. Każda zawiera tę samą czystą aplikację i tylko workflow swojego wariantu.
4. **DAST jako bramka przed wdrożeniem.** W wariancie B OWASP ZAP w trybie baseline (pasywnym, z limitem czasu) skanuje kontener uruchomiony w runnerze GitHub Actions na każdym pull requeście. Na produkcję trafia ten sam obraz (ten sam digest).
5. **Decyzja „zatrzymana / przepuszczona” pochodzi z logów potoku.** Audyt po wdrożeniu jest lekkim pomiarem kontrolnym M3, poza potokiem: jedno wdrożenie zbiorcze na wariant i audyt tła czystej wersji (sekcja 4).

## 1. Przygotowanie

Kroki P1–P5 są wymaganiami dla zadań implementacyjnych (aplikacja E04, potoki, infrastruktura E05). Wszystkie muszą być spełnione przed pierwszą próbą serii właściwej.

### P1. Zamrożenie badanych elementów

- Katalog podatności referencyjnych w wersji v1 (po E03-07), razem z regułami własnymi Semgrep dla GT-06 i GT-14 (decyzja autora z 2026-10-20, `docs/metodyka.md`, p. 4.3).
- Konfiguracja serii porównawczej CodeQL: 14 pozycji, zestaw `security-extended`, osobny workflow uruchamiany ręcznie po serii właściwej (decyzje autora z 2026-10-20, `docs/metodyka.md`, p. 4.3).
- Czysta wersja aplikacji oznaczona tagiem git (roboczo `exp-clean-v1`).
- Workflow obu wariantów w wersji końcowej.
- Progi bramek wariantu B (np. minimalna ważność zgłoszenia, które blokuje) zapisane w konfiguracji i w dzienniku badawczym.
- Ochrona gałęzi `exp/variant-b` (branch protection): joby-bramki są wymaganymi status checks, więc nieudana bramka uniemożliwia scalenie, a tym samym wdrożenie.
- Narzędzia wariantu B zapisują pełne raporty, także zgłoszenia poniżej progu blokady (potrzebne do M1). Próg blokady stosuje osobny krok bramki.

Po rozpoczęciu serii właściwej nie zmieniamy żadnego z tych elementów. Zmiana progu po obejrzeniu wyników byłaby dopasowaniem potoku do wyniku (zagrożenie trafności wewnętrznej TW2, `docs/metodyka.md`, p. 4.5). Jeśli zmiana okaże się konieczna, zapisujemy ją w dzienniku z uzasadnieniem i powtarzamy całą serię.

### P2. Przypięcie wersji

- Runner: etykieta konkretnej wersji systemu (`ubuntu-24.04`), nie `ubuntu-latest`.
- Akcje GitHub przypięte do pełnego SHA commita, obrazy narzędzi (m.in. ZAP, Trivy) do digestu.
- Zależności aplikacji zapisane z dokładnymi wersjami.
- **Bazy podatności** (Trivy, skaner zależności) aktualizują się przy każdym uruchomieniu i nie są zamrażane. Serię skuteczności wykonujemy w krótkim oknie czasu (docelowo jeden dzień), a przy każdym przebiegu zapisujemy wersję lub datę bazy. Nowe CVE, które pojawią się w trakcie, klasyfikujemy jako zgłoszenia spoza katalogu ([`README.md`](README.md), „Jak liczymy trafienia”).
- **Ustawienia skanerów** (decyzje autora z 2026-11-16, uzupełnienie v1 zapisane w `docs/log/2026-11-16.md`; uzasadnienia w [`docs/weryfikacja-todo-2026-11-16.md`](../docs/weryfikacja-todo-2026-11-16.md)):
  - skanery uruchamiamy bezpośrednio (CLI z przypiętą wersją albo oficjalny obraz po digeście), nie przez akcje firm trzecich;
  - bramka Trivy w wariancie B pomija podatności bez dostępnej poprawki (`--ignore-unfixed`); w pomiarze nie ma innych wyjątków od bramek;
  - Trivy działa z `--skip-check-update`, czyli z regułami wbudowanymi w przypiętą binarkę; wersję reguł zapisujemy w manifeście wersji (P4);
  - ZAP baseline dostaje regułę Replacer, która dodaje do żądań nagłówek `Origin` (pająk ZAP go nie wysyła, a bez niego reguła CORS 10098 nie ma czego ocenić); ta sama konfiguracja dla czystej i podatnej wersji;
  - sprawdzenie spójności `requirements.txt` z `uv.lock` jest krokiem wspólnym obu wariantów.

### P3. Gałęzie

- Z tagu czystej wersji powstają gałęzie bazowe `exp/variant-a` i `exp/variant-b`.
- Dla każdej pozycji katalogu przygotowujemy łatkę, która wprowadza tylko tę pozycję. Pozycje dotyczące workflow (GT-15, GT-16, GT-17) mają osobną łatkę dla każdego wariantu, bo pliki workflow wariantów się różnią.
- Skrypt nakłada każdą łatkę na obie gałęzie bazowe i tworzy 40 gałęzi prób. Szczegóły nazewnictwa i przygotowania gałęzi: E04-04.
- Każda łatka zachowuje działanie aplikacji: testy funkcjonalne przechodzą. Inaczej potok A zatrzymałby pozycję z powodu testów, a nie braku filtrów. Sprawdza to pilotaż (P5) na wariancie A.
- Każda łatka przechodzi też linting i formatowanie (`ruff check`, `ruff format --check` w `app/`), bo lint działa w obu wariantach. Ruff nie ma włączonych reguł bezpieczeństwa (`S`), więc sam nie wykrywa pozycji katalogu. Łatka nie może jednak zostawiać nieużywanych importów ani zmiennych (np. `require_admin` po GT-19) ani niesformatowanego kodu (decyzja autora z 2026-10-30, E04-05).

### P4. Zapis danych

Katalog `experiment/data/` przechowuje surowe dane:

- odpowiedzi GitHub REST API z czasami jobów i kroków (próba 1 przebiegu, `docs/metodyka.md`, p. 3.2), zbierane skryptem [`scripts/collect_timings.py`](scripts/collect_timings.py) z listy ID przebiegów ([ADR-0039](../docs/adr/0039-skrypt-zbierajacy-czasy-potoku.md)),
- raporty narzędzi w formacie maszynowym (JSON lub SARIF), pobrane z artefaktów przebiegu,
- manifest wersji: SHA akcji, digesty obrazów, wersje narzędzi i baz podatności, etykieta runnera.

Struktura plików (ustalona w pilotażu E09-01, wzór: [`data/pilot-e09-01/`](data/pilot-e09-01/README.md)):

| Ścieżka | Zawartość | Skąd |
| :--- | :--- | :--- |
| `experiment/data/<seria>/README.md` | opis serii: gałęzie bazowe, tabela przebiegów, obserwacje | ręcznie, po serii |
| `experiment/data/<seria>/trials.jsonl` | seria skuteczności: jeden rekord na próbę (wariant, pozycja, gałąź, `base_sha`, `head_sha`, numer PR, czas) | `experiment/seed/apply_seed.py --series <seria>` |
| `experiment/data/<seria>/runs/<run_id>/` | archiwum przebiegu: `run.json`, `artifacts/*.zip`, `logs.zip`, `archive.json`, `SHA256SUMS` ([ADR-0059](../docs/adr/0059-retencja-i-archiwizacja-artefaktow.md)) | [`scripts/archive_run.py`](scripts/archive_run.py) |
| `experiment/data/<seria>/manifest.csv`, `runs.csv`, `jobs.csv`, `steps.csv`, `raw/` | seria czasowa: lista przebiegów i odpowiedzi API z czasami jobów i kroków (wzór: `data/pilot-e06-04/`) | [`scripts/collect_timings.py`](scripts/collect_timings.py) |
| `experiment/data/<seria>/audit/<etap>/` | audyt po wdrożeniu (sekcja 4): `audit.json`, `r1.csv`, `aws.json`, `zap/`, `trivy/`, `SHA256SUMS` | [`scripts/audit.py`](scripts/audit.py) |

Nazwę serii podaje parametr `--series`. Nazwy serii właściwych (decyzja autora D2 z E09-02, 2026-12-08): seria skuteczności `eff-v1`, wspólna dla A i B; seria czasowa `time-pr-v1`, `time-main-a-v1` i `time-main-b-v1`. Wyniki audytu (sekcja 4) trafiają do `experiment/data/eff-v1/audit/<etap>/`, a zestawienia dla wariantów do `experiment/results/A/` i `experiment/results/B/` (D4). Raporty narzędzi wariantu B (`findings.json` w artefakcie `findings-report`) są w archiwum przebiegu, więc nie kopiujemy ich osobno. Archiwizujemy przebieg zaraz po jego zakończeniu, bo GitHub usuwa artefakty i logi po 90 dniach, a pole `pull_requests` w `run.json` po zamknięciu PR i usunięciu gałęzi próby (obserwacja z pilotażu). Przebieg zakończony `startup_failure` nie ma logów (HTTP 404): `archive.json` zapisuje wtedy `"logs": {"status": "unavailable"}`.

### P5. Pilotaż

Przed serią właściwą wykonujemy 1–2 próby i kilka przebiegów czasowych, żeby sprawdzić:

- skrypty tworzenia gałęzi, pobierania danych i zapisu,
- znaczenie pola `created_at` joba jako chwili wejścia do kolejki (otwarta kwestia z E03-04). Sprawdzone w pilotażu E06-04 obserwacją na żywo (`scripts/watch_jobs.py`) i grafem zależności jobów, bo interfejs GitHub nie pokazuje kolejki zakończonych jobów: `created_at` to chwila utworzenia joba i wejścia do kolejki (`docs/metodyka.md`, p. 3.2, uwagi),
- czy łatki przechodzą testy funkcjonalne w wariancie A (P3),
- czy workflow A różni się od workflow B wyłącznie krokami bezpieczeństwa (diff plików, K2 w sekcji 5),
- czy wynik próby jest powtarzalny: próbę wariantu B dla wybranych pozycji, zwłaszcza GT-12–14 wykrywanych przez ZAP, wykonujemy dwukrotnie i porównujemy zgłoszenia (zagrożenie TN5, `docs/metodyka.md`, p. 4.5).

Dane pilotażu oznaczamy jako pilotażowe i nie wchodzą do wyników.

Pilotaż E09-01 (2026-12-08): próby GT-02, GT-12, GT-16 w A i B oraz powtórzenie B GT-12; dane i obserwacje w [`data/pilot-e09-01/`](data/pilot-e09-01/README.md), poprawki procedury w sekcji 7.

## 2. Seria czasowa

Seria czasowa dostarcza M4 i M5 (`docs/metodyka.md`, p. 3.2): ile wariant B wydłuża potok względem wariantu A. Decyzje autora z 2026-10-13.

### 2.1. Zakres

- Wyzwalacze:
  - **PR**: przebieg wywołany aktualizacją pull requesta (pętla informacji zwrotnej programisty, H2a),
  - **main**: push na gałąź bazową wariantu (`exp/variant-a` albo `exp/variant-b`), z prawdziwym wdrożeniem czystej wersji do AWS. W metodyce wyzwalacz nosi nazwę „main”.
- Dla każdej pary (wariant, wyzwalacz): 1 przebieg rozgrzewkowy, nieliczony, i 20 przebiegów pomiarowych. Razem 80 przebiegów pomiarowych.
- Wszystkie przebiegi działają na czystej wersji aplikacji, więc bramki przechodzą i każdy przebieg dochodzi do końca.

### 2.2. Wywołanie przebiegów

Liczymy tylko pierwszą próbę przebiegu, więc ponowne uruchomienie („Re-run”) jest niedozwolone. Każdy przebieg pomiarowy wywołuje nowy, pusty commit (to samo drzewo plików co commit nadrzędny), który nie zmienia kodu:

- **PR:** dla każdego wariantu jeden pull request z gałęzi pomiarowej do gałęzi bazowej. Skrypt wypycha na gałąź pomiarową kolejne puste commity.
- **main:** skrypt wypycha puste commity bezpośrednio na gałąź bazową wariantu. Każdy push uruchamia pełny potok z wdrożeniem. Rulesety gałęzi bazowych (`exp-variant-a`, `exp-variant-b`, [ADR-0062](../docs/adr/0062-galezie-bazowe-wariantow.md)) wymagają pull requesta, więc bezpośredni push działa tylko przez obejście dla roli admina (konto autora). Obejście dotyczy wyłącznie pustych commitów serii czasowej; zmiany kodu i workflow na gałęziach bazowych idą przez PR (poprawka po pilotażu, sekcja 7).

Skrypt wywołujący: [`scripts/run_timing_series.py`](scripts/run_timing_series.py) (E09-01). Spełnia wymagania z pilotażu:

1. przebieg danego commita szuka po `head_sha` wypchniętego commita i zdarzeniu (`pull_request` albo `push`) w workflow wariantu, nie po nazwie gałęzi (przy kolejnych commitach na tej samej gałęzi wyszukiwanie po nazwie zwraca wcześniejszy przebieg),
2. kolejny commit wypycha dopiero wtedy, gdy żaden przebieg w repozytorium nie trwa (2.3, zasada 1), a w serii PR przeplata warianty: rozgrzewka A, rozgrzewka B, A1, B1, A2, B2… (zasada 2). W serii main czeka też, aż `/version` instancji pokaże rewizję wypchniętego commita, więc kolejny przebieg startuje po zakończeniu wdrożenia,
3. zapisuje udane przebiegi w `manifest.csv`, czyli w formacie wejściowym `collect_timings.py` (rola `warmup` z `seq` 0, rola `measure` z `seq` 1–20), a każdy krok (wypchnięcie, wynik) w `series.jsonl`,
4. przebieg zakończony inaczej niż `success`, commit bez przebiegu albo niepotwierdzone wdrożenie zatrzymuje serię (2.3, zasada 5). Skrypt nie powtarza przebiegu sam: po wyjaśnieniu przyczyny autor uruchamia go ponownie z `--retry`, a nieudany przebieg zostaje w `series.jsonl` i w dzienniku.

Pusty commit powstaje z drzewa wierzchołka gałęzi na `origin` (`git commit-tree`), więc ma to samo drzewo co gałąź bazowa i nie zmienia lokalnej kopii repozytorium. Gałąź pomiarowa serii PR to `exp/timing-<seria>-<v>`; pull request z niej nie jest scalany, a po serii zamykamy go i usuwamy gałąź. Seria main obejmuje jeden wariant na wywołanie, bo agent wdrożenia śledzi jedną gałąź (2.4). Przerwany skrypt wznawia serię po ponownym uruchomieniu z tymi samymi argumentami. Test na przebiegach main w sesji AWS pilotażu E09-01 (2026-12-08): rozgrzewka i 1 pomiar na wariant, wszystkie `success`, wdrożenie potwierdzone ([`data/pilot-e09-01/`](data/pilot-e09-01/README.md)).

### 2.3. Zasady pomiaru

1. **Jeden przebieg naraz.** Kolejny przebieg startuje dopiero po zakończeniu poprzedniego (wszystkich jobów, łącznie z wdrożeniem), żeby przebiegi nie konkurowały o runnery i środowisko.
2. **Przeplatanie wariantów.** W obrębie wyzwalacza przebiegi idą naprzemiennie: A, B, A, B… Zmienne obciążenie infrastruktury GitHub w ciągu dnia dotyka wtedy obu wariantów w podobnym stopniu.
3. **Bez cache.** Żaden wariant nie używa cache zależności ani warstw obrazu, więc każdy przebieg instaluje zależności i buduje obraz od zera (ADR-0035, ADR-0036). Przebieg rozgrzewkowy jest kontrolą przed serią: sprawdza, że gałąź, potok i (w serii main) wdrożenie działają. Nie wchodzi do wyników. Wynik odpowiada kosztowi przebiegu bez cache, a nie codziennej pracy z cache (ograniczenie do 5.3). Decyzja autora z 2026-11-20, [ADR-0038](../docs/adr/0038-seria-czasowa-bez-cache.md). Wcześniejsze brzmienie (2026-10-13) zakładało cache jak w codziennej pracy.
4. **Zapis warunków.** Przy każdym przebiegu zapisujemy: identyfikator przebiegu, wariant, wyzwalacz, numer kolejny, dla każdego joba chmurę, region i wersję obrazu runnera (z logu joba, `scripts/collect_timings.py`) oraz wersję bazy podatności. Joby jednego przebiegu mogą działać w różnych chmurach i na różnych wersjach obrazu; postępowanie: `docs/metodyka.md`, TN2.
5. **Przebiegi nieudane.** Przebieg przerwany z przyczyn infrastrukturalnych powtarzamy jako nowy i zapisujemy w dzienniku (`docs/metodyka.md`, p. 3.1). Przebieg, w którym bramka zablokowała czystą wersję, oznacza błąd przygotowania: przerywamy serię i wyjaśniamy przyczynę.

### 2.4. Wdrożenia w serii main

- Wdrażana jest wyłącznie czysta wersja, więc zabezpieczenia z sekcji 6 dotyczą jej w mniejszym stopniu. Środowisko istnieje tylko w oknie serii main.
- Czas wdrożenia zależy też od AWS. Ten składnik jest wspólny dla obu wariantów, więc nie zmienia narzutu M5 liczonego jako różnica median. Czas kroków skanerów pokazuje rozbicie M5.
- Oba warianty wdrażają do jednego środowiska, serie A i B wykonujemy kolejno (decyzja autora z 2026-11-16).

Czas trwania całej serii (szacunek z pojedynczych przebiegów pilotażu E09-01, bez zapasu na powtórzenia i kolejkę GitHub; [`data/pilot-e09-01/`](data/pilot-e09-01/README.md)):

| Część | Slot w pilotażu | Sloty | Szacunek |
| :--- | :--- | ---: | ---: |
| main A (z wdrożeniem) | 124–139 s od wypchnięcia do potwierdzenia wdrożenia | 21 | ok. 45–50 min |
| main B (z wdrożeniem) | 265–283 s | 21 | ok. 95–100 min |
| środowisko AWS: `apply`, przełączenie A → B, `teardown` | `apply` 29 s + pierwsze wdrożenie 75 s; przełączenie 58 s + 88 s; teardown 46 s | – | ok. 5 min |
| PR A i B naprzemiennie (bez AWS) | przebieg PR: A ok. 73 s, B 234–263 s (zegar ścienny prób pilotażowych) plus do 15 s odpytywania API na przebieg | 42 | ok. 2 h |

Seria main zajmuje więc jedno okno AWS około 2,5 h, czyli mniej niż czas życia instancji (8 h, ADR-0034); seria PR nie wymaga AWS. Razem ok. 4,5 h.

## 3. Seria skuteczności

Seria skuteczności dostarcza M1–M3, M6 i M9 (`docs/metodyka.md`, p. 3.2). Decyzje autora z 2026-10-13.

### 3.1. Przebieg jednej próby

Próba to para (wariant v, pozycja k katalogu).

1. Skrypt ([`seed/apply_seed.py`](seed/apply_seed.py)) tworzy gałąź próby `exp/trial-<v>-<GT-xx>` od gałęzi bazowej wariantu v, nakłada łatkę pozycji k, otwiera pull request do gałęzi bazowej i dopisuje rekord próby do `trials.jsonl` (P4).
2. Uruchamia się potok PR wariantu v. Liczy się tylko pierwsza próba przebiegu. Przebieg próby wskazuje `head_sha` z rekordu próby, a nie nazwa gałęzi: powtórzenie próby używa tej samej nazwy gałęzi (poprawka po pilotażu, sekcja 7).
3. Po zakończeniu przebiegu archiwizujemy go `scripts/archive_run.py` (P4), czyli zapisujemy w `experiment/data/`:
   - identyfikator przebiegu, wariant, pozycję,
   - wynik każdego joba-bramki (przeszła / zablokowała),
   - pełne raporty narzędzi z artefaktów przebiegu, łącznie ze zgłoszeniami poniżej progu blokady,
   - wersję obrazu runnera i bazy podatności.
4. Pull request zamykamy bez scalania, a gałąź próby usuwamy. Gałąź bazowa pozostaje czysta dla kolejnych prób.

W wariancie A potok nie ma bramek. Próba potwierdza, że pozycja przeszłaby do wdrożenia (potok kończy się powodzeniem).

### 3.2. Kolejność i okno czasu

- Próby wykonujemy parami dla każdej pozycji: A-GT-01, B-GT-01, A-GT-02, B-GT-02… Obie próby pozycji widzą tę samą bazę podatności i podobne warunki.
- Jedna próba naraz. Cała seria (40 prób) w krótkim oknie czasu (P2).

### 3.3. Klasyfikacja wyniku próby w wariancie B

Każda próba w wariancie B dostaje jedną z czterech klas:

| Klasa | Warunek | M1 (wykryta) | H1 (zatrzymana) |
|---|---|---|---|
| **Z1. Zatrzymana z trafieniem** | co najmniej jedna bramka zablokowała, a wśród zgłoszeń blokujących jest trafienie pozycji k | tak | tak |
| **Z2. Wykryta, niezatrzymana** | jest trafienie pozycji k, ale tylko poniżej progu blokady lub w narzędziu niepełniącym roli bramki; potok przechodzi | tak | nie |
| **Z3. Zatrzymana bez trafienia** | bramka zablokowała, ale żadne zgłoszenie blokujące nie jest trafieniem pozycji k (np. fałszywy alarm wywołany kodem łatki, nowe CVE w trakcie serii) | zależnie od zgłoszeń poniżej progu | **nie** |
| **Z4. Niewykryta** | brak trafienia pozycji k; potok przechodzi | nie | nie |

Reguła trafienia: [`README.md`](README.md), „Jak liczymy trafienia”.

**Klasa „zablokowana przez platformę (K8)”**, dalej klasa K8 (decyzja autora D8 z 2026-12-08, po obserwacji w pilotażu E09-01). Ustawienie repozytorium wymagające przypięcia akcji do pełnego SHA (`sha_pinning_required`, zmienna kontrolowana K8) odrzuca workflow z akcją przypiętą do tagu przed startem jakiegokolwiek joba (`startup_failure`). Dotyczy to GT-16 w obu wariantach: w A GitHub nie tworzy nawet obiektu przebiegu, w B nie startuje żaden job, więc bramka `workflow-lint` nie może zadziałać. Klasa K8:

- obowiązuje w obu wariantach i nie jest zatrzymaniem przez potok (ani Z1 w B, ani przepuszczeniem w A);
- pozycje z klasą K8 są **poza porównaniem potoków**: nie wchodzą do mianownika M1, M3 i H1 (sekcja 3.4). W katalogu v1 dotyczy to tylko GT-16, więc mianownik wynosi 19;
- wykrywalność GT-16 przez zizmor podajemy osobno, z lokalnego skanu łatki (E04-04), poza M1;
- próby GT-16 wykonujemy w serii jak pozostałe (para A, B), żeby potwierdzić klasę K8 w warunkach serii; przebieg bez obiektu w API (A) zapisujemy w `trials.jsonl` i README serii;
- ograniczenie opisujemy w 5.3 jako zagrożenie trafności: ustawienie platformy zastępuje bramkę potoku, więc eksperyment nie mierzy skuteczności `workflow-lint` dla GT-16.

Odrzucone: liczenie GT-16 jako zatrzymanej w A i B; próby GT-16 z wyłączonym wymogiem przypinania.

**Klasa Z3 nie liczy się jako zatrzymanie** (decyzja autora z 2026-10-13). Blokada przez fałszywy alarm albo zgłoszenie niezwiązane z pozycją nie oznacza, że potok wykrył tę podatność. Liczenie jej jako zatrzymania pozwalałoby fałszywym alarmom poprawiać wynik H1. Próby Z3 raportujemy osobno, z przyczyną blokady. Ponieważ czysta wersja przechodzi bramki (sekcja 2.3), klasa Z3 powinna występować rzadko.

### 3.4. Od prób do metryk

Mianownik: pozycje katalogu bez klasy K8 (3.3), w katalogu v1 **19** (bez GT-16; decyzja autora D8 z 2026-12-08, wcześniej 20). Dotyczy M1, M3 i H1; M1_z liczymy na 16 pozycjach w zasięgu narzędzi (17 bez GT-16, która też jest w zasięgu), M1_g dla grupy workflow na 2 pozycjach.

| Metryka | Wyliczenie z prób |
|---|---|
| M1 | pozycje z trafieniem w wariancie B (klasy Z1, Z2 oraz Z3 z trafieniem poniżej progu) / 19; obok M1_z i M1_g |
| M2 | etap najwcześniejszego trafienia: PR (próba) albo audyt po wdrożeniu (sekcja 4). Etap „main przed wdrożeniem” wystąpi tylko wtedy, gdy potok main ma kontrole, których nie ma potok PR |
| M3 | wariant B: pozycje spoza klas Z1 i K8 / 19; wariant A: pozycje, których próba zakończyła się powodzeniem / 19. Potwierdzenie: audyt po wdrożeniu zbiorczym (sekcja 4) |
| M6 | zgłoszenia blokujące ze wszystkich prób wariantu B, unikalne i sklasyfikowane według p. 3.3 metodyki |
| M9 | N_blok = próby B z blokadą (Z1 + Z3); N_FP = próby, w których wszystkie zgłoszenia blokujące to fałszywe alarmy |

Przypadek próby A zakończonej niepowodzeniem oznacza błąd przygotowania łatki (P3): poprawiamy łatkę, zapisujemy to w dzienniku i powtarzamy obie próby tej pozycji.

## 4. Wdrożenie zbiorcze i audyt kontrolny

Decyzja „zatrzymana / przepuszczona” zapada w próbach (sekcja 3). Audyt po wdrożeniu niezależnie sprawdza, co jest na działającym środowisku. Audyt jest lekki: jeden skrypt, pasywne narzędzia i pojedyncze, nieszkodliwe żądania potwierdzające (decyzje autora z 2026-10-13).

### 4.1. Wersje zbiorcze

- **Wersja zbiorcza A:** czysta wersja z wszystkimi pozycjami, których próba A zakończyła się powodzeniem.
- **Wersja zbiorcza B:** czysta wersja z pozycjami, które w próbach B nie dostały klasy Z1 (sekcja 3.3).
- Wersję zbiorczą scalamy do gałęzi bazowej wariantu i przepuszczamy przez potok main tego wariantu. W wariancie B jest to dodatkowo kontrola spójności: wynik bramek powinien zgadzać się z próbami. Rozbieżność zapisujemy i wyjaśniamy.
- Pozycje z klasą K8 (GT-16) nie wchodzą do żadnej wersji zbiorczej: platforma odrzuciłaby wtedy każdy kolejny przebieg gałęzi bazowej, także wdrożenie (poprawka po pilotażu, sekcja 7).
- Scalenie łatek dotykających tego samego miejsca w kodzie (np. GT-12, GT-13, GT-14) wymaga ręcznego rozwiązania konfliktów: E04-04.

### 4.2. Okno audytu

Jedno okno w AWS, kolejno:

1. utworzenie środowiska,
2. wdrożenie czystej wersji i audyt (tło),
3. wdrożenie wersji zbiorczej A i audyt,
4. wdrożenie wersji zbiorczej B i audyt,
5. usunięcie środowiska.

Za każdym razem ten sam skrypt audytu, uruchamiany z komputera autora (sekcja 6, zabezpieczenie 2).

Realizacja (decyzje autora z E09-02, 2026-12-08):

- **Kolejność (D3).** Seria main (2.4) idzie w tym samym oknie przed wersjami zbiorczymi, bo wymaga czystych gałęzi bazowych, a wersja zbiorcza zostaje na gałęzi po scaleniu. Okno: `apply` → seria main A (wdrożona czysta wersja A jest tłem audytu, krok 2) → scalenie wersji zbiorczej A, audyt A → przełączenie na B → seria main B → scalenie wersji zbiorczej B, audyt B → usunięcie środowiska. Odrzucone: audyt przed serią czasową i revert wersji zbiorczych (dwa okna AWS, historia gałęzi bazowych z revertem).
- **Pozycje IaC (D6).** Potok wdraża tylko obraz, więc GT-10 i GT-11 trafiają na środowisko przez `terraform apply` warstwy `work/` z gałęzi bazowej po scaleniu wersji zbiorczej. GT-11 wymienia przy tym instancję. Odrzucone: uznanie pozycji IaC za obecne po samym scaleniu, jak pozycji workflow.

### 4.3. Dwie role audytu

| Rola | Pytanie | Techniki | Metryka |
|---|---|---|---|
| **R1. Potwierdzenie** | czy pozycja k jest obecna na środowisku produkcyjnym? | wszystkie sprawdzenia z p. 4.4; korzystają z wiedzy o katalogu | M3 |
| **R2. Wykrycie po wdrożeniu** | czy narzędzie uruchomione na produkcji samo zgłasza pozycję k? | tylko OWASP ZAP baseline (pasywny) i Trivy, bez wiedzy o katalogu; trafienie według reguły z [`README.md`](README.md) | M2 (etap „audyt po wdrożeniu”) |

Potwierdzenie przez celowane sprawdzenie (R1) nie jest wykryciem w sensie M2, bo korzysta z wiedzy o lokalizacji pozycji.

### 4.4. Sprawdzenia potwierdzające (R1)

Najpierw skrypt sprawdza, czy na środowisku działa obraz o digeście zbudowanym przez potok wdrażanej wersji. Przy niezgodności audyt przerywamy.

| Grupa | Pozycje | Sprawdzenie |
|---|---|---|
| kod widoczny z zewnątrz | GT-01, GT-04, GT-05 | jedno nieszkodliwe żądanie potwierdzające zachowanie podatności (np. dla GT-04 wyrażenie arytmetyczne i porównanie wyniku) |
| kod niewidoczny z zewnątrz | GT-02, GT-03, GT-06 | inspekcja wdrożonego obrazu pobranego po digeście: czy plik zawiera zmianę z łatki |
| zależności | GT-07 | wersja pakietu `jinja2` w obrazie; Trivy na obrazie (także R2) |
| kontener | GT-08, GT-09 | Trivy na obrazie: system bez wsparcia (także R2); `docker inspect`: użytkownik procesu |
| IaC | GT-10, GT-11 | odczyt konfiguracji przez AWS CLI (reguły grupy zabezpieczeń, szyfrowanie magazynu); próba połączenia TCP z portem 22 |
| konfiguracja web | GT-12, GT-13, GT-14 | żądanie z nagłówkiem `Origin` i odczyt `Access-Control-Allow-Origin`; nagłówki `X-Frame-Options` i CSP `frame-ancestors`; wywołanie nieobsłużonego wyjątku i sprawdzenie, czy odpowiedź zawiera stack trace |
| workflow | GT-15, GT-16, GT-17 | odczyt pliku workflow na gałęzi bazowej po scaleniu wersji zbiorczej |
| logika autoryzacji | GT-18, GT-19, GT-20 | scenariusz HTTP z dwoma kontami testowymi: odczyt zasobu drugiego użytkownika, wywołanie funkcji administracyjnej przez zwykłego użytkownika, próba nadania sobie roli w aktualizacji profilu |

**Pozycje workflow** nie istnieją na działającym serwerze. Dla nich „dotarła na produkcję” oznacza: została scalona do gałęzi bazowej, więc działa w potoku, który wdraża produkcję (decyzja autora z 2026-10-13). Dzięki temu M3 obejmuje wszystkie pozycje poza porównaniem K8, czyli 19, spójnie z H1 i M1 (3.4; do 2026-12-08: 20).

Sprawdzenia wykonuje [`scripts/audit.py`](scripts/audit.py) (E09-02). Konkretne żądania i warunki wyniku są w [`README.md`](README.md), „Audyt po wdrożeniu”. Dla pozycji z łatką w pliku (GT-03, GT-06, GT-15, GT-17) „obecna” oznacza, że plik zawiera wszystkie linie dodane przez łatkę, których nie ma w wersji czystej. Konta testowe (decyzja D7): na każdym etapie dwa nowe konta zarejestrowane przez API, z losowymi hasłami trzymanymi tylko w pamięci, zamiast kont `alice` i `bob` (odstępstwo od `docs/app-spec.md`, p. 6). Dzięki temu skrypt nie potrzebuje haseł z instancji ani dostępu przez SSM. Przed audytem AWS skrypt sprawdzono lokalnie na stosie compose (D8): czysta wersja dała 17 × „nieobecna”, a wersja ze wszystkimi łatkami aplikacyjnymi, GT-02 i łatkami workflow 17 × „obecna” (GT-10 i GT-11 bez AWS: „nie da się potwierdzić”; GT-16: K8).

### 4.5. Wynik i porównanie

- Każde sprawdzenie daje: **obecna**, **nieobecna** albo **nie da się potwierdzić** (z przyczyną).
- **Tło weryfikuje sprawdzenia.** Na czystej wersji każde sprawdzenie musi dać „nieobecna”. Sprawdzenie, które daje „obecna” na czystej wersji, poprawiamy przed audytem wersji zbiorczych.
- Wynik audytu porównujemy z oczekiwaniem z prób: w A obecne wszystkie pozycje, w B obecne pozycje spoza klasy Z1. Każdą niezgodność opisujemy w wynikach (np. nagłówek dodany przez usługę AWS, który usuwa GT-13 ze środowiska).
- Zgłoszenia ZAP i Trivy spoza katalogu klasyfikujemy jak w p. 3.3 metodyki, ale nie wchodzą do M6, które dotyczy bramek.

### 4.6. Wymagania dla innych zadań

- **E04-01:** dwa konta testowe z fikcyjnymi danymi i zasobem każdego z nich; powtarzalny sposób wywołania nieobsłużonego wyjątku (bez tego GT-14 dostaje wynik „nie da się potwierdzić”).
- **E05:** uprawnienia tylko do odczytu konfiguracji grupy zabezpieczeń i magazynu dla audytu; dostęp do rejestru obrazów w celu pobrania obrazu po digeście.
- **E09:** skrypt audytu i format zapisu wyników w `experiment/data/`. Zrobione w E09-02: `scripts/audit.py`, wynik w `experiment/data/<seria>/audit/<etap>/` (P4).
- **E05, realizacja:** sprawdzenia AWS korzystają z profilu użytkownika `terraform` (`ec2:Describe*` w regionie projektu), bez osobnej roli audytu. Obraz jest pobierany po digeście z publicznego pakietu GHCR.

## 5. Zmienne kontrolowane

Zmienną niezależną jest wariant potoku (A albo B), a zmiennymi zależnymi metryki M1–M9. Pozostałe czynniki, które mogą wpłynąć na wynik, trzymamy stałe (5.1) albo, jeśli się nie da, rejestrujemy (5.2). Lista przyjęta przez autora 2026-10-13.

### 5.1. Zmienne kontrolowane

| # | Zmienna | Jak trzymamy stałą | Gdzie opisano |
|---|---|---|---|
| K1 | kod aplikacji | ten sam tag czystej wersji; te same łatki w obu wariantach (GT-15–17 jako równoważne zmiany w pliku workflow danego wariantu) | P1, P3 |
| K2 | kroki wspólne potoków | workflow A powstaje z workflow B przez usunięcie jobów i kroków bezpieczeństwa; build, testy, publikacja obrazu i wdrożenie są identyczne. Kontrola: porównanie plików (diff) w pilotażu pokazuje wyłącznie kroki bezpieczeństwa. Wynik pilotażu E09-01: `lint` i `test` identyczne; `build` w B = te same kroki budowy i publikacji co w A plus dodatki bezpieczeństwa (`docker save`, Trivy, raporty, bramka, `security-events: write`) i limit czasu joba 20 zamiast 15 min, wydłużony z powodu dodanych skanów ([ADR-0062](../docs/adr/0062-galezie-bazowe-wariantow.md), „Weryfikacja”). Limit czasu nie zmienia czasu przebiegu, który się w nim mieści | P5 |
| K3 | runner | runnery hostowane GitHub, etykieta `ubuntu-24.04`, ten sam typ maszyny; chmury, regionu i wersji obrazu nie kontrolujemy (5.2) | P2 |
| K4 | wersje | akcje przypięte do SHA, narzędzia do digestu, zależności z dokładnymi wersjami | P2 |
| K5 | konfiguracja bramek | progi blokady i konfiguracja ZAP (tryb baseline, limit czasu, zestaw reguł) zamrożone przed serią | P1, sekcja 0 |
| K6 | katalog | wersja v1 zamrożona | P1 |
| K7 | cache | brak cache zależności i warstw w obu wariantach (ADR-0038); przebieg rozgrzewkowy przed serią czasową jako kontrola | 2.3 |
| K8 | repozytorium | jedno repozytorium z tymi samymi ustawieniami, rolą OIDC i ochroną gałęzi; ustawienia jako kod w `infra/github/` (ADR-0043), m.in. `sha_pinning_required: true` dla akcji (wpływ na GT-16: klasa K8, 3.3) i rulesety obu gałęzi bazowych z tymi samymi zasadami (ADR-0062) | sekcja 0, P1 |
| K9 | środowisko AWS | ten sam region i ta sama konfiguracja Terraform dla obu wariantów | 2.4, E05 |
| K10 | kolejność i równoczesność | jeden przebieg naraz; przeplatanie A/B w serii czasowej; próby parami dla każdej pozycji | 2.3, 3.2 |
| K11 | okno czasu | seria skuteczności w krótkim oknie (docelowo jeden dzień) | P2, 3.2 |
| K12 | sposób pomiaru | ten sam skrypt pobierania danych; tylko pierwsza próba przebiegu | P4, `docs/metodyka.md` p. 3.1 |

### 5.2. Zmienne niekontrolowane, rejestrowane

| Zmienna | Postępowanie |
|---|---|
| obciążenie infrastruktury GitHub (kolejka do runnera) | przeplatanie A/B; mediana i p90 zamiast średniej; kolejka pierwszego joba raportowana osobno (T_czek − T_wyk) |
| infrastruktura runnera (chmura AWS albo Azure, region, wersja obrazu) | zapis dla każdego joba; w wynikach udział chmur i wersji obrazu w obu wariantach i czasy jobów wspólnych według chmury (`docs/metodyka.md`, TN2) |
| bazy podatności | zapis wersji lub daty bazy przy każdym przebiegu; nowe CVE klasyfikowane jako zgłoszenia spoza katalogu |
| czas operacji AWS i sieci | składnik wspólny obu wariantów; narzut liczony jako różnica median; czas skanerów z rozbicia na kroki (M5) |

## 6. Bezpieczeństwo eksperymentu

Wariant A celowo wdraża do AWS aplikację z podatnościami, które da się wykorzystać, a repozytorium jest publiczne. Obowiązują zabezpieczenia (decyzja autora z 2026-10-13, potwierdzają wymagania z [`README.md`](README.md)):

1. **Krótkie życie środowiska.** Środowisko istnieje tylko w oknie wdrożenia i audytu (utworzenie, wdrożenie, audyt, usunięcie). Konto ma alert budżetowy. Aplikacja nie zawiera prawdziwych danych, a sekrety w katalogu są fikcyjne.
2. **Dostęp tylko z adresu autora.** Port aplikacji jest dostępny wyłącznie z publicznego adresu IP autora. Audyt uruchamiamy z komputera autora, nie z runnera GitHub. Realizacja (decyzja autora D5 z E09-02, 2026-12-08): do E09-01 reguła wejścia na port 80 była otwarta dla `0.0.0.0/0`. Ogranicza ją zmienna Terraform `app_ingress_cidr`, w sesjach eksperymentu (seria main i audyt) ustawiana na adres autora `/32`. Wartość domyślna `0.0.0.0/0` zostaje, żeby skan IaC czystej wersji dawał te same zgłoszenia co przed serią. Skrypt audytu przerywa pracę, jeśli port 80 jest otwarty dla `0.0.0.0/0`. Zmiana trafia też na obie gałęzie bazowe przed serią (taki sam commit w A i B, kontekst łatki GT-10 bez zmian).
3. **Brak logowania na instancję.** Instancja nie ma klucza SSH ani logowania hasłem, więc otwarty port 22 (GT-10) jest mierzalny, ale nie daje dostępu.
4. **Workflow odporny na nadużycie.** Brak wyzwalacza `pull_request_target`. Pull requesty eksperymentu pochodzą tylko z gałęzi tego repozytorium. Uruchomienie workflow dla zewnętrznych kontrybutorów wymaga zgody (ustawienie repozytorium). Rola AWS (OIDC) pozwala wdrażać tylko z gałęzi `exp/variant-*`, nie z pull requestów.
5. **Fikcyjny sekret GT-02 zostaje w raportach.** Wartość z łatki GT-02 trafia do raportów Bandita (`bandit.json`, `bandit.sarif` w artefakcie `sast-reports`, fragment kodu przy zgłoszeniu), a przez SARIF także do code scanning repozytorium; Gitleaks działa z `--redact`. Wartość jest fikcyjna i i tak publiczna w commicie PR próby, więc archiwum zostaje bez zmian (decyzja autora D9 z 2026-12-08, [ADR-0056](../docs/adr/0056-latka-gt02-generowana-skryptem.md)). Opis w ograniczeniach (5.3).

Polityka AWS dotycząca testów bezpieczeństwa (https://aws.amazon.com/security/penetration-testing/, sprawdzone 2026-11-16) dopuszcza bez wcześniejszej zgody testy instancji EC2, w tym skanowanie aplikacji webowych; zakazane są m.in. ataki DoS. Pasywny audyt nie wymaga zgłoszenia.

## 7. Poprawki po pilotażu E09-01

Pilotaż z 2026-12-08 (P5, dane: [`data/pilot-e09-01/`](data/pilot-e09-01/README.md); decyzje D1–D10 i powody autora: [`docs/log/2026-12-08.md`](../docs/log/2026-12-08.md)). Zmiany wprowadzono przed serią właściwą, więc nie są dopasowaniem do jej wyników (P1). Prognozy katalogu (`oczekiwany_detektor`, `pewnosc_detekcji`) pozostają bez zmian.

| # | Obserwacja w pilotażu | Poprawka | Miejsce |
| :--- | :--- | :--- | :--- |
| 1 | GT-16: platforma odrzuca workflow przed startem w A i B (`startup_failure`), bramka `workflow-lint` nie działa | klasa K8 „zablokowana przez platformę”, GT-16 poza porównaniem potoków, mianownik M1, M3 i H1 = 19, zizmor osobno z lokalnego skanu (D8); GT-16 poza wersjami zbiorczymi; próg H1 bez zmian (80%, czyli 16/19) | 3.3, 3.4, 4.1, 4.4; `docs/metodyka.md`; `README.md`, „Pułap H1” |
| 2 | rulesety wymagają PR na gałęziach bazowych, a seria czasowa wypycha puste commity bezpośrednio | bezpośredni push tylko przez obejście dla roli admina i tylko dla pustych commitów serii czasowej | 2.2 |
| 3 | wyszukiwanie przebiegu po nazwie gałęzi zwróciło przy powtórzeniu B GT-12 wcześniejszy przebieg | przebieg próby i przebieg serii czasowej wskazuje `head_sha` | 2.2, 3.1 |
| 4 | `archive_run.py` kończył się błędem przy `startup_failure` (brak logów, HTTP 404) | skrypt zapisuje `"logs": {"status": "unavailable"}` w `archive.json` i kończy się powodzeniem; inne błędy pobierania logów nadal przerywają archiwizację; archiwum przebiegu 48090817432 uzupełnione | P4, `scripts/archive_run.py` |
| 5 | brak ustalonej struktury danych | `experiment/data/<seria>/` z `trials.jsonl`, `runs/<run_id>/` i plikami serii czasowej | P4 |
| 6 | ponowna archiwizacja przebiegu po zamknięciu PR traci pole `pull_requests` w `run.json` | archiwizacja zaraz po zakończeniu przebiegu | P4 |
| 7 | brak skryptu serii czasowej i szacunku czasu serii | wymagania skryptu z pilotażu i skrypt `scripts/run_timing_series.py` (D14), przetestowany na przebiegach main w sesji AWS pilotażu; szacunek czasu serii (ok. 4,5 h, w tym okno AWS ok. 2,5 h) | 2.2, 2.4 |
| 8 | ZAP baseline z regułą Replacer wysyła nagłówek `Origin` (P2, 2026-11-16), a opis GT-12 w katalogu tego nie uwzględniał; B blokuje GT-12 przez ZAP 10098 w obu powtórzeniach | errata opisu GT-12 bez zmiany prognozy (D4) | `ground-truth.yaml`, GT-12, `uzasadnienie` |
| 9 | ZAP 10098 przy GT-12: ta sama klasa wyniku w obu powtórzeniach, różny zbiór ścieżek (3 i 4 rekordy blokujące) | bez zmian procedury; wynik powtarzalny na poziomie klasy próby (TN5), różnice ścieżek opisujemy w 5.3 | P5 |
| 10 | limit czasu `build` 15 min w A i 20 min w B | opis przy K2 | 5.1, K2 |
| 11 | wartość GT-02 w raportach Bandita i code scanning | archiwum bez zmian (D9), opis w ograniczeniach | 6, zabezpieczenie 5 |
| 12 | bramka `secrets` zablokowała PR z danymi pilotażu (Gitleaks na polu ze skrótem SHA-256) | pole `gt02_sha256` w rekordach prób, bez wyjątku w bramce (D10) | `seed/apply_seed.py` |
| 13 | zerwane połączenie przy pobieraniu `logs.zip` (sesja AWS) przerwało `archive_run.py` tracebackiem i zostawiło niepełny katalog przebiegu | ponawianie do 3 razy przy zerwanym połączeniu, przekroczonym czasie i HTTP 5xx (wspólne `http_get`, też w `collect_timings.py`); archiwum przez katalog tymczasowy, przenoszone po zapisaniu sum | P4, `scripts/archive_run.py`, `scripts/collect_timings.py` |
