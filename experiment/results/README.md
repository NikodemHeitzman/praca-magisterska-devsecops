# Wyniki eksperymentu

| Plik | Zawartość | Zadanie |
|---|---|---|
| [`A/`](A/README.md), [`B/`](B/README.md) | seria skuteczności i audyt po wdrożeniu, zestawienie dla wariantu | E09-02, E09-03 |
| [`timings.csv`](timings.csv) | czasy wszystkich przebiegów serii czasowej (dane do M4 i M5) | E09-04 |

## `timings.csv`

Jeden wiersz na przebieg, razem 84: dla każdej pary (wariant, wyzwalacz) 1 przebieg rozgrzewkowy i 20 pomiarowych. **Do wyników wchodzą tylko wiersze z `role=measure`** (80).

Plik łączy `runs.csv` z trzech serii bez zmiany wartości. Opis serii, warunków i zakłóceń: [`time-pr-v1`](../data/time-pr-v1/README.md), [`time-main-a-v1`](../data/time-main-a-v1/README.md), [`time-main-b-v1`](../data/time-main-b-v1/README.md).

| Kolumna | Znaczenie |
|---|---|
| `series` | katalog serii w `experiment/data/` |
| `variant`, `trigger`, `seq`, `role` | wariant (`A`, `B`), wyzwalacz (`pr`, `main`), numer kolejny, `warmup` albo `measure` |
| `t_wait_s` | T_czek w sekundach, z kolejką do runnera (M4, reguła H2a) |
| `t_exec_s` | T_wyk w sekundach, bez kolejki pierwszego joba (M5) |
| `first_job_queue_s` | kolejka pierwszego joba w sekundach |
| `jobs_counted` | liczba liczonych jobów, bez pominiętych |
| pozostałe | identyfikacja przebiegu i znaczniki czasu z GitHub API, jak w `runs.csv` |

Wzory: [`docs/metodyka.md`](../../docs/metodyka.md), p. 3.2. Czasy jobów i kroków oraz dane o runnerach są w `jobs.csv` i `steps.csv` każdej serii.

Plik generuje [`build_timings.py`](../scripts/build_timings.py) (katalog główny repozytorium):

```powershell
uv run --no-project python -I experiment/scripts/build_timings.py experiment/results/timings.csv experiment/data/time-pr-v1 experiment/data/time-main-a-v1 experiment/data/time-main-b-v1
```

Skrypt nie zapisuje pliku, jeśli dane nie spełniają protokołu: przebieg nieudany albo ponowiony, powtórzony identyfikator, brak pomiaru, niezgodność z `manifest.csv` albo ze znacznikami czasu.

**Ograniczenie:** serie PR są przeplatane (A, B, A, B…), a serie main szły kolejno, najpierw A, potem B (`PROTOCOL.md`, 2.4). Trzy przebiegi main przerwane przez sieć (2 w A, 1 w B) powtórzono. Nie ma ich w tabeli, archiwa są w `failed-runs/` obu serii.
