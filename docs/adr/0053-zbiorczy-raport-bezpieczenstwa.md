# 0053. Zbiorczy raport bezpieczeństwa: `findings.json` ze statusem bramki i podsumowanie w Job Summary

- **Status:** przyjęty
- **Data:** 2026-11-30
- **Decydujący:** autor pracy, po rekomendacjach agenta
- **Powiązane:** [0042](0042-projekt-potoku-wariantu-b.md) (D5, D6, D8), [0043](0043-utwardzenie-workflowow.md) (H8: `workflow-lint`), [0044](0044-skanowanie-sekretow.md), [0045](0045-sast-semgrep-i-bandit.md) (T5, T8), [0046](0046-sca-pip-audit-i-dependabot.md), [0047](0047-skanowanie-iac-checkov-trivy-hadolint.md), [0048](0048-skanowanie-obrazu-trivy.md), [0051](0051-dast-zap-baseline.md), [0052](0052-polityka-wyjatkow-bramek.md), [`docs/projekt-potoku.md`](../projekt-potoku.md), [`experiment/PROTOCOL.md`](../../experiment/PROTOCOL.md) (p. 3.3–3.4), [`experiment/README.md`](../../experiment/README.md) (reguła trafienia), zadanie E07-12, [dziennik 2026-11-30](../log/2026-11-30.md)

## Kontekst

Każda bramka wariantu B zapisuje pełny raport narzędzia w artefakcie przebiegu („JSON for M1”), a osobny skrypt stosuje próg. Bramki zostawiają jednak tylko kod wyjścia i tabelę w Job Summary, a decyzji dla poszczególnych zgłoszeń nie zapisują w żadnym pliku. Seria skuteczności potrzebuje przy każdym zgłoszeniu informacji, czy zablokowało przebieg, czy przeszło przez wyjątek, czy było poniżej progu. Na tym opiera się klasyfikacja prób Z1–Z4 (`PROTOCOL.md`, p. 3.3) i metryki M1, M6 i M9 (p. 3.4).

Zadanie E07-12 wymaga jednego pliku `findings.json` na przebieg (pola: narzędzie, reguła, plik, linia, ważność, CWE) i czytelnego podsumowania w Job Summary. Katalog zadań podaje jako rezultat `experiment/aggregate_findings.py`.

Rozpoznanie z 2026-11-30 objęło raporty 11 narzędzi z 9 przebiegów: czystą wersję (push na `main`, 46509537694) i testy negatywne GT-02, GT-07, GT-08, GT-09–11, GT-12/13, SAST, wygasły wyjątek oraz GT-15–17 z `workflow-lint`. Wyniki:

- pola z kryterium da się wyciągnąć z każdego raportu, ale w różnej postaci. pip-audit, Trivy image i ZAP nie wskazują pliku ani linii (zamiast nich jest pakiet, obraz albo ścieżka URL),
- CWE podają 4 z 11 narzędzi (Semgrep, Bandit, Trivy image, ZAP), każde w innym formacie,
- skale ważności są różne. Semgrep ma skalę mieszaną (E07-04), Bandit i ZAP dodają pewność, a Checkov, pip-audit, Gitleaks i actionlint nie podają ważności,
- pip-audit 2.10.1 podaje każdą podatność dwa razy (E07-05). Trivy image w czystej wersji daje 254 wpisy na parę (CVE, pakiet), a bramka liczy je jako 16 jednostek (CVE, pakiet źródłowy),
- zizmor i actionlint, jedyne detektory GT-15–17, działają w osobnym workflow `workflow-lint.yml` (ADR-0043, H8),
- M4 liczy czas do zakończenia ostatniego joba przebiegu (`docs/metodyka.md`, p. 3.2), więc każdy job w `devsecops-ci` wlicza się do czasu wariantu B,
- raport Gitleaks ma pola `Secret` i `Match` (zredagowane przez `--redact`), a także autora i e-mail commita.

## Czynniki decyzyjne

- wierność danych: status zgłoszenia ma być tą samą decyzją, którą podjęła bramka,
- pełne dane do M1 i klasy Z2 (trafienia poniżej progu), bez zawyżania liczby zgłoszeń duplikatami,
- uczciwy pomiar czasu wariantu B (M4, M5),
- odróżnienie braku danych od braku zgłoszeń,
- koszt i zakres zmiany: bramki i rulesety są już przetestowane, a wariant B ma zostać zamrożony w E07-13.

