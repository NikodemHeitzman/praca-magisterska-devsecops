# 0056. Łatka GT-02 generowana przez skrypt nakładania, bez pliku `.patch` z sekretem w repozytorium, skrót SHA-256 wartości w danych

- **Status:** proponowany
- **Data:** 2026-12-01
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
- (+) `main` i `experiment/data/` nie zawierają wartości sekretu, nawet fikcyjnej.
- (−) GT-02 jest jedyną pozycją bez pliku `.patch`. Opis w `experiment/seed/` musi być na tyle dokładny, żeby skrypt wytworzył tę samą postać co w katalogu (przypisanie, nie pole klasy ustawień z adnotacją typu; ADR-0044, `ground-truth.yaml`).
- (−) Wartość różni się między seriami (np. pilotaż a seria właściwa). Postać zmiany jest ta sama.
- (−) Wartość trafia do repozytorium na czas próby: gałęzie prób GT-02 i ich pull requesty zawierają commit z sekretem. Gałąź próby jest usuwana po próbie (PROTOCOL 3.1), ale GitHub zachowuje commity zamkniętych pull requestów (`refs/pull/<N>/head`). TODO: zweryfikować w dokumentacji GitHub, czy i jak długo commit pozostaje dostępny.
- (−) Wersja zbiorcza A obejmuje wszystkie pozycje, które przeszły potok A (PROTOCOL 4.1), więc GT-02 zostanie scalona do `exp/variant-a` i zostanie w historii tej gałęzi. Wartość jest fikcyjna i nie jest używana poza eksperymentem.
- (−) Bez gałęzi `seed/GT-02` z wartością sekretu przegląd łatki GT-02 odbywa się na opisie postaci i na gałęzi próby.
- Do ustalenia przy skrypcie (rekomendacje agenta, bez decyzji autora): skrypt generuje jedną wartość na serię i nakłada ją na obie gałęzie bazowe; sprawdza Gitleaksem z obrazu potoku, że wygenerowana wartość daje zgłoszenie (entropia, brak słów ze stopwords), i przy braku zgłoszenia generuje nową; zapisuje skrót SHA-256 w danych próby (format: E09). TODO: zweryfikować przy skrypcie (E04-04).
- ADR-0055 obowiązuje dla pozostałych pozycji. Jego status: „przyjęty; GT-02 zastąpiony przez 0056”.

## Źródła

- Materiał wewnętrzny: `experiment/ground-truth.yaml` (GT-02), `experiment/PROTOCOL.md` (P3, P4, 3.1, 4.1), `.github/workflows/devsecops-ci.yml` (job `secrets`, stan z `pipeline-b-v1`), ADR-0044, ADR-0054, ADR-0055.
- Sprawdzenie lokalne 2026-12-01: Gitleaks 8.30.1 (obraz `GITLEAKS_IMAGE` z `devsecops-ci.yml`), `gitleaks dir` na łatce z `test/e07-03-gt02-negative` wyeksportowanej przez `git format-patch`: 1 zgłoszenie `generic-api-key`. Kopia łatki i raport usunięte po sprawdzeniu.
- Źródeł zewnętrznych nie użyto.
