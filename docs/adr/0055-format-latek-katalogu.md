# 0055. Łatki katalogu: gałęzie `seed/GT-xx` i pliki `.patch` w `experiment/seed/`, bez plików łatek na gałęziach bazowych wariantów

- **Status:** przyjęty; GT-02 zastąpiony przez [0056](0056-latka-gt02-generowana-skryptem.md)
- **Data:** 2026-12-01 (decyzje autora z 2026-10-30); uzupełnienie konsekwencji 2026-12-08
- **Decydujący:** autor pracy, po rekomendacji agenta
- **Powiązane:** [0041](0041-zamrozenie-wariantu-a.md) (`pipeline-a-v1`), [0044](0044-skanowanie-sekretow.md) (Gitleaks), [0052](0052-polityka-wyjatkow-bramek.md) (wyjątki), [0054](0054-zamrozenie-wariantu-b.md) (`pipeline-b-v1`), zadanie E04-04, `experiment/PROTOCOL.md` (P1, P3, 3.1, 4.1, K1), `experiment/ground-truth.yaml`, `docs/app-spec.md` (p. 8), [dziennik 2026-10-30](../log/2026-10-30.md) (sesja 5), [dziennik 2026-12-01](../log/2026-12-01.md)

## Kontekst

Seria skuteczności (`experiment/PROTOCOL.md`, 3.1) to 40 prób: każda pozycja katalogu (GT-01…GT-20) nakładana na gałąź bazową wariantu A i wariantu B. Protokół (P3) wymaga, żeby każda łatka wprowadzała dokładnie jedną pozycję, przechodziła testy i lint, a skrypt tworzył z łatek gałęzie prób. Pozycje workflow (GT-15, GT-16, GT-17) mają osobną łatkę dla każdego wariantu, bo pliki workflow wariantów się różnią. Szczegóły przygotowania łatek protokół odsyła do E04-04.

Do ustalenia były dwie sprawy:

- gdzie przechowywać łatki, czyli z czego skrypt tworzy gałęzie prób,
- jak sprawić, żeby pliki z kodem łatek nie trafiły do skanowania na gałęziach bazowych wariantu B.

Repozytorium jest publiczne (ADR-0004), a gałęzie bazowe `exp/variant-a` i `exp/variant-b` powstają z tagu czystej wersji (P1, P3; roboczo `exp-clean-v1`).

## Czynniki decyzyjne

- odtwarzalność eksperymentu (zasada 6 w `AGENTS.md`),
- realizm repozytorium, na którym działają skanery,
- czytelność łatek przy przeglądzie,
- liczba kopii, które trzeba utrzymywać w zgodzie,
- zmiany w zamrożonej konfiguracji bramek (K5, ADR-0054).

## Rozważane opcje

Przechowywanie łatek:

1. gałęzie `seed/GT-xx` (po jednym commicie od czystej wersji) i pliki `experiment/seed/GT-xx.patch` na `main`, eksportowane przez `git format-patch` i nakładane przez `git am`
2. tylko gałęzie `seed/GT-xx`; skrypt przenosi commit na gałąź bazową przez `git cherry-pick`
3. tylko pliki `.patch` w `experiment/seed/`, bez stałych gałęzi

Pliki łatek a skanery wariantu B:

1. usunięcie `experiment/seed/` z gałęzi `exp/variant-a` i `exp/variant-b` osobnym commitem, takim samym w obu wariantach
2. wykluczenie ścieżki `experiment/` w konfiguracji skanerów wariantu B

## Decyzja

Opcje i rekomendacje przygotował agent. Autor wybrał rekomendowane opcje i wskazał swoje powody (2026-10-30).

| Decyzja | Odrzucone | Powody autora |
|---|---|---|
| Gałęzie `seed/GT-xx` i pliki `experiment/seed/GT-xx.patch` na `main`, nakładane przez `git am` | tylko gałęzie, tylko pliki | odtwarzalność eksperymentu z samego klonu repozytorium |
| `experiment/seed/` usuwany z gałęzi bazowych osobnym commitem, takim samym w obu wariantach | wykluczenie ścieżki w skanerach | realizm repozytorium: gałąź bazowa wygląda jak zwykły projekt, bez plików z podatnym kodem |

Rekomendacja agenta przy opcjach (nie są to powody autora):

- przy pierwszej sprawie agent wskazywał też przegląd łatek (plik w drzewie, link w pracy), testy łatek w CI na gałęziach i historię zmian łatek w commitach na `main`; minusem były dwie kopie, które trzeba trzymać w zgodzie,
- przy drugiej sprawie agent wskazywał, że konfiguracja skanerów wariantu B zostaje bez wyjątków dopasowanych do eksperymentu, a zgłoszenie z pliku `.patch` byłoby blokadą bez trafienia (Z3) albo fałszywym alarmem na wersji czystej.

Łatki, skrypt nakładania i instrukcję odtworzenia (`experiment/seed/README.md`) przygotowuje autor (E04-04).

