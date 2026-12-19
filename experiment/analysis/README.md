# Analiza wyników (E09-07)

Tabele i wykresy do rozdziału 5, policzone z surowych danych według `docs/metodyka.md`, p. 4. Wszystkie pliki w podkatalogach generują skrypty, więc nie edytujemy ich ręcznie.

| Katalog | Metryki | Skrypty | Stan |
|---|---|---|---|
| [`timings/`](timings/timings.md) | M4, M5, reguła H2a | `analyze_timings.py`, `plot_timings.py` | policzone |
| [`effectiveness/`](effectiveness/effectiveness.md) | M1, M2, M3, M9, reguła H1 (także bez reguł własnych) | `analyze_effectiveness.py`, `plot_effectiveness.py` | policzone; M9 do potwierdzenia po ponownej klasyfikacji (TN4) |
| [`precision/`](precision/precision.md) | M6, reguła H2b | `analyze_precision.py`, `plot_quality.py` | roboczo, do ponownej klasyfikacji (TN4) |
| [`compliance/`](compliance/compliance.md) | M7, M8, reguły H3a i H3b | `analyze_compliance.py`, `plot_quality.py` | policzone |
| [`codeql/`](codeql/codeql.md) | seria porównawcza CodeQL, poza M1 i hipotezami | `analyze_codeql.py` | policzone; ocena trafień zatwierdzona przez autora |
| [`hypotheses.md`](hypotheses.md) | wszystkie hipotezy, granice Cloppera-Pearsona | `analyze_hypotheses.py` | H2b roboczo |

Po ponownej klasyfikacji trzeba uruchomić skrypty jeszcze raz.

Odtworzenie (katalog główny repozytorium, Python 3.14 i uv):

```powershell
uv run --project experiment --locked python experiment/scripts/analyze_timings.py
uv run --project experiment --locked python experiment/scripts/plot_timings.py
uv run --project experiment --locked python experiment/scripts/analyze_effectiveness.py
uv run --project experiment --locked python experiment/scripts/plot_effectiveness.py
uv run --project experiment --locked python experiment/scripts/analyze_precision.py
uv run --project experiment --locked python experiment/scripts/analyze_compliance.py
uv run --project experiment --locked python experiment/scripts/plot_quality.py
uv run --project experiment --locked python experiment/scripts/analyze_hypotheses.py
uv run --project experiment --locked python experiment/scripts/analyze_codeql.py
```

Wykresy są w PDF i SVG (wektorowo). Ponowne uruchomienie w tym samym środowisku daje identyczne pliki.

**Windows ze Smart App Control:** przy pierwszym uruchomieniu system może zablokować pojedyncze biblioteki scipy (`ImportError: DLL load failed`). W dniu 2026-12-19 kolejne uruchomienie przeszło bez zmian w ustawieniach. Ochrony nie wyłączamy. Jeśli blokada nie ustąpi, analizę można uruchomić w kontenerze Dockera.
