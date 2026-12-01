# 0055. Łatki katalogu: gałęzie `seed/GT-xx` i pliki `.patch` w `experiment/seed/`, bez plików łatek na gałęziach bazowych wariantów

- **Status:** przyjęty; GT-02 zastąpiony przez [0056](0056-latka-gt02-generowana-skryptem.md)
- **Data:** 2026-12-01 (decyzje autora z 2026-10-30)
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
- (−) Dwie kopie każdej łatki (gałąź i plik). Skrypt nakładania powinien sprawdzać, czy pliki `.patch` odpowiadają gałęziom `seed/*`. TODO: zweryfikować przy skrypcie (E04-04).
- (−) Gałąź bazowa wariantu różni się od tagu czystej wersji o jeden commit (usunięcie `experiment/seed/`). Tag czystej wersji zawiera więc pliki łatek, a gałęzie bazowe nie.
- (−) **Pliki łatek na `main` widzi bramka sekretów.** Workflow `devsecops-ci` działa na pushu i pull requeście do `main` (ADR-0054), a Gitleaks skanuje commity z zakresu przebiegu (ADR-0044). Commit, który doda plik łatki GT-02 (fikcyjny sekret JWT), może więc zatrzymać bramkę `secrets` na `main`. Pozostałe skanery repozytorium mają zakres `app/` (Semgrep, Bandit) albo `infra/terraform` i `app/Dockerfile` (Checkov, Trivy config, hadolint), więc pliki w `experiment/seed/` są poza ich zakresem. Sposób rozwiązania: TODO: decyzja autora przed dodaniem plików łatek na `main` (np. wyjątek według ADR-0052, co zmienia konfigurację zamrożoną w `pipeline-b-v1`, albo inna droga dodania pliku łatki GT-02).
- (−) Gałęzie `seed/*` nie uruchamiają CI same: workflow startuje tylko na pushu i pull requeście do `main` i `exp/variant-*`. Sprawdzenie łatki w CI wymaga pull requesta. Taki pull request do `main` przechodzi przez bramki wariantu B, więc w praktyce lokalne `uv run pytest`, `ruff check` i `ruff format --check` (P3) są główną kontrolą łatki przed serią.
- Łatki GT-15–17 mają po dwa pliki, osobno dla wariantu A (`baseline-ci.yml` z tagu `pipeline-a-v1`) i wariantu B (`devsecops-ci.yml`). Nazewnictwo plików i gałęzi tych łatek: TODO: ustalić przy przygotowaniu łatek (E04-04).

## Źródła

- Materiał wewnętrzny: `experiment/PROTOCOL.md` (P1, P3, 3.1, 4.1, K1, K5), `.github/workflows/devsecops-ci.yml` (wyzwalacze i zakresy skanerów, stan z `pipeline-b-v1`, sprawdzone 2026-12-01), ADR-0041, ADR-0044, ADR-0052, ADR-0054.
- Źródeł zewnętrznych nie użyto.
