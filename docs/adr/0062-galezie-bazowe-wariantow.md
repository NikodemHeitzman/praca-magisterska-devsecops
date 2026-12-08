# 0062. Gałęzie bazowe wariantów eksperymentu

- **Status:** przyjęty (2026-12-08)
- **Data:** 2026-12-08
- **Decydujący:** autor pracy
- **Powiązane:** E09-01, ADR-0041, ADR-0043, ADR-0054, ADR-0055, `experiment/PROTOCOL.md` (sekcja 0 zasada 3, P1, P3, K2, K8), `experiment/seed/README.md` (sekcja „Gałęzie bazowe”), `docs/log/2026-12-08.md` (sesja 4)

## Kontekst

Protokół (sekcja 0, zasada 3; P3) przewiduje dwie gałęzie bazowe `exp/variant-a` i `exp/variant-b` z tą samą czystą aplikacją i workflow tylko swojego wariantu. Od nich skrypt `apply_seed.py` tworzy gałęzie prób. Elementy wejściowe są zamrożone tagami: czysta wersja `exp-clean-v1` (E04-04), wariant A `pipeline-a-v1` (ADR-0041), wariant B `pipeline-b-v2` (ADR-0054, P8). W `exp-clean-v1` katalog `.github/` jest identyczny z `pipeline-b-v2`, a katalog `experiment/seed/` z łatkami musi z gałęzi bazowych zniknąć osobnym commitem, takim samym w obu wariantach (ADR-0055). Gałąź `exp/variant-b` ma już ruleset `exp-variant-b` (wymagane checki bramek, obejście dla roli admina), a dla `exp/variant-a` rulesetu nie było. Do ustalenia było:

- co w `exp/variant-a` zastępuje `.github/` wariantu B,
- jak zbudować gałęzie (polecenia czy skrypt),
- czy `exp/variant-a` dostaje ochronę gałęzi.

## Czynniki decyzyjne

- zgodność z tagami zamrożenia i z ADR-0055,
- łatwość sprawdzenia K2 (różnica A/B tylko w krokach bezpieczeństwa) i K8 (te same ustawienia repozytorium),
- identyczna aplikacja w obu wariantach,
- odtwarzalność przy małym nakładzie (operacja jednorazowa),
- realizm repozytorium wariantu A.

## Rozważane opcje

**Zawartość `.github/` w `exp/variant-a`:**

1. cały katalog `.github/` w stanie z `pipeline-a-v1`
2. tylko `.github/workflows/` z `pipeline-a-v1` (zakres zamrożenia ADR-0041), reszta `.github/` jak w B

**Sposób budowy:**

1. wspólny commit usuwający `experiment/seed/` (jeden obiekt w obu wariantach), `exp/variant-b` = ten commit, `exp/variant-a` = ten commit + commit z `.github/` wariantu A; polecenia i kontrole w `experiment/seed/README.md`
2. skrypt `make_base_branches.py` (biblioteka standardowa) z trybem `--check`

**Ochrona `exp/variant-a`:**

1. ruleset jak `exp-variant-b` (bez usuwania i force push, PR, obejście dla admina), wymagane tylko checki `lint`, `test`, `build`
2. brak rulesetu

## Decyzja

Wybrano **cały `.github/` z `pipeline-a-v1` w `exp/variant-a`, wspólny commit z poleceniami w README i ruleset `exp-variant-a` z checkami `lint`, `test`, `build`**. Powody autora (2026-12-08):

| Decyzja | Odrzucone | Powody autora |
|---|---|---|
| Cały `.github/` z `pipeline-a-v1` | tylko `.github/workflows/` | wariant A bez śladów B, prosta kontrola K2, zgodność z tagiem |
| Wspólny commit + polecenia w README | skrypt `make_base_branches.py` | operacja jednorazowa, ta sama aplikacja w A i B, odtwarzalność z README, zgodność z ADR-0055 |
| Ruleset `exp-variant-a` z `lint`, `test`, `build` | brak rulesetu | K8: te same ustawienia, bez bramek bezpieczeństwa, realizm |

Szczegóły wykonania (agent): commity powstają na tymczasowym indeksie Gita (`read-tree`, `commit-tree`), bez drzewa roboczego, więc `core.autocrlf` nie zmienia plików. Ruleset `exp-variant-a` jest plikiem `infra/github/rulesets/variant-a.json` i trafia na platformę przez `infra/github/settings.sh apply` (ADR-0043).

## Konsekwencje

- (+) Różnica między gałęziami bazowymi jest tylko w `.github/`. Identyfikatory drzew `.github/` są równe tagom (`exp/variant-a:.github` = `pipeline-a-v1:.github`, `exp/variant-b:.github` = `pipeline-b-v2:.github`), a drzewo `app/` jest jedno dla `exp-clean-v1` i obu gałęzi.
- (+) Gałąź B to dokładnie `exp-clean-v1` bez `experiment/seed/`, więc wariant B w serii jest tym, co przeszło CI w PR #62.
- (−) Z wariantu A znikają też pliki, które nie są kontrolami bezpieczeństwa w potoku: `.github/dependabot.yml` i `.github/CODEOWNERS`. Dependabot i tak aktualizuje tylko `main`, a przegląd właściciela kodu nie jest wymagany w żadnym rulesecie, więc nie zmienia to działania gałęzi.
- (−) Poza `.github/` w wariancie A zostają pliki czytane tylko przez potok B (`semgrep-rules/`, `experiment/scripts/aggregate_findings.py`). Potok A ich nie używa.
- (−) Ruleset wymaga pull requestu także na gałęziach bazowych. Seria czasowa wypycha puste commity bezpośrednio (PROTOCOL 2.2), co działa tylko dzięki obejściu dla roli admina w obu rulesetach. Do opisania w protokole przy poprawkach z pilotażu (E09-01).
- Wypchnięcie gałęzi bazowych uruchamia potok wariantu na pushu i publikuje obraz pod tagiem gałęzi. Te przebiegi są przebiegami kontrolnymi pilotażu, nie danymi serii.

## Weryfikacja (2026-12-08, przed wypchnięciem)

- Drzewa: `exp/variant-a:.github` = `pipeline-a-v1:.github` (`665c013`), `exp/variant-b:.github` = `pipeline-b-v2:.github` (`d21a4e2`), `app/` w `exp-clean-v1` i obu gałęziach = `11a5e9a`.
- `git diff exp/variant-a exp/variant-b -- . ':!.github'` pusty; `exp-clean-v1` → `exp/variant-b` zmienia tylko `experiment/seed/` (24 pliki).
- K2 (porównanie workflow po YAML-u): joby `lint` i `test` identyczne. Job `build` w B ma te same kroki budowy, logowania, publikacji i wylogowania co A; różni się tylko dodatkami bezpieczeństwa: `docker save` obrazu do skanów i DAST w kroku budowy, kroki skanu Trivy, raportów i bramki, uprawnienie `security-events: write` (SARIF) i limit czasu 20 zamiast 15 minut. Wyzwalacze i `runs-on` są takie same. Limit czasu nie jest krokiem bezpieczeństwa, ale wynika z dodanych skanów; do opisu przy K2 w pilotażu.

## Źródła

Materiał wewnętrzny: `experiment/PROTOCOL.md`, ADR-0041, ADR-0043, ADR-0054, ADR-0055, `docs/ustawienia-github.md`.
