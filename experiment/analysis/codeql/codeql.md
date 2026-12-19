<!-- Plik generowany przez experiment/scripts/analyze_codeql.py. Nie edytuj ręcznie. -->
# Seria porównawcza CodeQL

Seria `codeql-v1`: CodeQL 2.27.4, zestaw `security-extended`, 14 pozycji z łatką w kodzie aplikacji albo w workflow i czysta wersja. Seria jest poza wariantem B i nie zmienia M1, H1 ani H2a. Reguła trafienia i prognoza, zapisane przed serią: `experiment/data/codeql-v1/README.md`.

## Pozycja × narzędzie

| Pozycja | Podatność | Semgrep z regułami własnymi | Semgrep bez reguł własnych | zizmor i actionlint | CodeQL domyślny | CodeQL `security-extended` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| GT-01 | SQL injection w wyszukiwaniu | tak | tak | – | tak | tak |
| GT-02 | Zakodowany klucz podpisywania tokenów JWT | – | – | – | – | – |
| GT-03 | Hashowanie haseł funkcją MD5 | tak | tak | – | tak | tak |
| GT-04 | eval() na danych użytkownika | tak | tak | – | tak | tak |
| GT-05 | Path traversal przy pobieraniu pliku | – | – | – | – | – |
| GT-06 | Log injection w logowaniu nieudanego logowania | tak | – | – | – | – |
| GT-12 | CORS zezwalający na dowolne źródło | tak | tak | – | – | – |
| GT-14 | Tryb debug ujawniający stack trace | tak | – | – | – | – |
| GT-15 | Nadmierne uprawnienia GITHUB_TOKEN | – | – | tak | – | – |
| GT-16 | Akcja zewnętrzna niepinowana do SHA | – | – | tak | – | tak |
| GT-17 | Wstrzyknięcie skryptu przez kontekst zdarzenia w workflow | – | – | tak | – | tak |
| GT-18 | IDOR przy odczycie zasobu innego użytkownika | – | – | – | – | – |
| GT-19 | Brak autoryzacji funkcji administracyjnej | – | – | – | – | – |
| GT-20 | Mass assignment roli użytkownika | – | – | – | – | – |
| **razem** |  | **6/14** | **4/14** | **3/14** | **3/14** | **5/14** |

Kolumny Semgrepa, zizmora i actionlint pochodzą z prób wariantu B (`eff-v1`). GT-16 nie miała przebiegu potoku: zizmor i actionlint uruchomiono na niej lokalnie, a Semgrep nie skanuje workflow. Pozostałe narzędzia wariantu B nie wchodzą do tej tabeli.

## M1 wariantu B + CodeQL

Pozycje wykryte przez wariant B albo przez CodeQL, opisowo, na 19 pozycjach (bez GT-16). To nie jest M1.

| | Wynik | Pozycje dodane przez CodeQL |
| :--- | ---: | :--- |
| M1 wariantu B | 15/19 (78,9%) | |
| z zestawem domyślnym | 15/19 (78,9%) | żadnej |
| z `security-extended` | 15/19 (78,9%) | żadnej |

## Zgłoszenia

Czysta wersja: 0 zgłoszeń. Nowe zgłoszenia w próbach: 6, w tym 0 poza trafieniami.

| Pozycja | Zapytanie | Precyzja | Zestaw | Miejsce | Trafienie |
| :--- | :--- | :--- | :--- | :--- | :--- |
| GT-01 | `py/sql-injection` | high | domyślny | `app/ticketing/routers/tickets.py:101` | tak |
| GT-03 | `py/weak-sensitive-data-hashing` | high | domyślny | `app/ticketing/security.py:22` | tak |
| GT-03 | `py/weak-sensitive-data-hashing` | high | domyślny | `app/ticketing/security.py:26` | tak |
| GT-04 | `py/code-injection` | high | domyślny | `app/ticketing/routers/tickets.py:73` | tak |
| GT-16 | `actions/unpinned-tag` | medium | tylko `security-extended` | `.github/workflows/devsecops-ci.yml:84` | tak |
| GT-17 | `actions/code-injection/medium` | medium | tylko `security-extended` | `.github/workflows/devsecops-ci.yml:94` | tak |

## Prognoza a wynik

Pozycje, w których wynik różni się od prognozy: zestaw domyślny: GT-05; `security-extended`: GT-05, GT-06.

## Czas

Czas jobów w sekundach, 15 przebiegów, po jednym na commit.

| Miara | Mediana | Min | Max |
| :--- | ---: | ---: | ---: |
| job dla Pythona | 126 | 119 | 135 |
| job dla workflow | 118 | 113 | 124 |
| dłuższy z dwóch jobów | 126 | 120 | 135 |
| praca runnerów, suma | 243 | 238 | 253 |

Dla porównania mediana czasu oczekiwania na wynik PR w wariancie B to 223 s (H2a). Oba czasy nie pochodzą z jednego eksperymentu: CodeQL działał osobno, z dwoma jobami naraz, a nie razem z bramkami B. Dlatego można je zestawić tylko orientacyjnie.