## Rozważane opcje

| Pytanie | Rozważane opcje |
|---|---|
| R1. Skąd status zgłoszenia | import funkcji bramek i `gate_exceptions`; plik decyzji zapisywany przez każdą bramkę; progi powielone w agregatorze; bez statusu (ręcznie z logów) |
| R2. Gdzie działa agregacja | job `report` w `devsecops-ci`, wliczany do M4; ten sam job wyłączony z M4 regułą w `collect_timings.py`; osobny workflow `workflow_run` |
| R3. zizmor i actionlint | tryb lokalny skryptu teraz, przeniesienie `workflow-lint` w E07-13 (H8); przeniesienie teraz; pominięcie |
| R4. Brak raportu narzędzia | wpis `missing` i ostrzeżenie, job przechodzi; job kończy się błędem; narzędzie pominięte |
| R5. Szczegółowość rekordu | każde zgłoszenie bez duplikatów, z kluczem bramki; jednostka bramki; tylko zgłoszenia ponad progiem |
| R6. Ważność | wartość narzędzia i wspólna skala; tylko wartość narzędzia; tylko wspólna skala |
| R7. CWE | tylko z raportu; uzupełnianie z własnej tabeli reguła → CWE; bez pola |
| R8. Miejsce skryptu | `experiment/scripts/`; `experiment/` jak w katalogu; `.github/scripts/` |

## Decyzja

Opcje i rekomendacje przygotował agent. Autor wybrał opcje i wskazał powody z listy w wywiadzie z 2026-11-30. Poniżej są tylko powody autora. We wszystkich pytaniach autor wybrał rekomendację agenta.

| # | Decyzja | Powody autora |
|---|---|---|
| R1 | Agregator importuje skrypty bramek z `.github/scripts` i bierze z nich próg każdego zgłoszenia (`semgrep_findings`, `bandit_findings`, `checkov_findings`, `trivy_findings`, `hadolint_findings`, stałe progów Trivy image i ZAP, `sca_gate.findings`). Wyjątki czyta `gate_exceptions.load` i dopasowuje je tą samą regułą co bramka | jedno źródło progów, bramki bez zmian, mniejszy koszt |
| R2 | Job `report` w `devsecops-ci.yml` (`needs` na joby z raportami, `if: !cancelled()`), niewymagany check, wliczany do M4 jak każdy job wariantu B | funkcja potoku (podsumowanie dla programisty), uczciwy pomiar, prostota |
| R3 | W CI raport obejmuje `devsecops-ci`. Ten sam skrypt ma tryb lokalny (`--with-workflow-lint`) na pobranych artefaktach obu workflow i w nim dołącza zizmor i actionlint do `findings.json` serii. `workflow-lint` przechodzi do workflow B w E07-13 (H8) | zgodne z H8, mniejszy PR, jeden skrypt |
| R4 | Brak raportu: narzędzie dostaje status `missing` (albo `unusable`, gdy raportu nie da się odczytać), bez liczników, z ostrzeżeniem i wierszem w Job Summary; job przechodzi | raport to nie bramka, brak danych to nie zero zgłoszeń, mniej fałszywych czerwonych |
| R5 | Rekord dla każdego zgłoszenia z raportu po usunięciu duplikatów: Trivy image na parę (CVE, pakiet), ZAP na parę (alertRef, ścieżka URL). Każdy rekord ma `gate_key`, czyli jednostkę liczoną przez bramkę | klasa Z2, pełne dane do M1, bez zawyżania, grupowanie M6 jak w bramce |
| R6 | Ważność narzędzia (`severity_native`, osobno `confidence`) i wspólna skala `critical/high/medium/low/info/unknown` według jawnej tabeli `SEVERITY` w skrypcie. Brak ważności to `unknown` | porównywalność, bez utraty danych, jawna tabela, uczciwy brak |
| R7 | CWE tylko z raportu narzędzia, jako lista `CWE-<n>`; pusta, gdy narzędzie go nie podaje | bez własnego mapowania, trafienie i tak oceniane ręcznie (README), wierność źródłu, mniejszy koszt |
| R8 | `experiment/scripts/aggregate_findings.py`, testy w `experiment/scripts/tests/`. To odchylenie od ścieżki z katalogu zadań | spójność z innymi skryptami eksperymentu, wspólne testy, rola skryptu (narzędzie eksperymentu, nie bramka), małe odchylenie |

