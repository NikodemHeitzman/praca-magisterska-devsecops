# Podrozdział 2.2: lista cytowań do sprawdzenia w źródłach

Lista do zadania E10-02. Każda pozycja to jedno cytowanie ze stroną albo sekcją w tekście 2.2 (dokument pracy w Claude Docs). Agent (Claude Code) 2026-12-09 porównał cytowania NIST i OWASP z tekstem PDF pobranym z oficjalnych adresów. Pozycje z incydentami nie są sprawdzone w źródłach.

**Stan z 2026-12-09:**
- **NIST-SP800-204D** (`zweryfikowane: tak`): PDF https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204D.pdf, strona PDF = strona dokumentu + 9. Agent sprawdził każde miejsce w tekście PDF i poprawił strony w dokumencie (pozycje ⚠).
- **OWASP-Top10-CICD** (`zweryfikowane: opracowanie`): PDF z repozytorium OWASP, link ze strony projektu: https://github.com/OWASP/www-project-top-10-ci-cd-security-risks/raw/3204d6d181e2a5517ffdcbe208fb536b9cc6c50b/assets/OWASP_Top_10_CICD_Risks.pdf, strona PDF = strona dokumentu + 1 (sprawdzone na stopkach). Agent sprawdził miejsca w tekście PDF. Według zasady 3 w `Zrodla/_Rdzen.md` zdania ze stroną sprawdza autor, dlatego wiersze `TODO: autor sprawdza w źródle…` zostały w dokumencie. Ich usunięcie wymaga decyzji autora (jak przy E10-01).
- **SLSA-1.2** (`zweryfikowane: opracowanie`): teza ogólna, lokalizator `threats`, sprawdzona z `docs/notes/slsa.md`, nie z tekstem specyfikacji.
- **Incydent-\*** (`zweryfikowane: nie`): opisy według `docs/notes/incydenty.md`, przyjętych przez autora 2026-10-20 i 2026-10-28. Źródeł agent w tej sesji nie otwierał. Każdy akapit w 2.2.5 ma `TODO: zweryfikować po lekturze`.

**Uwaga do pozycji oznaczonych ⚠:** agent znalazł rozbieżność i poprawił tekst w dokumencie (zapis wprost, nie sugestia).

## 2.2.1. Model potoku CI/CD

- [x] **[@NIST-SP800-204D, rozdz. 4, s. 13]** Potok jako ciąg etapów od repozytoriów kodu przez build, pakowanie i testy do wdrożenia. PDF s. 22, pierwszy akapit rozdz. 4 („series of stages”). Tamże definicja artefaktu (kod źródłowy, buildy, pakiety).
- [x] ⚠ **[@NIST-SP800-204D, pkt 2.4, s. 5–6]** (wcześniej bez strony) Kroki wykonywane przez aktorów, którzy przetwarzają artefakty w nowe artefakty. PDF s. 14, sekcja 2.4. Aktor nieludzki (orkiestrator buildu): przypis 1, PDF s. 15.
- [x] ⚠ **[@NIST-SP800-204D, pkt 4.2, tab. 1, s. 14]** (wcześniej „rozdz. 4, tab. 1, s. 13–14”) Rodzaje repozytoriów: SCM, menedżer artefaktów, repozytorium buildów, repozytorium pakietów. PDF s. 23, tabela 1.
- [x] ⚠ **[@OWASP-Top10-CICD, s. 5]** Systemy potoku: SCM, CI, repozytorium artefaktów. PDF s. 6, definicja CICD-SEC-1 („SCM, CI, Artifact repository, etc.”): to przykłady, nie podział. Decyzja autora (2026-12-14): zdanie poprawione („przy definicji pierwszego ryzyka i tylko jako przykłady”), przeniesione do akapitu o repozytoriach NIST, `TODO` usunięte (sugestia w dokumencie).
- [x] **[@NIST-SP800-204D, pkt 4.1, s. 13]** Dwa cele bezpieczeństwa potoku. PDF s. 22, sekcja 4.1. Zdanie „Integralność nie oznacza braku podatności” to komentarz autora pracy (z opracowania), a nie teza dokumentu.
- [x] **[@NIST-SP800-204D, pkt 4.2, s. 14]** Uwierzytelnianie i autoryzacja podmiotów, podpisy, zaufanie przy każdym przejściu i kroku buildu. PDF s. 23, cztery punkty pod nagłówkiem 4.2.

## 2.2.2. Potok jako cel ataku

