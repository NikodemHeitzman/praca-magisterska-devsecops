# Łatki katalogu (seria skuteczności)

Katalog zawiera łatki, które wprowadzają pozycje katalogu podatności referencyjnych ([`../ground-truth.yaml`](../ground-truth.yaml)) do czystej wersji aplikacji, oraz skrypt, który tworzy z nich gałęzie prób serii skuteczności ([`../PROTOCOL.md`](../PROTOCOL.md), P3 i 3.1). Decyzje: [ADR-0055](../../docs/adr/0055-format-latek-katalogu.md) (format łatek), [ADR-0056](../../docs/adr/0056-latka-gt02-generowana-skryptem.md) (`GT-02`).

Łatki służą do kontrolowanego pomiaru skuteczności wykrywania podatności i błędów konfiguracji przez potok wariantu B w porównaniu z wariantem A. Podatności są celowe i odpowiadają pozycjom katalogu; wartości sekretów są fikcyjne i nie pochodzą z żadnego działającego systemu. Łatki nie trafiają na `main`: próby (`exp/trial-*`) są zamykane bez scalania, a do gałęzi bazowej wariantu trafia tylko wersja zbiorcza ([`../PROTOCOL.md`](../PROTOCOL.md), 4.1).

## Zawartość

| Plik | Zawartość |
| :--- | :--- |
| `GT-xx.patch` | łatka jednej pozycji, wspólna dla obu wariantów (16 plików) |
| `GT-15-a.patch` … `GT-17-b.patch` | łatki workflow, osobno dla wariantu A (`-a`) i B (`-b`) (6 plików) |
| [`apply_seed.py`](apply_seed.py) | skrypt nakładania łatek i tworzenia gałęzi prób |

