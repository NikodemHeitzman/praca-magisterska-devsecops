<!-- Plik generowany przez experiment/scripts/analyze_effectiveness.py. Nie edytuj ręcznie. -->
# Skuteczność: M1, M2, M3, M9 i H1

Seria `eff-v1`: 20 pozycji katalogu, każda w osobnej próbie w A i w B. Porównanie obejmuje 19 pozycji, bo GT-16 odrzuciła platforma GitHub w obu wariantach (klasa K8). Definicje: `docs/metodyka.md`, p. 3.2. Reguły: p. 4.3.

| Metryka | A | B |
| :--- | ---: | ---: |
| M1, wykrywalność na wszystkich pozycjach porównania | 0/19 (0%) | 15/19 (78,9%) |
| M1_z, wykrywalność w zasięgu narzędzi | 0/16 (0%) | 15/16 (93,8%) |
| M3, dotarło na produkcję | 19/19 (100%) | 4/19 (21,1%) |
| M9, zablokowane próby (N_blok) | 0 | 15 |
| M9, w tym tylko przez fałszywe alarmy (N_FP) | 0 | 0 |

M1 w A wynosi 0 z konstrukcji, bo potok A nie ma skanerów. M9 zależy od klasyfikacji zgłoszeń, której ponowna, ślepa ocena (TN4) jest jeszcze do wykonania, najwcześniej 2027-01-02.

**H1: odrzucona.** Wariant B zatrzymał 15/19 (78,9%) pozycji, a reguła wymaga co najmniej 16/19 (80%). Niezatrzymane pozycje w zasięgu narzędzi: GT-05. Niezatrzymane pozycje poza zasięgiem narzędzi: GT-18, GT-19, GT-20.

**Bez reguł własnych Semgrepa** (opisowo): 13/19 (68,4%). Reguły własne decydują o pozycjach GT-06, GT-14.

## Wynik pozycja po pozycji

| Pozycja | Podatność | Grupa | Próba A | Klasa B | Narzędzia z trafieniem (B) | Na produkcji A | Na produkcji B |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| GT-01 | SQL injection w wyszukiwaniu | kod | przepuszczona | Z1 | Semgrep; Bandit | tak | nie |
| GT-02 | Zakodowany klucz podpisywania tokenów JWT | kod | przepuszczona | Z1 | Gitleaks; Bandit | tak | nie |
| GT-03 | Hashowanie haseł funkcją MD5 | kod | przepuszczona | Z1 | Semgrep; Bandit | tak | nie |
| GT-04 | eval() na danych użytkownika | kod | przepuszczona | Z1 | Semgrep; Bandit | tak | nie |
| GT-05 | Path traversal przy pobieraniu pliku | kod | przepuszczona | Z4 | – | tak | tak |
| GT-06 | Log injection w logowaniu nieudanego logowania | kod | przepuszczona | Z1 | Semgrep | tak | nie |
| GT-07 | Jinja2 w wersji ze znanymi podatnościami | zależności | przepuszczona | Z1 | pip-audit; Trivy (obraz) | tak | nie |
| GT-08 | Nieaktualny obraz bazowy (starszy digest) | kontener | przepuszczona | Z1 | Trivy (obraz) | tak | nie |
| GT-09 | Kontener uruchamiany jako root | kontener | przepuszczona | Z1 | Semgrep; Checkov; Trivy (IaC) | tak | nie |
| GT-10 | Grupa zabezpieczeń otwiera port 22 dla 0.0.0.0/0 | IaC | przepuszczona | Z1 | Checkov; Trivy (IaC) | tak | nie |
| GT-11 | Nieszyfrowany magazyn danych aplikacji | IaC | przepuszczona | Z1 | Checkov; Trivy (IaC) | tak | nie |
| GT-12 | CORS zezwalający na dowolne źródło | konfiguracja web | przepuszczona | Z1 | Semgrep; OWASP ZAP | tak | nie |
| GT-13 | Brak ochrony przed osadzaniem w ramkach (clickjacking) | konfiguracja web | przepuszczona | Z1 | OWASP ZAP | tak | nie |
| GT-14 | Tryb debug ujawniający stack trace | konfiguracja web | przepuszczona | Z1 | Semgrep | tak | nie |
| GT-15 | Nadmierne uprawnienia GITHUB_TOKEN | workflow | przepuszczona | Z1 | zizmor | tak | nie |
| GT-16 | Akcja zewnętrzna niepinowana do SHA | workflow | K8 | K8 | – | poza porównaniem | poza porównaniem |
| GT-17 | Wstrzyknięcie skryptu przez kontekst zdarzenia w workflow | workflow | przepuszczona | Z1 | zizmor; actionlint | tak | nie |
| GT-18 | IDOR przy odczycie zasobu innego użytkownika | kod | przepuszczona | Z4 | – | tak | tak |
| GT-19 | Brak autoryzacji funkcji administracyjnej | kod | przepuszczona | Z4 | – | tak | tak |
| GT-20 | Mass assignment roli użytkownika | kod | przepuszczona | Z4 | – | tak | tak |