- [x] ⚠ **[@NIST-SP800-204D, pkt 2.2, s. 4–5]** (wcześniej bez strony) Legalne kanały, szybkie rozprzestrzenianie, Solorigate, usunięcie niejawnego zaufania. PDF s. 13–14, sekcja 2.2.
- [x] ⚠ **[@NIST-SP800-204D, pkt 2.4.2, s. 6–7]** (wcześniej bez strony) Trzy fazy ataku. PDF s. 15–16.
- [x] ⚠ **[@NIST-SP800-204D, pkt 3.1.2 i 3.1.4, s. 8–9]** (wcześniej „pkt 3.1”) Aktorzy zagrożeń: zewnętrzni, wewnętrzni, nieumyślni (np. złe zarządzanie sekretami), PDF s. 17. Cele ataku, PDF s. 18. „Internal operations” przetłumaczono jako „operacje wewnętrzne” (wcześniej „procesy wewnętrzne”).
- [x] ⚠ **[@NIST-SP800-204D, pkt 3.1.5, s. 10]** PDF s. 19. W dokumencie jest „Stealing secrets by submitting merge requests” oraz akapit o złośliwym kodzie z forka przyjętym bez przeglądu. Poprzednie sformułowanie („z forka do źle skonfigurowanego repozytorium”) łączyło dwa wątki, więc zdanie przepisano. Decyzja autora (2026-12-14): kradzież sekretów NIST wiąże ze złą konfiguracją repozytorium („improperly configured the repository”, PDF s. 19); dopisano to zastrzeżenie i odesłanie do rozdz. 4 (sugestia w dokumencie).
- [x] **[@OWASP-Top10-CICD, s. 1]** Ataki na CI/CD (SolarWinds, Codecov), obrońcy „still early on”. PDF s. 2.
- [x] ⚠ **[@OWASP-Top10-CICD, s. 2]** Dokument ma pomóc obrońcom wskazać obszary, na których powinni się skupić. PDF s. 3. Teza „nie standard, brak wymagań i procedury oceny” to wniosek autora pracy, nie zdanie dokumentu. Przepisano tak, żeby było to widać. Decyzja autora (2026-12-14): dopisano, że każde ryzyko ma zalecenia (sekcja Recommendations, PDF s. 4), z cytowaniem s. 3; wniosek „model zagrożeń, a nie standard” przypisany pracy.
- [x] ⚠ **[@OWASP-Top10-CICD, s. 3–4]** Numeracja. Dokument **nie mówi wprost**, że numeracja nie jest rankingiem. Na s. 3–4 (PDF 4–5) nie ma żadnego stwierdzenia o kolejności. Zdanie zmieniono na „Dokument nie twierdzi, że numeracja… jest rankingiem”. Decyzja autora (2026-12-14): sformułowanie pozytywne „Dokument nie wyjaśnia, czy kolejność ryzyk odzwierciedla ich częstość lub wagę”.
- [x] **[@OWASP-Top10-CICD, s. 3]** Metoda: analiza „hundreds of CI/CD environments”, rozmowy z ekspertami, publikacje. PDF s. 4.
- Decyzja autora (2026-12-14): `TODO: autor sprawdza w źródle, PDF s. 2–5` usunięte po sprawdzeniu przez agenta (sugestia w dokumencie).

## 2.2.3. Wektory ataku (rysunek 2.1)

- [x] **[@SLSA-1.2, threats]** Zagrożenia źródła, budowania i użycia artefaktu, osobno zagrożenia zależności. Według `docs/notes/slsa.md`, sekcja „Zagrożenia”.
- Rysunek 2.1: przypisanie incydentów do etapów według tabeli w `docs/notes/incydenty.md`, sekcja 1.

## 2.2.4. Tabela 2.2

Strony początku ryzyk potwierdza spis treści na PDF s. 5: 5, 8, 11, 14, 21, 24, 27, 30, 33, 35.

- [x] **[s. 3]** Układ każdego ryzyka (definicja, opis, skutki, rekomendacje, odniesienia). PDF s. 4.
- [x] **CICD-SEC-1** Przykład AWS Lambda: PDF s. 7 (dok. s. 6).
- [x] **CICD-SEC-2** „compromising nearly any user account…”: PDF s. 10 (dok. s. 9).
- [x] **CICD-SEC-4** D-PPE i I-PPE: PDF s. 15–16. Przykład D-PPE w GitHub Actions z kluczami AWS: PDF s. 17 (dok. s. 16).
- [x] **CICD-SEC-5** Codecov w odniesieniach: PDF s. 24 (dok. s. 23).
- [x] **CICD-SEC-7** SaaS nie zwalnia z konfiguracji: PDF s. 29 (dok. s. 28). SolarWinds w odniesieniach: PDF s. 30 (dok. s. 29).
- [x] **CICD-SEC-8** Kod firmy trzeciej w buildzie „with full access”: PDF s. 32 (dok. s. 31).
- [x] **CICD-SEC-9** SolarWinds i Codecov w odniesieniach: PDF s. 35 (dok. s. 34).
- [x] ⚠ **CICD-SEC-10** Sekcja „References” jest (PDF s. 37), ale zamiast incydentów mówi, że logowanie dotyczy każdego incydentu. Wcześniej w tabeli stało „dokument nie podaje dla niego odniesień”. Poprawiono na „nie wskazuje konkretnych incydentów, bo dotyczy ono każdego z nich”.
- [x] **[s. 14–15]** Ścisła definicja PPE (zmiana pliku konfiguracji albo plików, z których korzysta potok). PDF s. 15–16.