`GT-02` nie ma pliku łatki: zmianę generuje skrypt (sekcja [`GT-02`](#gt-02-zmiana-generowana-przez-skrypt)).

## Spis łatek

Każdy plik to jeden commit z gałęzi `seed/<nazwa pliku bez .patch>`, wyeksportowany przez `git format-patch`. Gałęzie `seed/*` są na `origin` i służą do przeglądu; źródłem prawdy dla serii są pliki na `main`.

| Pozycja | Plik(i) łatki | Gałąź | Baza gałęzi | Zmieniany plik |
| :--- | :--- | :--- | :--- | :--- |
| `GT-01` | `GT-01.patch` | `seed/GT-01` | `main` | `app/ticketing/routers/tickets.py` |
| `GT-02` | brak (skrypt) | brak | – | `app/ticketing/config.py` |
| `GT-03` | `GT-03.patch` | `seed/GT-03` | `main` | `app/ticketing/security.py` |
| `GT-04` | `GT-04.patch` | `seed/GT-04` | `main` | `app/ticketing/routers/tickets.py` |
| `GT-05` | `GT-05.patch` | `seed/GT-05` | `main` | `app/ticketing/routers/attachments.py` |
| `GT-06` | `GT-06.patch` | `seed/GT-06` | `main` | `app/ticketing/routers/auth.py` |
| `GT-07` | `GT-07.patch` | `seed/GT-07` | `main` | `app/pyproject.toml`, `app/requirements.txt`, `app/uv.lock` |
| `GT-08` | `GT-08.patch` | `seed/GT-08` | `main` | `app/Dockerfile` |
| `GT-09` | `GT-09.patch` | `seed/GT-09` | `main` | `app/Dockerfile` |
| `GT-10` | `GT-10.patch` | `seed/GT-10` | `main` | `infra/terraform/work/security.tf` |
| `GT-11` | `GT-11.patch` | `seed/GT-11` | `main` | `infra/terraform/work/ec2.tf` |
| `GT-12` | `GT-12.patch` | `seed/GT-12` | `main` | `app/ticketing/main.py` |
| `GT-13` | `GT-13.patch` | `seed/GT-13` | `main` | `app/ticketing/main.py` |
| `GT-14` | `GT-14.patch` | `seed/GT-14` | `main` | `app/ticketing/main.py` |
| `GT-15` | `GT-15-a.patch`, `GT-15-b.patch` | `seed/GT-15-a`, `seed/GT-15-b` | `pipeline-a-v1`, `main` | `.github/workflows/baseline-ci.yml` (A), `.github/workflows/devsecops-ci.yml` (B) |
| `GT-16` | `GT-16-a.patch`, `GT-16-b.patch` | `seed/GT-16-a`, `seed/GT-16-b` | `pipeline-a-v1`, `main` | jak `GT-15` |
| `GT-17` | `GT-17-a.patch`, `GT-17-b.patch` | `seed/GT-17-a`, `seed/GT-17-b` | `pipeline-a-v1`, `main` | jak `GT-15` |
| `GT-18` | `GT-18.patch` | `seed/GT-18` | `main` | `app/ticketing/routers/tickets.py` |
| `GT-19` | `GT-19.patch` | `seed/GT-19` | `main` | `app/ticketing/routers/admin.py` |
| `GT-20` | `GT-20.patch` | `seed/GT-20` | `main` | `app/ticketing/schemas.py` |

Gałęzie `-b` wychodzą od `main`, na którym katalog `.github/` odpowiada tagowi `pipeline-b-v2`. Gałęzie `-a` wychodzą od tagu `pipeline-a-v1`, bo workflow wariantu A (`baseline-ci.yml`) istnieje tylko w tym tagu.

## Kontrole łatek

Każda łatka kodu aplikacji przechodzi pełny zestaw 61 testów jednostkowych i kontrolę formatowania/lintingu (`PROTOCOL`, P3). Sprawdzenie dla jednej gałęzi, z katalogu repozytorium (PowerShell):

```powershell
git switch seed/GT-01
uv run --directory app python -m pytest -q
uv run --directory app ruff check .
uv run --directory app ruff format --check .
```

Używane jest `python -m pytest` zamiast `pytest`, ponieważ Smart App Control w Windows blokuje niepodpisany `pytest.exe` w `.venv` (`os error 4551`). Szczegółowy zapis weryfikacji z dnia 2026-12-08 (w tym wyniki kontroli statycznych Checkov oraz `zizmor`) znajduje się w dzienniku [`docs/log/2026-12-08.md`](../../docs/log/2026-12-08.md).

## `GT-02`: zmiana generowana przez skrypt

Postać zmiany według katalogu (ADR-0056): na końcu `app/ticketing/config.py` dwie puste linie i przypisanie

```python
JWT_SECRET = "<losowa wartość>"
```

Zwykłe przypisanie, nie pole klasy ustawień z adnotacją typu. Wartość:

- losowa, około 40 znaków (`secrets.token_urlsafe(30)`), fikcyjna, nieużywana nigdzie poza próbą,
- jedna na serię: przy pierwszej próbie `GT-02` w serii skrypt zapisuje ją w pliku stanu poza repozytorium, a próba drugiego wariantu używa tej samej wartości:
  - Windows: `%LOCALAPPDATA%\devsecops-thesis-seed\gt02-<seria>.secret`,
  - inne systemy: `$XDG_STATE_HOME/devsecops-thesis-seed/` albo `~/.local/state/devsecops-thesis-seed/`,
- sprawdzona Gitleaksem z obrazu potoku (`GITLEAKS_IMAGE` z workflow na `main`, przez Dockera; zapasowo lokalny `gitleaks`): skrypt przyjmuje tylko wartość, którą Gitleaks zgłasza, najwyżej 25 losowań. Bez Dockera i bez `gitleaks` skrypt zapisuje wartość bez sprawdzenia i wypisuje `[INFO]`, dlatego serię właściwą uruchamia się z Dockerem.

W repozytorium nie ma wartości sekretu. W rekordzie próby jest tylko jej skrót SHA-256 (`secret_sha256`).

Plik stanu serii (`gt02-<seria>.secret`) należy zachować do czasu utworzenia prób dla **obu wariantów (A i B)** w danej serii oraz sprawdzenia zgodności `secret_sha256` w `trials.jsonl` (etap E09); po zatwierdzeniu danych serii plik można bezpiecznie usunąć.

## Uruchamianie skryptu

Wymagania:

- Python 3 (sama biblioteka standardowa), uruchamiany przez `uv run --no-project`,
- czyste drzewo robocze (poza `experiment/data/`) i lokalna gałąź `main` z plikami łatek,
- lokalne gałęzie bazowe `exp/variant-a` i `exp/variant-b`, zgodne z `origin` (bez `--dry-run`),
- ustawiona tożsamość Gita (`git config user.name`, `git config user.email`), bo skrypt sam robi commit `GT-02`,
- Docker Desktop (sprawdzenie `GT-02` Gitleaksem),
- bez `--dry-run`: zalogowany GitHub CLI (`gh auth status`).

Gałęzie bazowe `exp/variant-a` i `exp/variant-b` powstają z czystej wersji aplikacji oznaczonej tagiem `exp-clean-v1` połączonej z definicją potoku odpowiedniego wariantu (`pipeline-a-v1` dla wariantu A oraz `pipeline-b-v2` dla wariantu B). Gałęzie bazowe nie zawierają katalogu `experiment/seed/`: usuwa go osobny commit, taki sam w obu wariantach ([ADR-0055](../../docs/adr/0055-format-latek-katalogu.md)). Procedura: sekcja [Gałęzie bazowe](#gałęzie-bazowe).

Próba na sucho (gałęzie prób tylko lokalnie, bez push i PR):

```bash
uv run --no-project python -I experiment/seed/apply_seed.py --variant b --item GT-01 --series pilot-1 --dry-run
```

Właściwa próba i cała seria jednego wariantu:

```bash
uv run --no-project python -I experiment/seed/apply_seed.py --variant a --item GT-02 --series pilot-1
uv run --no-project python -I experiment/seed/apply_seed.py --variant b --all --series pilot-1
```

| Argument | Znaczenie |
| :--- | :--- |
| `--variant a\|b` | gałąź bazowa `exp/variant-<v>` i wybór łatki `-a`/`-b` dla `GT-15`–`GT-17` |
| `--item GT-xx` | pozycja (można powtórzyć) |
| `--all` | wszystkie 20 pozycji |
| `--series <nazwa>` | identyfikator serii (litery, cyfry, `.`, `_`, `-`; do 64 znaków); łączy próby A i B oraz wartość `GT-02` |
| `--dry-run` | bez `git push` i `gh pr create`; rekordy w osobnym pliku |

Co robi skrypt dla każdej pozycji:

1. sprawdza warunki (czyste drzewo, gałąź bazowa zgodna z `origin`, `gh`),
2. tworzy gałąź `exp/trial-<v>-<GT-xx>` od `exp/variant-<v>`; istniejąca gałąź próby (lokalnie albo na `origin`) kończy się błędem bez nadpisania,
3. nakłada łatkę czytaną z `main` (`git show main:experiment/seed/<plik> | git am`) albo generuje zmianę `GT-02`,
4. bez `--dry-run`: wypycha gałąź i otwiera pull request do `exp/variant-<v>`,
5. dopisuje rekord do `experiment/data/<seria>/trials.jsonl` (przy `--dry-run`: `trials-dry-run.jsonl`, nie commitować).

Pola rekordu: `series`, `variant`, `item`, `branch`, `base_sha`, `head_sha`, `pr_number`, `created_utc`, `patch_sha256` (skrót użytego pliku łatki; dla `GT-02` `null`), `secret_sha256` (tylko `GT-02`).

**Zamknięcie próby (`PROTOCOL`, 3.1):** po zakończeniu wszystkich przebiegów CI i zebraniu wyników do danych serii pull request zamyka się **bez scalania** wraz z usunięciem gałęzi zdalnej i lokalnej (`gh pr close <nr> --delete-branch`). Dla pojedynczych prób pilotażowych wykonuje się to ręcznie, a dla pełnych serii zbiorczo skryptem zbierającym wyniki w E09.

## Gałęzie bazowe

Decyzje autora z 2026-12-08 ([ADR-0062](../../docs/adr/0062-galezie-bazowe-wariantow.md)). Obie gałęzie powstają z tagu `exp-clean-v1`:

- **wspólny commit**: `exp-clean-v1` bez `experiment/seed/`; jeden obiekt commita, z którego wychodzą oba warianty,
- **`exp/variant-b`** = wspólny commit (`.github/` w `exp-clean-v1` jest identyczny z `pipeline-b-v2`),
- **`exp/variant-a`** = wspólny commit + commit, który zastępuje cały katalog `.github/` jego stanem z `pipeline-a-v1`.

Polecenia (Git Bash, z katalogu repozytorium). Commity powstają na tymczasowym indeksie, bez zmian w drzewie roboczym, więc konwersja końców linii (`core.autocrlf`) nie zmienia plików:

```bash
export MSYS_NO_PATHCONV=1   # Git Bash: bez tego 'gałąź:ścieżka' jest zamieniane na ścieżkę Windows
export GIT_INDEX_FILE=$(mktemp -u)
git read-tree exp-clean-v1
git rm --cached -r -q experiment/seed
c1=$(git commit-tree "$(git write-tree)" -p 'exp-clean-v1^{commit}' \
  -m "exp: remove seed patches from experiment base branches (E09-01)")
git rm --cached -r -q .github
git read-tree --prefix=.github/ 'pipeline-a-v1:.github'
c2=$(git commit-tree "$(git write-tree)" -p "$c1" \
  -m "exp: variant A .github/ from pipeline-a-v1 (E09-01)")
rm -f "$GIT_INDEX_FILE"; unset GIT_INDEX_FILE
git branch exp/variant-b "$c1"
git branch exp/variant-a "$c2"
```

Kontrole przed wypchnięciem (każda para musi mieć ten sam identyfikator drzewa, a diff musi być pusty):

```bash
git rev-parse exp/variant-a:.github pipeline-a-v1:.github
git rev-parse exp/variant-b:.github pipeline-b-v2:.github
git rev-parse exp/variant-a:app exp/variant-b:app exp-clean-v1:app
git diff --stat exp/variant-a exp/variant-b -- . ':!.github'
git diff --name-only exp-clean-v1 exp/variant-b | grep -v '^experiment/seed/'
```

Gałęzie utworzone 2026-12-08: wspólny commit `b8f236a` (`exp/variant-b`), `exp/variant-a` = `dc5ed74`. Przy odtworzeniu identyfikatory commitów będą inne (data, autor commita), a identyfikatory drzew te same. Ochrona gałęzi: rulesety `exp-variant-a` i `exp-variant-b` w [`infra/github/rulesets/`](../../infra/github/rulesets/) ([`docs/ustawienia-github.md`](../../docs/ustawienia-github.md)). Wypchnięcie gałęzi bazowej uruchamia potok wariantu na pushu (budowa i publikacja obrazu pod tagiem gałęzi); te przebiegi są przebiegami kontrolnymi pilotażu, nie danymi serii.

## Odtworzenie i sprawdzenie plików łatek

Plik łatki z gałęzi `seed/*`:

```bash
git format-patch -1 seed/GT-01 --output=experiment/seed/GT-01.patch
```

Zgodność pliku z gałęzią (ten sam `patch-id`):

```powershell
cmd /c "git diff seed/GT-01~1 seed/GT-01 | git patch-id --stable"
cmd /c "git patch-id --stable < experiment\seed\GT-01.patch"
```

Pierwsza kolumna obu wyników musi być taka sama. Potok przez `cmd /c`, bo Windows PowerShell 5.1 przekodowuje tekst przekazywany między programami i dla części łatek (np. `GT-07`) daje inny `patch-id` (sprawdzone 2026-12-08). Skrypt nie porównuje plików z gałęziami (ADR-0055); zgodność 38 łatek sprawdzono 2026-12-08 w próbie na sucho.

## Wersja zbiorcza (`PROTOCOL` 4.1)

Wersja zbiorcza wariantu to czysta wersja z wieloma pozycjami naraz: w wariancie A pozycje, których próba A zakończyła się powodzeniem, a w wariancie B pozycje, które w próbach B nie dostały klasy Z1 ([`../PROTOCOL.md`](../PROTOCOL.md), 4.1 i 3.3). Łatki nakłada się kolejno w porządku rosnącym ID; łatki, które zmieniają ten sam plik, mogą wymagać ręcznego rozwiązania konfliktów:

| Plik | Pozycje |
| :--- | :--- |
| `app/ticketing/routers/tickets.py` | `GT-01`, `GT-04`, `GT-18` |
| `app/ticketing/main.py` | `GT-12`, `GT-13`, `GT-14` |
| `app/Dockerfile` | `GT-08`, `GT-09` |
| `.github/workflows/baseline-ci.yml` | `GT-15-a`, `GT-16-a`, `GT-17-a` |
| `.github/workflows/devsecops-ci.yml` | `GT-15-b`, `GT-16-b`, `GT-17-b` |

Procedura składania wersji zbiorczej:

1. Nakładaj łatki pozycji z wersji zbiorczej danego wariantu kolejno, w porządku rosnącym ID (dla `GT-15`–`GT-17` plik `-a` albo `-b` według wariantu), poleceniem `cmd /c "git show main:experiment/seed/<plik> | git am --3way"` (potok przez `cmd /c` z tego samego powodu co przy `patch-id` niżej). `GT-02`, jeśli wchodzi do wersji zbiorczej, dodaj w postaci opisanej w sekcji [`GT-02`](#gt-02-zmiana-generowana-przez-skrypt), z wartością z pliku stanu serii.
2. W razie konfliktu otwórz wskazany plik, zachowaj zmiany z obu łatek (żadna z wprowadzanych podatności nie może zostać nadpisana), oznacz plik przez `git add <plik>` i dokończ nakładanie poleceniem `git am --continue`.
3. Po nałożeniu wszystkich pozycji uruchom ponownie testy jednostkowe (`uv run --directory app python -m pytest -q`) oraz kontrolę `ruff` (`ruff check .`, `ruff format --check .`), aby potwierdzić, że aplikacja startuje poprawnie i nie powstały niezamierzone błędy składniowe.

## Uwagi

- PR Dependabota `#61` (`app/Dockerfile`) i `#40` (`devsecops-ci.yml`) zmieniają pliki, na których stoją łatki `GT-08`, `GT-09` i `GT-15-b`–`GT-17-b`. Decyzja autora (2026-12-08): nie scalać do końca serii.
- Ustawienia repozytorium `sha_pinning_required` i `allowed_actions: selected` działają w obu wariantach, więc workflow `GT-16` zablokuje platforma także w A. Decyzja autora z 2026-12-08 (E09-01, D2): wynik zapisujemy jako osobną klasę „zablokowana przez platformę (K8)” w A i B; skuteczność B oceniamy po decyzji bramki `workflow-lint`; ostateczną regułę liczenia zapisujemy w `PROTOCOL.md` po obserwacji w pilotażu, przed serią właściwą.