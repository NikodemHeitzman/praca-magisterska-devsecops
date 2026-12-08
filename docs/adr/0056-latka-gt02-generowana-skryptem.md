# 0056. Łatka GT-02 generowana przez skrypt nakładania, bez pliku `.patch` z sekretem w repozytorium, skrót SHA-256 wartości w danych

- **Status:** przyjęty
- **Data:** 2026-12-01; uzupełnienie konsekwencji 2026-12-08 (decyzje autora o skrypcie)
- **Decydujący:** autor pracy, po rekomendacji agenta
- **Powiązane:** [0055](0055-format-latek-katalogu.md) (zastępuje ją w części dotyczącej GT-02), [0044](0044-skanowanie-sekretow.md) (Gitleaks), [0052](0052-polityka-wyjatkow-bramek.md) (wyjątki), [0054](0054-zamrozenie-wariantu-b.md) (`pipeline-b-v1`), [0004](0004-publiczne-repozytorium.md), zadanie E04-04, `experiment/ground-truth.yaml` (GT-02), `experiment/PROTOCOL.md` (P3, P4, 3.1, 4.1), [dziennik 2026-12-01](../log/2026-12-01.md)

## Kontekst

ADR-0055 ustalił, że każda łatka katalogu jest gałęzią `seed/GT-xx` i plikiem `experiment/seed/GT-xx.patch` na `main`. Łatka GT-02 wprowadza zakodowany sekret JWT: przypisanie `JWT_SECRET = "<wartość>"` z wartością fikcyjną, losową i o wysokiej entropii (`experiment/ground-truth.yaml`).

Workflow `devsecops-ci` działa na pull requeście i pushu do `main`, a bramka `secrets` skanuje Gitleaksem commity z zakresu przebiegu (ADR-0044). Sprawdzenie z 2026-12-01: łatka z gałęzi `test/e07-03-gt02-negative`, wyeksportowana przez `git format-patch` i przeskanowana Gitleaksem 8.30.1 z obrazu potoku (`gitleaks dir`), daje jedno zgłoszenie `generic-api-key` w linii z sekretem. Pull request, który dodaje taki plik do `main`, nie przejdzie więc wymaganego checku `secrets`. Pozostałe łatki nie mają tego problemu, bo pozostałe skanery repozytorium nie obejmują `experiment/` (ADR-0055).

## Czynniki decyzyjne

- odtwarzalność eksperymentu z samego klonu (powód autora z ADR-0055),
- zamrożona konfiguracja wariantu B (K5, ADR-0054),
- publiczne repozytorium (ADR-0004),
- zgodność z opisem pozycji w katalogu,
- prostota.

## Rozważane opcje

1. skrypt nakładania sam generuje zmianę GT-02 (losowa wartość, postać z katalogu) przy tworzeniu gałęzi prób; w repozytorium nie ma pliku z wartością sekretu
2. GT-02 tylko jako gałąź `seed/GT-02`, bez pliku `.patch`
3. wyjątek w `.gitleaks.toml` dla `experiment/seed/` (zmiana zamrożonego B, `pipeline-b-v2`)
4. plik łatki zakodowany (base64, gzip), żeby Gitleaks go nie odczytał
5. scalenie pliku łatki mimo czerwonej bramki (bypass rulesetu)

Zapis wygenerowanej wartości w `experiment/data/`:

1. skrót SHA-256 wartości
2. brak zapisu
3. tylko w artefaktach przebiegu (gałąź próby, zredagowany raport Gitleaks)

## Decyzja

Opcje i rekomendacje przygotował agent. Autor wybrał rekomendowane opcje i wskazał swoje powody.

| Decyzja | Odrzucone | Powody autora |
|---|---|---|
| Skrypt nakładania generuje zmianę GT-02 przy tworzeniu gałęzi prób; w `experiment/seed/` jest tylko opis postaci łatki, bez wartości sekretu | tylko gałąź `seed/GT-02`, wyjątek w `.gitleaks.toml`, plik zakodowany, bypass | odtwarzalność z klonu; zamrożone B bez zmian; brak sekretu w repozytorium; zgodność z katalogiem (wartość fikcyjna i losowa) |
| W `experiment/data/` zapisujemy skrót SHA-256 wygenerowanej wartości | brak zapisu, tylko artefakty przebiegu | rekomendacja agenta przyjęta bez osobnego powodu autora |