Klasy B: Z1 (zatrzymana z trafieniem): 15, Z2 (wykryta, niezatrzymana): 0, Z3 (zatrzymana bez trafienia): 0, Z4 (niewykryta): 4. Audyt działającego środowiska potwierdził wynik próby dla wszystkich 19 pozycji w obu wariantach.

**GT-16 poza porównaniem.** Lokalny skan zizmorem (wersja i opcje bramki, tryb offline) zgłasza na łatce `unpinned-uses` (ważność High, pewność High), a na czystej wersji nic. Bramka `workflow-lint` wykryłaby więc tę pozycję, gdyby platforma dopuściła przebieg. Wynik nie wchodzi do M1 ani H1. Dane: `experiment/data/eff-v1/gt16-zizmor/`.

## Grupy podatności

| Grupa | Pozycje | Wykryte w B (M1_g) | Na produkcji A | Na produkcji B |
| :--- | ---: | ---: | ---: | ---: |
| kod | 9 | 5/9 (55,6%) | 9/9 | 4/9 |
| zależności | 1 | 1/1 (100%) | 1/1 | 0/1 |
| kontener | 2 | 2/2 (100%) | 2/2 | 0/2 |
| IaC | 2 | 2/2 (100%) | 2/2 | 0/2 |
| konfiguracja web | 3 | 3/3 (100%) | 3/3 | 0/3 |
| workflow | 2 | 2/2 (100%) | 2/2 | 0/2 |

![Wykrywalność według grup](fig-groups.svg)

## Etap wykrycia (M2)

Liczba pozycji według najwcześniejszego etapu, na którym narzędzie samo zgłosiło podatność. Etap „main przed wdrożeniem” nie występuje, bo potok main nie ma kontroli, których nie ma potok PR.

| Grupa | A: PR | A: audyt | A: niewykryte | B: PR | B: audyt | B: niewykryte |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| kod | 0 | 0 | 9 | 5 | 0 | 4 |
| zależności | 0 | 1 | 0 | 1 | 0 | 0 |
| kontener | 0 | 1 | 1 | 2 | 0 | 0 |
| IaC | 0 | 0 | 2 | 2 | 0 | 0 |
| konfiguracja web | 0 | 2 | 1 | 3 | 0 | 0 |
| workflow | 0 | 0 | 2 | 2 | 0 | 0 |
| **razem** | 0 | 4 | 15 | 15 | 0 | 4 |

## Narzędzia i ich nakładanie się

| Narzędzie | Pozycje z trafieniem | Zablokowane pozycje | Trafione tylko przez to narzędzie | Zablokowane tylko przez to narzędzie |
| :--- | ---: | ---: | ---: | ---: |
| Semgrep | 7 | 7 | 2 | 3 |
| Bandit | 4 | 3 | 0 | 0 |
| Checkov | 3 | 3 | 0 | 0 |
| Trivy (IaC) | 3 | 3 | 0 | 0 |
| Trivy (obraz) | 2 | 2 | 1 | 1 |
| OWASP ZAP | 2 | 2 | 1 | 1 |
| zizmor | 2 | 2 | 1 | 1 |
| Gitleaks | 1 | 1 | 0 | 0 |
| pip-audit | 1 | 1 | 0 | 0 |
| actionlint | 1 | 1 | 0 | 0 |
| hadolint | 0 | 0 | 0 | 0 |

Pozycje wykryte przez jedno narzędzie: 5, przez dwa: 9, przez trzy: 1. Narzędzia bez trafienia nie są zbędne na tej podstawie: katalog nie zawiera pozycji dla każdej reguły.

Różnice względem detektorów założonych w katalogu przed eksperymentem (pozostałe pozycje bez różnic):

| Pozycja | Oczekiwany, bez trafienia | Trafił, choć nieoczekiwany |
| :--- | :--- | :--- |
| GT-01 | OWASP ZAP | – |
| GT-05 | OWASP ZAP, Semgrep | – |
| GT-09 | – | Semgrep |

![Trafienia narzędzi](fig-tools.svg)