**Decyzje agenta (implementacja):**

- **Statusy:** `blocking` (ponad progiem, bez aktywnego wyjątku), `excepted` (aktywny wyjątek) i `below_threshold`. Zgłoszenie z wygasłym wyjątkiem ma status `blocking`, a `exception.state` = `expired` (ADR-0052, W2).
- **Bramki inline:** Gitleaks i actionlint blokują każde zgłoszenie. zizmor blokuje powyżej poziomu informacyjnego. Wpis zignorowany przez `.github/zizmor.yml` ma status `excepted`.
- **Tabela `SEVERITY`:**
  - Semgrep: `ERROR` → high, `WARNING` → medium, `INFO` → info, nowa skala bez zmian (mapowanie starej skali: TODO: zweryfikować w dokumentacji Semgrepa),
  - hadolint: `error` → high, `warning` → medium, `info` → low, `style` → info,
  - Bandit: według `issue_severity`,
  - ZAP: według ryzyka,
  - Trivy i zizmor: według własnej skali.
- **Nie kopiowane pola:** wartości sekretów (`Secret`, `Match` z Gitleaks, `Match` i `Code` sekretów Trivy) ani autor i e-mail commita.
- **Nagłówek `findings.json`:**
  - identyfikator przebiegu, SHA, zdarzenie i ref,
  - suma SHA-256 pliku wyjątków, data, według której stosowano wyjątki, oraz liczba aktywnych i wygasłych wpisów,
  - metadane bazy Trivy i zestawu Semgrepa,
  - wersje narzędzi, jeśli raport je podaje.
- **Opcja `--today`** dla analizy po czasie, bo wyjątki wygasają według daty (ADR-0052). W trybie lokalnym trzeba podać plik wyjątków z commitu przebiegu.
- **Plik wyjątków, którego nie da się użyć,** kończy skrypt kodem 2, bo żadnemu statusowi nie można wtedy ufać. To jedyny przypadek, w którym job `report` się nie udaje.
- **Środowisko:** skrypt działa w `PYTHON_IMAGE` z PyYAML z `.github/tools/report.txt` (ta sama wersja i data kompilacji co `dast.txt`), a raport trafia do artefaktu `findings-report` z retencją 90 dni.
- **Test zgodności z bramkami:** dla każdego fixture'u test uruchamia prawdziwy skrypt bramki i sprawdza, że kod wyjścia bramki i liczba jej błędów zgadzają się z liczbą rekordów albo kluczy `blocking`.

## Konsekwencje

- (+) **Test lokalny** (2026-11-30): 36 testów `unittest` przechodzi lokalnie (Python 3.14.8) i w `python:3.14-slim` po digeście z workflow. W tym 22 testy skryptu na przyciętych raportach z prawdziwych przebiegów (`experiment/scripts/tests/fixtures/findings/`) i 5 testów zgodności z bramkami `sast`, `sca`, `iac`, `build` i `dast`. Wyniki na fixture'ach:
  - **Czysta wersja:** 287 rekordów, 0 blokujących. Semgrep 2 i Bandit 1 z wyjątkami. Checkov 15 i Trivy config 8 z wyjątkami. Trivy image 254 rekordy: 29 z wyjątkami (16 kluczy bramki), 225 poniżej progu. ZAP 7: 4 z wyjątkami, 3 poniżej progu.
  - **GT-02:** 1 rekord Gitleaks blokujący, bez wartości sekretu.
  - **GT-07:** 5 podatności `jinja2` z 10 wpisów raportu.
  - **GT-08:** 49 kluczy blokujących i 65 ponad progiem, zgodnie z E07-07.
  - **GT-09–11:** 6 zgłoszeń Checkova i Trivy config.
  - **GT-12/13:** ZAP 8 kluczy blokujących i Semgrep `wildcard-cors`.
  - **Wygasły wpis B108:** status `blocking` z `exception.state` = `expired`.
  - **GT-15–17** (tryb lokalny): zizmor `unpinned-uses` w `.github/workflows/neg-unpinned.yml`, linia 12.
