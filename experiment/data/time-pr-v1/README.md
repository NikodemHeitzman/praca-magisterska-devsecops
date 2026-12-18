# Seria czasowa `time-pr-v1` (wyzwalacz PR)

Część PR serii czasowej według [`PROTOCOL.md`](../../PROTOCOL.md), sekcja 2: czysta wersja aplikacji, 1 przebieg rozgrzewkowy i 20 pomiarowych na wariant. Wykonana 2026-12-18 od 16:36 do 18:31 UTC (ok. 1 h 54 min). Dostarcza M4 i M5 dla wyzwalacza PR. Części `main` (`time-main-a-v1`, `time-main-b-v1`) powstaną w oknie AWS (decyzja D3 z E09-02).

## Pliki

| Plik | Zawartość |
| :--- | :--- |
| `manifest.csv` | lista 42 przebiegów (wariant, numer kolejny, rola) |
| `series.jsonl` | dziennik `run_timing_series.py`: każde wypchnięcie i wynik |
| `raw/` | odpowiedzi API (przebieg, joby próby 1) i dane runnerów z logów jobów |
| `runs.csv`, `jobs.csv`, `steps.csv` | czasy z `collect_timings.py` |
| `conditions.csv` | dla każdego przebiegu B: baza Trivy i zestaw reguł Semgrep, odczytane z artefaktów `image-scan-reports` i `sast-reports` |

Polecenia (katalog główny repozytorium):

```powershell
uv run --no-project python -I experiment/scripts/run_timing_series.py --series time-pr-v1 --trigger pr --variants A B
uv run --no-project python -I experiment/scripts/collect_timings.py experiment/data/time-pr-v1/manifest.csv
```

## Warunki i kontrola danych

- Gałęzie bazowe: `exp/variant-a` = `5b4586e`, `exp/variant-b` = `487bf6c`. Puste commity mają drzewa identyczne z bazą (A `fbe7a94`, B `95837f7`).
- Wszystkie 42 przebiegi: `success`, próba 1. Kolejność ABAB… bez wyjątków, odstęp między przebiegami 12–28 s. W oknie serii nie było innych przebiegów w repozytorium.
- W B liczy się 11 jobów. `attest` i `verify` są na PR pominięte, więc nie wchodzą do czasu.
- Wszystkie 294 liczone joby działały na obrazie `ubuntu-24.04` w wersji `20261129.29.1`.
- Chmura runnera (TN2): Azure w 42 z 63 jobów A (67%) i 152 z 231 jobów B (66%), reszta AWS. Przeplatanie wyrównało udziały.
- Baza Trivy z 2026-11-25 (przypięty digest) i zestaw Semgrep `p/default` (1074 reguły, ten sam skrót) bez zmian we wszystkich przebiegach B.
- PR pomiarowe #128 (A) i #129 (B) zamknięte bez scalania, gałęzie usunięte.

## Wyniki opisowe

20 przebiegów pomiarowych na wariant, bez rozgrzewki, w sekundach. Przedział ufności mediany: (x₍₆₎, x₍₁₅₎), pokrycie 95,9% (`docs/metodyka.md`, p. 4.3). p90 z interpolacją liniową (typ 7); metodyka nie wskazuje wariantu kwantyla, więc wybór trzeba zapisać w analizie (TODO).

| Miara | Wariant | Mediana | 95% CI mediany | p90 | Min | Max |
| :--- | :--- | ---: | :--- | ---: | ---: | ---: |
| T_czek | A | 64 | 58–67 | 71,0 | 55 | 72 |
| T_czek | B | 223 | 216–229 | 235,8 | 210 | 245 |
| T_wyk | A | 62 | 57–65 | 69,0 | 53 | 70 |
| T_wyk | B | 221 | 214–227 | 233,9 | 209 | 243 |

- **H2a:** górna granica przedziału dla T_czek(B, PR) to 229 s (3,8 min), poniżej progu 10 min. Reguła potwierdzenia jest spełniona.
- **M5 (PR):** różnica median T_wyk to 159 s (2,65 min), czyli +256%. Test Manna-Whitneya, estymator Hodgesa-Lehmanna i A12 (`docs/metodyka.md`, p. 4.4) policzymy w analizie.
- Kolejka pierwszego joba: mediana 2 s w obu wariantach.

Mediana czasu jobów (s):

| Job | A | B |
| :--- | ---: | ---: |
| `lint` | 9,5 | 9,5 |
| `test` | 41 | 41 |
| `build` | 18 | 61 |
| `dast` | – | 94,5 |
| `iac` | – | 64,5 |
| `sast` | – | 61 |
| `sca` | – | 27 |
| `sbom` | – | 19 |
| `secrets` | – | 18 |
| `workflow-lint` | – | 16 |
| `report` | – | 16 |

Joby działają częściowo równolegle, więc ich czasy nie sumują się do T_wyk. `lint` i `test` trwają tyle samo w obu wariantach. `build` w B obejmuje też skan obrazu.