Argumenty agenta przy opcjach (nie są to powody autora):

- opcja 3 dodaje wyjątek dopasowany do eksperymentu, czyli to, co autor odrzucił w ADR-0055 (realizm repozytorium), i wymaga nowej wersji B,
- opcja 4 wygląda jak omijanie skanera, co trudno uzasadnić w pracy o bramkach bezpieczeństwa,
- opcja 5 zostawia czerwony przebieg na `main` i wartość sekretu na stałe w historii gałęzi domyślnej,
- skrót SHA-256 pozwala sprawdzić, że próby A i B jednej serii dostały tę samą wartość, a sama wartość nie trafia do `experiment/data/` na `main`, gdzie zgłosiłby ją Gitleaks.

Skrypt i opis postaci łatki przygotowuje autor (E04-04, ADR-0055).

## Konsekwencje

- (+) Całą serię da się odtworzyć z samego klonu, także pozycję GT-02, a konfiguracja wariantu B zostaje w wersji `pipeline-b-v1`.
- (+) Wykrywalność GT-02 się nie zmienia: bramka `secrets` widzi zmianę w pull requeście próby `exp/trial-b-GT-02` → `exp/variant-b`, bo ten commit należy do zakresu przebiegu.
- (+) Pliki tekstowe na `main` i w `experiment/data/` nie zawierają wartości sekretu, nawet fikcyjnej (`trials.jsonl` ma tylko skrót).
- (−) Uzupełnienie z pilotażu E09-01 (2026-12-08): wartość jest w archiwum przebiegu próby B GT-02 (`sast-reports.zip`: `bandit.json` i `bandit.sarif`, bo Bandit zapisuje fragment kodu). Raporty Gitleaks jej nie mają (`--redact`), A nie ma raportów, logi przebiegów jej nie zawierają. Decyzja autora (D9): archiwum zostaje bez zmian. Powody autora: wartość fikcyjna, już publiczna w commicie PR, wierność danych (oryginalne zipy, ADR-0059), dowód blokady B105. Raport SARIF trafia też do code scanning repozytorium.
- (−) Uzupełnienie z pilotażu E09-01 (2026-12-08): bramka `secrets` zablokowała PR z danymi pilotażu (PR #73), bo reguła Gitleaks `generic-api-key` uznała pole `secret_sha256` ze skrótem SHA-256 za klucz (słowo „secret” i 64 znaki szesnastkowe). Fałszywy alarm wracałby w każdej serii. Decyzja autora (D10): pole nazywa się `gt02_sha256` (skrypt, rekordy, opisy), bez wyjątku w bramce. Powody autora: bramka bez wyjątków, mała zmiana. Dane pilotażu trafiły do `main` nowym PR z nowej gałęzi, a PR #73 zamknięto bez scalania. Powody autora: bez force push, ślad zdarzenia, spójnie z E08-03.
- (−) GT-02 jest jedyną pozycją bez pliku `.patch`. Opis w `experiment/seed/` musi być na tyle dokładny, żeby skrypt wytworzył tę samą postać co w katalogu (przypisanie, nie pole klasy ustawień z adnotacją typu; ADR-0044, `ground-truth.yaml`).
- (−) Wartość różni się między seriami (np. pilotaż a seria właściwa). Postać zmiany jest ta sama.
- (−) Wartość trafia do repozytorium na czas próby: gałęzie prób GT-02 i ich pull requesty zawierają commit z sekretem. Gałąź próby jest usuwana po próbie (PROTOCOL 3.1), ale commit nadal jest dostępny. Według dokumentacji GitHub o usuwaniu danych wrażliwych z repozytorium taki commit pozostaje osiągalny przez pull requesty, które się do niego odwołują, i przez skrót commita. Referencje `refs/pull/` są tylko do odczytu, więc właściciel nie usunie ich zwykłym `git push`. Pomaga tylko zgłoszenie do GitHub Support, a Support pomaga wyłącznie wtedy, gdy ryzyka nie da się ograniczyć rotacją danych uwierzytelniających. Dokumentacja nie podaje okresu przechowywania. Kopie zostają też w forkach i klonach. Wniosek dla eksperymentu: wartość GT-02 trzeba traktować jako ujawnioną na stałe. Jest to dopuszczalne, bo wartość jest fikcyjna, nie działa w żadnym środowisku i każda seria ma nową.
- (−) Wersja zbiorcza A obejmuje wszystkie pozycje, które przeszły potok A (PROTOCOL 4.1), więc GT-02 zostanie scalona do `exp/variant-a` i zostanie w historii tej gałęzi. Wartość jest fikcyjna i nie jest używana poza eksperymentem.
- (−) Bez gałęzi `seed/GT-02` z wartością sekretu przegląd łatki GT-02 odbywa się na opisie postaci i na gałęzi próby.
- Skrypt nakładania (`experiment/seed/apply_seed.py`, E04-04). Rekomendacje agenta przyjęte przez autora 2026-12-08:
  - **Jedna wartość na serię.** Skrypt generuje wartość przy pierwszej próbie GT-02 w serii (`secrets.token_urlsafe(30)`, około 40 znaków). Zapisuje ją poza repozytorium, w pliku stanu `gt02-<seria>.secret` (Windows: `%LOCALAPPDATA%\devsecops-thesis-seed\`, inne systemy: `$XDG_STATE_HOME` albo `~/.local/state`). Przy próbie drugiego wariantu tej samej serii używa tej samej wartości. Zmiana ma postać z katalogu: na końcu `app/ticketing/config.py` dwie puste linie i przypisanie `JWT_SECRET = "<wartość>"`.
  - **Sprawdzenie Gitleaksem.** Przed zapisaniem wartości skrypt skanuje linię z przypisaniem Gitleaksem z obrazu `GITLEAKS_IMAGE` z workflow na `main` (`gitleaks dir`, przez Dockera). Gdy obrazu nie ma, używa lokalnego `gitleaks`. Wartość, której Gitleaks nie zgłasza, odrzuca i losuje nową, najwyżej 25 razy. Gdy nie ma ani Dockera, ani lokalnego Gitleaksa, skrypt zapisuje wartość bez sprawdzenia i wypisuje komunikat `[INFO]`. To odstępstwo od rekomendacji, więc serię właściwą uruchamia się z Dockerem. Sprawdzenie z Dockerem przetestowano 2026-12-08 (bez lokalnego `gitleaks`), w tymczasowym klonie:
    - wartość z `token_urlsafe(30)` dostaje zgłoszenie, a wartości słabe (`changeme` i 40 razy `a`) nie, więc skrypt by je odrzucił;
    - Gitleaks w trybie `git`, z parametrami jak w bramce `secrets`, zgłasza 1 wyciek w zakresie `exp/variant-b..exp/trial-b-GT-02` (kod 2), a w zakresie próby GT-01 nic.
  - **Format zapisu: `trials.jsonl`.** Każda próba dopisuje rekord JSON do `experiment/data/<seria>/trials.jsonl` (przy `--dry-run` do `trials-dry-run.jsonl`, którego się nie commituje). Rekord GT-02 zawiera pole `gt02_sha256`, a rekordy pozostałych pozycji pole `patch_sha256`. Takie same `gt02_sha256` w rekordach A i B jednej serii potwierdzają, że oba warianty dostały tę samą wartość.
- ADR-0055 obowiązuje dla pozostałych pozycji. Jego status: „przyjęty; GT-02 zastąpiony przez 0056”.

## Źródła

- Materiał wewnętrzny: `experiment/ground-truth.yaml` (GT-02), `experiment/PROTOCOL.md` (P3, P4, 3.1, 4.1), `.github/workflows/devsecops-ci.yml` (job `secrets`, stan z `pipeline-b-v1`), ADR-0044, ADR-0054, ADR-0055.
- Sprawdzenie lokalne 2026-12-01: Gitleaks 8.30.1 (obraz `GITLEAKS_IMAGE` z `devsecops-ci.yml`), `gitleaks dir` na łatce z `test/e07-03-gt02-negative` wyeksportowanej przez `git format-patch`: 1 zgłoszenie `generic-api-key`. Kopia łatki i raport usunięte po sprawdzeniu.
- Uzupełnienie 2026-12-08: `experiment/seed/apply_seed.py`, próba na sucho w tymczasowym klonie ([dziennik 2026-12-08](../log/2026-12-08.md)).
- GitHub Docs, „Removing sensitive data from a repository”, sekcje „About sensitive data exposure”, „Side effects of rewriting history” i „Fully removing the data from GitHub”: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository (dostęp 2026-12-08; strona nie podaje daty aktualizacji).
