<!-- Plik generowany przez experiment/scripts/analyze_hypotheses.py. Nie edytuj ręcznie. -->
# Rozstrzygnięcie hipotez

Reguły: `docs/metodyka.md`, p. 4.3. Szczegóły: [skuteczność](effectiveness/effectiveness.md), [czasy](timings/timings.md), [precyzja](precision/precision.md), [zgodność](compliance/compliance.md).

| Hipoteza | Pytanie | Wynik | Próg | Rozstrzygnięcie | Stan |
| :--- | :--- | :--- | :--- | :--- | :--- |
| H1 | RQ1 | zatrzymane 15/19 (78,9%) | ≥ 16/19 (80%) | **odrzucona** | końcowy |
| H2a | RQ2 | mediana T_czek(B, PR) 223 s, 95% CI 216–229 s | górna granica CI ≤ 600 s | **potwierdzona** | końcowy |
| H2b | RQ2 | M6 100%, pesymistycznie 100% (\|Z\| = 171) | oba ≥ 50% | **potwierdzona** | roboczy do ślepej klasyfikacji (TN4) |
| H3a | RQ3 | MUST 6/7 (85,7%), SHOULD 23/50 (46%) | MUST ≥ 80% i SHOULD ≥ 50% | **odrzucona** | końcowy |
| H3b | RQ3 | SLSA Build L2, z zastrzeżeniem do SLSA-0 | ≥ L2 | **potwierdzona** | końcowy |

## Przedział Cloppera-Pearsona dla H1

Przedział **nie rozstrzyga H1**. Tabela sprawdza uzasadnienie z p. 4.3 metodyki: reguła oparta na dolnej granicy dwustronnego 95% CI wymagałaby 20/20 przy pełnym katalogu i 19/19 bez GT-16, a pułap wynosi 17/20 i 16/19.

| Wynik | Dolna granica 95% CI | Górna granica | p (test dwumianowy, H0: ≤ 80%) |
| :--- | ---: | ---: | ---: |
| 17/20 | 62,1% | 96,8% | 0,411 |
| 20/20 | 83,2% | 100% | 0,012 |
| 15/19 | 54,4% | 93,9% | 0,673 |
| 16/19 | 60,4% | 96,6% | 0,455 |
| 19/19 | 82,4% | 100% | 0,014 |
