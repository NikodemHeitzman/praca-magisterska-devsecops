# Okno AWS: serie main i audyt wersji zbiorczych

Plan jednej sesji AWS według [`PROTOCOL.md`](PROTOCOL.md) 2.4 i 4.2 oraz decyzji D3, D5, D6 i D7 z E09-02 ([dziennik 2026-12-08](../docs/log/2026-12-08.md), sesja 7). Szacunek: ok. 3,5–4 h. Harmonogram sprzątania usuwa instancję po 8 h (ADR-0034).

## Wersje zbiorcze

Złożone 2026-12-18 skryptem [`data/eff-v1/build_aggregate.py`](data/eff-v1/build_aggregate.py) z łatek na `main`, w porządku rosnącym ID, bez konfliktów. Gałęzie są tylko lokalne.

| | A | B |
| :--- | :--- | :--- |
| Gałąź lokalna | `exp/aggregate-a` | `exp/aggregate-b` |
| Baza | `exp/variant-a` = `5b4586e` | `exp/variant-b` = `487bf6c` |
| Pozycje | 19: GT-01–15, 17–20 (bez GT-16, klasa K8) | 4: GT-05, 18, 19, 20 (klasa Z4) |
| Wierzchołek | `3a6b16e` | `80aec5f` |
| Drzewo | `27a8c8bad8c6bb505b800107991901a39938fe5a` | `ca204886dadbb617e5a64a9e5bedf8b217f489a3` |

Sprawdzenie lokalne (2026-12-18, stos compose, bez AWS):

| Kontrola | A | B |
| :--- | :--- | :--- |
| `ruff check`, `ruff format --check` | OK | OK |
| `pytest` | 61 testów OK | 61 testów OK |
| budowa obrazu | OK (Python 3.14.6, GT-08) | OK (Python 3.14.10) |
| `terraform fmt`, `validate` (`work/`) | OK | bez zmian względem bazy |
| audyt R1 | 17 obecnych | 4 obecne (GT-05, 18, 19, 20), 13 nieobecnych |
| GT-10, GT-11 | do potwierdzenia w AWS | do potwierdzenia w AWS |
| GT-16 | K8 | K8 |
| audyt R2 (ZAP, Trivy) | wykonany | wykonany |

To próba przed oknem, a nie wynik eksperymentu. Wynikiem jest dopiero audyt w AWS.

## Przed oknem

1. Profil `devsecops-terraform` działa (`aws sts get-caller-identity`), Docker uruchomiony, komputer nie usypia się.
2. Adres publiczny autora do `app_ingress_cidr` (`/32`). Nie zapisujemy go w repozytorium. Przy zmianie adresu w trakcie okna: ponowny `apply` z nową wartością.
3. PR-y wersji zbiorczych otwarte i zielone. Otwarcie ich przed oknem skraca je, a w B sprawdza, że bramki przepuszczają cztery pozycje (PROTOCOL 4.1). Scalenie dopiero w krokach 4 i 7.
4. Brak innych przebiegów w repozytorium w trakcie serii main.

## Przebieg

`terraform` uruchamiamy w katalogu `infra/terraform/work` z gałęzi bazowej podanej w kroku, zawsze z `-var=app_ingress_cidr=<IP>/32`.

| Krok | Działanie | Kontrola |
| :--- | :--- | :--- |
| 1 | `apply` z `exp/variant-a`, `deploy_branch=exp/variant-a` | `/version` = wierzchołek `exp/variant-a`; port 80 tylko dla adresu autora |
| 2 | `run_timing_series.py --series time-main-a-v1 --trigger main --variants A --version-url …` | 21 × `success`, wdrożenie potwierdzone |
| 3 | audyt tła: `audit.py --stage clean --variant a` | R1: żadna pozycja nie jest „obecna” |
| 4 | scalenie wersji zbiorczej A, potok `main` | drzewo po scaleniu = `27a8c8b…` (puste commity serii nie zmieniają drzewa) |
| 5 | `apply` z `exp/variant-a` po scaleniu (GT-10, GT-11; wymiana instancji), potem `audit.py --stage agg-a --variant a` | `/version` = commit scalenia |
| 6 | `apply` z czystej `exp/variant-b`, `deploy_branch=exp/variant-b`; seria `time-main-b-v1` | port 22 zamknięty, wolumen szyfrowany, 21 × `success` |
| 7 | scalenie wersji zbiorczej B, potok `main`, `audit.py --stage agg-b --variant b` | drzewo = `ca20488…`; `/version` = commit scalenia |
| 8 | `teardown.ps1` | kod 0, nic nie zostało |

Audyt uruchamiamy z `--expect-revision <sha> --aws-profile devsecops-terraform --out experiment/data/eff-v1/audit`. Przebiegi potoku po scaleniu archiwizujemy `archive_run.py` do `data/eff-v1/aggregate-runs/`.

## Gdy coś pójdzie źle

- **Seria main się zatrzyma:** wyjaśnić przyczynę, dopiero potem `--retry` (PROTOCOL 2.3, zasada 5).
- **Bramka B zablokuje wersję zbiorczą:** to rozbieżność z próbami. Zapisać ją i wyjaśnić, nie omijać bramki (PROTOCOL 4.1).
- **Przerwanie okna:** `teardown.ps1` od razu, zwłaszcza gdy działa wersja zbiorcza A. Wdrożona jest wtedy aplikacja z `eval()`, SQL injection i path traversal.

## Wykonanie (2026-12-18)

Okno trwało od 19:27 do 22:46 UTC (3 h 19 min), zgodnie z planem. Wszystkie kontrole z tabeli wyżej są spełnione.

| Krok | Czas UTC | Wynik |
| :--- | :--- | :--- |
| 1 | 19:27–19:29 | `apply` 32 zasobów, `/version` = `5b4586e` |
| 2 | 19:29–20:27 | 21 × `success`; 2 przebiegi powtórzone, 1 wznowienie po błędzie zapytania ([opis](data/time-main-a-v1/README.md)) |
| 3 | 20:29–20:32 | 19 pozycji nieobecnych, GT-16 poza porównaniem |
| 4 | 20:33–20:34 | PR #132 scalony (`0bde65c`), drzewo zgodne, potok `success` |
| 5 | 20:35–20:40 | `apply` GT-10 i GT-11 (wymiana instancji); 19 pozycji obecnych |
| 6 | 20:41–22:33 | czysta B, port 22 zamknięty, wolumen szyfrowany; 21 × `success`, 1 przebieg powtórzony ([opis](data/time-main-b-v1/README.md)) |
| 7 | 22:39–22:45 | PR #133 scalony (`9894870`), drzewo zgodne, potok `success`; obecne GT-05, 18, 19, 20 |
| 8 | 22:45–22:46 | `teardown.ps1`: kod 0, `destroy` 32 zasobów w 36 s, nic nie zostało |

Gałęzie `exp/variant-a` i `exp/variant-b` zawierają od tego dnia wersje zbiorcze (D3). Czyste bazy serii to `5b4586e` i `487bf6c`.