## Konsekwencje

- (+) Eksperyment da się odtworzyć z samego klonu albo archiwum repozytorium, nawet gdy gałęzie `seed/*` zostaną usunięte.
- (+) Gałęzie bazowe wariantów nie zawierają plików łatek, więc konfiguracja skanerów wariantu B zamrożona w `pipeline-b-v1` (ADR-0054) nie potrzebuje wyjątków dla `experiment/`.
- (+) Commit usuwający `experiment/seed/` jest taki sam w obu wariantach, więc kod aplikacji pozostaje wspólną zmienną kontrolowaną (K1).
- (−) Dwie kopie każdej łatki (gałąź i plik). Skrypt nakładania (`experiment/seed/apply_seed.py`) czyta łatki tylko z plików na `main` i nie porównuje ich z gałęziami `seed/*`. Zapisuje za to skrót SHA-256 użytej łatki (`patch_sha256`) w rekordzie próby w `experiment/data/<seria>/trials.jsonl`, więc wiadomo, która wersja pliku trafiła do próby. Zgodność plików z gałęziami sprawdzono ręcznie 2026-12-08: w próbie na sucho (oba warianty, 38 łatek z plików) każdy diff miał ten sam `git patch-id` co commit na odpowiedniej gałęzi `seed/*`. Pliki są źródłem prawdy dla serii, a gałęzie służą do przeglądu.
- (−) Gałąź bazowa wariantu różni się od tagu czystej wersji o jeden commit (usunięcie `experiment/seed/`). Tag czystej wersji zawiera więc pliki łatek, a gałęzie bazowe nie.
- (−) **Pliki łatek na `main` widzi bramka sekretów.** Workflow `devsecops-ci` działa na pushu i pull requeście do `main` (ADR-0054), a Gitleaks skanuje commity z zakresu przebiegu (ADR-0044). Commit, który doda plik łatki GT-02 (fikcyjny sekret JWT), może więc zatrzymać bramkę `secrets` na `main`. Pozostałe skanery repozytorium mają zakres `app/` (Semgrep, Bandit) albo `infra/terraform` i `app/Dockerfile` (Checkov, Trivy config, hadolint), więc pliki w `experiment/seed/` są poza ich zakresem. Rozwiązanie: [ADR-0056](0056-latka-gt02-generowana-skryptem.md). Łatki GT-02 nie ma w `experiment/seed/`, bo zmianę generuje skrypt nakładania. Pozostałe pliki `.patch` nie zawierają sekretów. Gitleaks z obrazu potoku, uruchomiony lokalnie w trybie `git` na commicie z 22 plikami i skryptem, nie zgłosił nic (2026-12-08). Potwierdzone w CI: w pull requeście #62, który dodaje `experiment/seed/`, bramka `secrets` przeszła (przebieg `devsecops-ci` 48028415322, 2026-12-08).
- (−) Gałęzie `seed/*` nie uruchamiają CI same: workflow startuje tylko na pushu i pull requeście do `main` i `exp/variant-*`. Sprawdzenie łatki w CI wymaga pull requesta. Taki pull request do `main` przechodzi przez bramki wariantu B, więc w praktyce lokalne `uv run pytest`, `ruff check` i `ruff format --check` (P3) są główną kontrolą łatki przed serią.
- Łatki GT-15–17 mają po dwa pliki, osobno dla wariantu A (`baseline-ci.yml` z tagu `pipeline-a-v1`) i wariantu B (`devsecops-ci.yml`). Nazewnictwo (2026-12-08): przyrostek wariantu `-a` albo `-b`, czyli gałęzie `seed/GT-15-a`, `seed/GT-15-b` i pliki `experiment/seed/GT-15-a.patch`, `experiment/seed/GT-15-b.patch` (tak samo GT-16 i GT-17). Gałęzie `-a` wychodzą od tagu `pipeline-a-v1`, a gałęzie `-b` od `main`. Skrypt nakładania wybiera plik `<ID>-<wariant>.patch` według argumentu `--variant`. Pozostałe pozycje mają jeden plik `GT-xx.patch` dla obu wariantów. Razem w `experiment/seed/` są 22 pliki: 16 wspólnych i 6 dla GT-15–17, bez GT-02 (ADR-0056).

## Źródła

- Materiał wewnętrzny: `experiment/PROTOCOL.md` (P1, P3, 3.1, 4.1, K1, K5), `.github/workflows/devsecops-ci.yml` (wyzwalacze i zakresy skanerów, stan z `pipeline-b-v1`, sprawdzone 2026-12-01), ADR-0041, ADR-0044, ADR-0052, ADR-0054.
- Uzupełnienie 2026-12-08: `experiment/seed/apply_seed.py` (wybór pliku łatki, rekord próby), próba na sucho w tymczasowym klonie ([dziennik 2026-12-08](../log/2026-12-08.md)).
- Źródeł zewnętrznych nie użyto.
