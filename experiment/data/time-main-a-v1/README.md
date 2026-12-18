# Seria czasowa `time-main-a-v1` (wyzwalacz main, wariant A)

Część main serii czasowej według [`PROTOCOL.md`](../../PROTOCOL.md), sekcja 2: czysta wersja, push pustego commita na `exp/variant-a`, pełny potok i wdrożenie na EC2. 1 przebieg rozgrzewkowy i 20 pomiarowych, 2026-12-18, od 19:29 do 20:27 UTC, w oknie AWS opisanym w [`okno-aws.md`](../../okno-aws.md). Porównanie z wariantem B jest w [`../time-main-b-v1/README.md`](../time-main-b-v1/README.md).

## Pliki

| Plik | Zawartość |
| :--- | :--- |
| `manifest.csv` | lista 21 udanych przebiegów |
| `series.jsonl` | dziennik `run_timing_series.py`: każde wypchnięcie i wynik, także 2 przebiegi nieudane |
| `raw/`, `runs.csv`, `jobs.csv`, `steps.csv` | odpowiedzi API i czasy z `collect_timings.py` |
| `failed-runs/<run_id>/` | archiwa przebiegów nieudanych (poza wynikami) |
| `resume_series.sh` | wznawianie serii po jednej z dwóch znanych awarii sieci (użyte od pomiaru 13; także w serii B) |

Czas wdrożenia na instancji: [`../deployments/i-0ceacb46ffb8329b4.log`](../deployments/i-0ceacb46ffb8329b4.log).

## Zakłócenia

Między 19:57 a 20:11 UTC seria stanęła trzy razy przez problemy z połączeniem do GitHuba. Strona statusu GitHuba nie pokazywała wtedy awarii.

| Pomiar | Przebieg | Co się stało | Postępowanie |
| :--- | :--- | :--- | :--- |
| 11 | 50376671705 | `build`: `checkout` trzy razy nie połączył się z `github.com:443` | powtórzony jako 50376979200 (PROTOCOL 2.3, zasada 5) |
| 13 | 50377837840 | `lint`: ta sama przyczyna | powtórzony jako 50378177292 |
| przed 15 | – | `git ls-remote` z komputera autora: HTTP 503 | wznowienie bez powtarzania, żaden commit nie był wypchnięty |

W udanych przebiegach zostały w danych cztery wydłużone kroki:

| Pomiar | T_czek | Krok | Przyczyna |
| ---: | ---: | :--- | :--- |
| 2 | 98 s | `build`, `checkout`: 32 s zamiast 2 s | ponowne próby połączenia z GitHubem (log) |
| 3 | 129 s | `build`, `Push image`: 67 s zamiast 11,5 s | nieustalona |
| 11 | 72 s | `lint`, `checkout`: 25 s zamiast 2 s | ponowne próby połączenia; `lint` biegnie równolegle z dłuższym `test` |
| 20 | 132 s | `build`, `Push image`: 70 s zamiast 11,5 s | nieustalona |

Żadnego udanego przebiegu nie usunięto. Mediana jest na te wartości odporna, p90 nie.

## Warunki

- Baza: `exp/variant-a` = `5b4586e`; puste commity mają drzewo bazy (`fbe7a94`).
- Wszystkie 21 przebiegów: `success`, próba 1, 3 joby. Obraz runnera `ubuntu-24.04` `20261129.29.1` we wszystkich 63 jobach. Chmura: Azure 43, AWS 20 (TN2).
- Wszystkie pomiary na jednej instancji. Port 80 dostępny tylko dla adresu autora.