- (+) **Test w CI** (2026-11-30):
  - **PR #47** (`devsecops-ci` 46515255281, `376d1e8`): wszystkie checki zielone. Job `report` przechodzi z 285 rekordami i 0 blokującymi; wszystkie 9 narzędzi `ok`. Plik wyjątków ma 45 aktywnych wpisów i 0 wygasłych. ZAP dał tym razem 5 rekordów (3 z wyjątkami, 2 poniżej progu): `10202` na `/login` nie wystąpił, jak w PR #41 (zmienność ZAP, ADR-0051).
  - **Szkic PR #48** (46515293349, łatki GT-12 i GT-13 z PR #42): `sast` i `dast` blokują. `report` przechodzi i podaje 11 kluczy blokujących: Semgrep `wildcard-cors` oraz ZAP `10098` (5 ścieżek), `10020-1` (3) i `10055-13` (2). To dokładnie 1 błąd bramki `sast` i 10 błędów bramki `dast` w logach tego przebiegu. `10098` wystąpił tu na 5 ścieżkach, a w PR #42 na 3 (zmienność ZAP).
  - **Czas joba `report`:** 19 s w PR #47 i 14 s w PR #48. Job startuje po `dast`, więc w obu przebiegach PR przesunął koniec przebiegu o 21 s i 16 s (pojedyncze przebiegi, nie pomiar).
  - Artefakt `findings-report` (`findings.json`) jest w obu przebiegach.
- (+) **Zgodność z bramkami jest sprawdzana testem.** Zmiana progu w bramce zmienia status w raporcie, a rozjazd w regule dopasowania wyjątków wychodzi w teście.
- (+) **Tabela GT-12/13 w Job Summary uzupełnia notatkę E07-10.** Bramka `dast` w PR #42 blokuje 8 par (alert, ścieżka), a nie 6. Obok `10098` i `10020-1` blokuje też `10055-13` na `/` i `/login`, bo wyjątek tego alertu dotyczy tylko `/docs`. Potwierdza to uruchomienie `dast_gate.py` na raporcie z PR #42 w teście zgodności.
- (+) Brak raportu jest widoczny w danych i w Job Summary jako brak danych, a nie jako zero zgłoszeń.
- (−) **Job `report` wydłuża czas wariantu B na PR** o czas własnego wykonania (R2), bo startuje dopiero po `dast`. W pojedynczych przebiegach PR #47 i #48 było to 21 s i 16 s. Na pushu biegnie równolegle z `attest` i `verify`. Rzeczywisty narzut zmierzy seria (M4, M5).
- (−) Reguły dopasowania wyjątków są w agregatorze drugi raz, bo bramki stosują je w `main()`, a nie w funkcji do importu. Zgodność pilnuje test, nie kod.
- (−) Dla Trivy config bez numeru linii (np. `DS-0002` w Dockerfile) i dla hadolint bramka wpisuje linię 1, a agregator przejmuje tę wartość (R1). Linia 1 może więc znaczyć „brak linii”.
- (−) W CI `findings.json` nie obejmuje grupy workflow (GT-15–17) do czasu przeniesienia `workflow-lint` (R3). Do serii trzeba pobrać artefakty obu workflow i uruchomić tryb lokalny. Rozwiązane w E07-13 (2026-12-01): `workflow-lint` jest jobem `devsecops-ci`, a `report` uruchamia skrypt z `--with-workflow-lint`.
- (−) Trafienie pozycji katalogu nadal ocenia się ręcznie (reguła z `experiment/README.md`). Plik daje kandydatów i status bramki, ale nie klasę Z1–Z4.
- Dalej:
  - E07-13: przeniesienie `workflow-lint` do `devsecops-ci` (H8) i usunięcie trybu lokalnego z instrukcji serii, skrypt i schemat `findings/1` w manifeście wersji,
  - E09: struktura `experiment/data/` (PROTOCOL P4) z `findings.json` każdej próby.

## Źródła

- Materiał wewnętrzny: `experiment/PROTOCOL.md` (p. 3.3, 3.4, P4), `docs/metodyka.md` (M1, M4, M6, M9), `experiment/README.md` (reguła trafienia), notatki zadań E07-04…E07-11.
- Dokumentacja techniczna, dostęp 2026-11-30: formaty raportów sprawdzone na artefaktach przebiegów (Gitleaks 8.30.1, Semgrep 1.185.0, Bandit 1.9.4, pip-audit 2.10.1, Checkov 3.4.5, Trivy 0.76.2, hadolint 2.15.1, ZAP 2.17.0, zizmor 1.32.0, actionlint 1.7.12); znaczenie starej skali Semgrepa: TODO: zweryfikować.
