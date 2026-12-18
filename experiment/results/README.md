# Wyniki eksperymentu

| Plik | Zawartość | Zadanie |
|---|---|---|
| [`A/`](A/README.md), [`B/`](B/README.md) | seria skuteczności i audyt po wdrożeniu, zestawienie dla wariantu | E09-02, E09-03 |
| [`timings.csv`](timings.csv) | czasy wszystkich przebiegów serii czasowej (dane do M4 i M5) | E09-04 |
| [`triage.csv`](triage.csv) | klasyfikacja zgłoszeń wariantu B (dane do M6 i M9) | E09-05 |
| [`compliance.md`](compliance.md), [`compliance.csv`](compliance.csv) | zgodność wariantów A i B ze standardami: oceny, dowody i M7 | E09-06 |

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

## `triage.csv`

**Stan: klasyfikacja zatwierdzona przez autora 2026-12-19.** Klasy i uzasadnienia zaproponował agent. Autor przyjął je bez zmian na podstawie zestawienia: 33 zgłoszenia wątpliwe w 6 grupach, pozostałe łącznie, bez omawiania wiersz po wierszu. Do wyników końcowych wchodzi klasyfikacja po ponownej, ślepej ocenie (`docs/metodyka.md`, p. 4.5, TN4), najwcześniej 2027-01-02.

Jeden wiersz na unikalne zgłoszenie (narzędzie, reguła, lokalizacja), razem 274. Zasady: [`docs/metodyka.md`](../../docs/metodyka.md), p. 3.3.

| Kolumna | Znaczenie |
|---|---|
| `status` | `blocking`: zatrzymało próbę (zbiór Z, 171); `excepted`: ponad progiem, ale na liście wyjątków (101); `audit`: tylko w audycie po wdrożeniu (2). Do M6 wchodzi tylko `blocking` |
| `location` | plik i funkcja, plik i blok Terraform, pakiet i wersja, ścieżka URL albo sam plik |
| `trials`, `records` | próby B ze zgłoszeniem (`control` to przebieg kontrolny czystej wersji) i liczba rekordów w `findings.json` |
| `audit` | etapy audytu (`clean`, `agg-a`, `agg-b`) z tym samym zgłoszeniem |
| `gate_key` | jednostka liczona przez bramkę (ADR-0053, R5) |
| `class`, `item` | `Z_kat` z pozycją katalogu, `Z_poza` albo `Z_FP` |
| `doubtful` | `yes` przy wątpliwych; w wariancie pesymistycznym liczą się jako fałszywe alarmy |
| `justification` | uzasadnienie klasy |

Zgłoszeń poniżej progu (228 w przebiegu kontrolnym) nie klasyfikujemy, bo są poza zakresem M6.

| Zbiór | Zgłoszenia | Z_kat | Z_poza | Z_FP | Wątpliwe | Precyzja | Pesymistycznie |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Z, blokujące (M6)** | 171 | 171 | 0 | 0 | 0 | **100%** | **100%** |
| Z bez GT-08 | 41 | 41 | 0 | 0 | 0 | 100% | 100% |
| Z po kluczu bramki | 88 | 88 | 0 | 0 | 0 | 100% | 100% |
| Wyjątki czystej wersji | 75 | 0 | 41 | 34 | 33 | 54,7% | 41,3% |
| w tym bez skanu obrazu | 46 | 0 | 12 | 34 | 33 | 26,1% | 4,3% |
| Wszystkie wyjątki | 101 | 0 | 67 | 34 | 33 | 66,3% | 56,4% |
| Blokujące i wszystkie wyjątki | 272 | 171 | 67 | 34 | 33 | 87,5% | 83,8% |

**Jak czytać M6 = 100%.** Wynik opisuje potok po dostrojeniu. Czystą wersję doprowadzono przed serią do zera blokad, a każda próba dodaje jedną podatność, więc fałszywy alarm mógłby powstać tylko w zmienionym miejscu. Koszt fałszywych alarmów widać w wyjątkach czystej wersji, które trzeba było przejrzeć wcześniej. 130 ze 171 zgłoszeń to jedna pozycja (GT-08).

Wszystkie wyjątki obejmują też 26 zgłoszeń glibc ze starszego obrazu próby GT-08. Te same CVE są w czystej wersji, więc nie są trafieniem GT-08.

Numery CWE przy zgłoszeniach Checkov i Trivy config przypisał agent. TODO: zweryfikować w bazie MITRE (CWE-778, CWE-923).

Sprawdzenie pokrycia danych i przeliczenie wyników (katalog główny repozytorium):

```powershell
uv run --no-project python -I experiment/scripts/triage.py summary experiment/data/eff-v1 48157746542 experiment/results/triage.csv
```

Pusty arkusz do ponownej, ślepej klasyfikacji (TN4) tworzy `triage.py extract` z nową ścieżką pliku.