**Do decyzji autora:** odniesienia Top 10 dają realne przykłady dla dwóch ryzyk, które w tabeli 2.2 mają tylko przykład opisowy. Dla CICD-SEC-1 jest to obejście wymaganych przeglądów przez GitHub Actions (PDF s. 8). Dla CICD-SEC-2 jest to incydent Gentoo na GitHubie z 2018 r. (PDF s. 11). Można je dopisać do tabeli, cytując Top 10, bez nowych notatek źródeł.

**Decyzja autora (2026-12-14):** oba przykłady dopisane do tabeli jako sugestie (SEC-1: obejście wymaganych przeglądów przez GitHub Actions, dok. s. 7; SEC-2: Gentoo Linux 2018, dok. s. 10). Agent ponownie sprawdził tabelę z PDF s. 6–37; oba `TODO` w 2.2.4 (pod tabelą i w akapicie o granicy PPE) usunięte (sugestie w dokumencie).

**Decyzja autora (2026-12-14):** oba przykłady dopisane do tabeli jako sugestie (SEC-1: obejście wymaganych przeglądów przez GitHub Actions, dok. s. 7; SEC-2: Gentoo Linux 2018, dok. s. 10). Agent ponownie sprawdził tabelę z PDF s. 6–37; oba `TODO` w 2.2.4 (pod tabelą i w akapicie o granicy PPE) usunięte (sugestie w dokumencie).

## 2.2.5. Incydenty

Sprawdzone przez agenta ze źródłami 2026-12-14 (pobranie stron, NVD przez API 2.0). Decyzja autora: `TODO: zweryfikować po lekturze` usunięte (sugestie w dokumencie), pole `zweryfikowane: nie` w notatkach zostaje.

- [x] **[@Incydent-SolarWinds]** 8-K z 14.12.2020: aktualizacje Orion 03–06.2020, kompromitacja systemu budowania, brak w repozytorium kodu. Uwaga: 8-K pisze o „vulnerability inserted”, „złośliwy kod” to parafraza; ustalenia wstępne („to date”).
- [x] **[@Incydent-Codecov]** Komunikat z 15.04.2021 (aktualizacja 29.04.2021): 31.01.2021, zmienne środowiskowe na serwer zewnętrzny, błąd w procesie tworzenia obrazu Dockera, zgłoszenie klienta 1.04.2021 po niezgodności `shasum`.
- [x] ⚠ **[@Incydent-xz-utils]** List Freunda z 29.03.2024: liblzma 5.6.0 i 5.6.1, CVE-2024-3094. **Poprawka:** tylko część backdoora (włączenie przy budowaniu) była wyłącznie w tarballach; reszta w zaciemnionych plikach testowych w git. **Usunięto** „CVSS 10,0” (jest tylko w NVD; decyzja autora). „Współopiekun” zastąpiony zdaniem z [@Collin2025] (tarballe utworzył i podpisał Jia Tan z dostępem do zasobów na GitHubie).
- [x] ⚠ **[@Incydent-tj-actions]** GHSA: przestawione tagi, sekrety z pamięci Runner Worker w logach (base64), logi publiczne. **Nowe cytowania:** przypięcie do SHA → [@Bar2025] (z zastrzeżeniem „chyba że w czasie ataku przepięto je na złośliwy commit”); akcje reviewdog „regardless of version or pinning method” → [@NIST-NVD-CVE-2025-30154].
- [x] ⚠ **[@Incydent-Trivy]** GHSA-69fq-xp46-6x23: 19.03.2026, v0.69.4, 76 z 77 tagów `trivy-action`, 7 tagów `setup-trivy`, zrzut pamięci runnera i kradzież poświadczeń. **Poprawki:** „przejęte poświadczenia” bez „opiekunów” (porada nie mówi czyje); przyczyna jako możliwość („rotacja nie była atomowa”, porada: „could have”).
- Nowe notatki źródeł w vaulcie (decyzja autora): `Bar2025`, `NIST-NVD-CVE-2025-30154`, `Collin2025`, wszystkie `zweryfikowane: nie`.

## 2.2.6. Wnioski

Bez cytowań. Przypisanie GT do ryzyk według `docs/notes/owasp-devsecops.md`, sekcja 3, i `experiment/ground-truth.yaml`: GT-17 (CICD-SEC-4), GT-15 (CICD-SEC-5), GT-02 (CICD-SEC-6), GT-16 (CICD-SEC-8).
