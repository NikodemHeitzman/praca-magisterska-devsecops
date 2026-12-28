<!-- Plik generowany przez experiment/scripts/analyze_timings.py. Nie edytuj ręcznie. -->
# Czas wykonania potoku: M4, M5 i H2a

Po 20 przebiegów pomiarowych na każdą parę (wariant, wyzwalacz), czasy w sekundach. Definicje: `docs/metodyka.md`, p. 3.2. Metody: p. 4.3 i 4.4.

## M4: czas potoku

| Miara | Wyzwalacz | Wariant | Mediana | 95% CI mediany | p90 | Min | Max |
| :--- | :--- | :--- | ---: | :--- | ---: | ---: | ---: |
| T_czek | PR | A | 64 | 58–67 | 71 | 55 | 72 |
| T_czek | PR | B | 223 | 216–229 | 235,8 | 210 | 245 |
| T_czek | main | A | 77 | 73–79 | 101,1 | 67 | 132 |
| T_czek | main | B | 259,5 | 255–271 | 281,5 | 238 | 294 |
| T_wyk | PR | A | 62 | 57–65 | 69 | 53 | 70 |
| T_wyk | PR | B | 221 | 214–227 | 233,9 | 209 | 243 |
| T_wyk | main | A | 75 | 71–77 | 99,1 | 65 | 130 |
| T_wyk | main | B | 257,5 | 253–269 | 279,6 | 236 | 292 |
| kolejka pierwszego joba | PR | A | 2 | 2–2 | 2 | 1 | 3 |
| kolejka pierwszego joba | PR | B | 2 | 2–2 | 2 | 1 | 2 |
| kolejka pierwszego joba | main | A | 2 | 2–2 | 2 | 2 | 2 |
| kolejka pierwszego joba | main | B | 2 | 2–2 | 2 | 1 | 2 |

Przedział ufności mediany to statystyki pozycyjne x(6) i x(15), pokrycie 95,9%. p90 z interpolacją liniową (typ 7).

**H2a: potwierdzona.** Mediana T_czek(B, PR) wynosi 223 s (3,72 min), 95% CI 216–229 s, a próg to 600 s (10 min).

![Rozkład czasów](fig-boxplot.svg)

![Czasy w kolejności wykonania](fig-run-order.svg)

## M5: narzut wariantu B na T_wyk

| Wyzwalacz | Mediana A | Mediana B | Δ | Δ% | Przesunięcie HL | 95% CI | U | p | A12 |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- | ---: | ---: | ---: |
| PR | 62 | 221 | 159 | 256% | 160 (2,67 min) | 155–166 | 400 | < 0,001 | 1 |
| main | 75 | 257,5 | 182,5 | 243% | 183 (3,05 min) | 175–190 | 400 | < 0,001 | 1 |

HL: estymator Hodgesa-Lehmanna, czyli mediana wszystkich różnic B − A. p: dwustronny test Manna-Whitneya z poprawką na wartości powtarzające się. A12: prawdopodobieństwo, że przebieg B trwa dłużej niż przebieg A.

## Co wyznacza czas potoku

Łańcuch jobów, który kończył przebieg jako ostatni:

| Wyzwalacz | Wariant | Łańcuch | Przebiegi |
| :--- | :--- | :--- | ---: |
| PR | A | test → build | 20/20 |
| PR | B | test → build → dast → report | 20/20 |
| main | A | test → build | 20/20 |
| main | B | test → build → dast → attest → verify | 20/20 |

Mediana czasu jobów. Joby działają częściowo równolegle, więc ich czasy nie sumują się do T_wyk:

| Job | PR, A | PR, B | main, A | main, B |
| :--- | ---: | ---: | ---: | ---: |
| `dast` | – | 94,5 | – | 95,5 |
| `iac` | – | 64,5 | – | 66 |
| `build` | 18 | 61 | 31 | 72,5 |
| `sast` | – | 61 | – | 58,5 |
| `test` | 41 | 41 | 40 | 40 |
| `sca` | – | 27 | – | 29 |
| `sbom` | – | 19 | – | 17 |
| `secrets` | – | 18 | – | 18,5 |
| `report` | – | 16 | – | 16,5 |
| `workflow-lint` | – | 16 | – | 15 |
| `lint` | 9,5 | 9,5 | 10 | 9 |
| `attest` | – | – | – | 21,5 |
| `verify` | – | – | – | 20,5 |

![Przebieg potoku B dla PR](fig-jobs-b-pr.svg)

Na wykresie pasek zaczyna się w medianie startu joba. Wewnątrz paska czas jest pogrupowany według rodzaju pracy, a nie w kolejności kroków.

## Na co idzie czas

Suma czasu wszystkich jobów przebiegu według rodzaju pracy (mediana z 20 przebiegów). To czas pracy runnerów, a nie czas oczekiwania. Mediany kolumn nie muszą sumować się do mediany „razem”.

| Wyzwalacz | Wariant | przygotowanie i zamknięcie joba | pobranie narzędzi i baz | kontrola bezpieczeństwa | publikacja raportów | budowa, start i testy aplikacji | razem |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| PR | A | 22,5 | 0 | 0 | 0 | 45 | 69 |
| PR | B | 89,5 | 129,5 | 68,5 | 61 | 85 | 431,5 |
| main | A | 23 | 0 | 0 | 0 | 58 | 82,5 |
| main | B | 102 | 129,5 | 94 | 59 | 97 | 483,5 |

Czas samego narzędzia w wariancie B, bez jego pobrania, bramki i wysłania raportu. API podaje czasy kroków w pełnych sekundach, więc 0 oznacza krok krótszy niż około 1 s:

| Narzędzie | Job | PR, mediana | PR, max | main, mediana | main, max |
| :--- | :--- | ---: | ---: | ---: | ---: |
| OWASP ZAP | `dast` | 19 | 20 | 19 | 21 |
| Semgrep | `sast` | 12,5 | 19 | 12 | 18 |
| pip-audit | `sca` | 7 | 14 | 7 | 14 |
| Trivy (obraz) | `build` | 3 | 7 | 2 | 4 |
| Checkov | `iac` | 2,5 | 4 | 3 | 4 |
| Trivy (IaC) | `iac` | 2,5 | 4 | 2 | 3 |
| Syft | `sbom` | 2 | 3 | 2 | 3 |
| zizmor | `workflow-lint` | 2 | 2 | 2 | 2 |
| Gitleaks | `secrets` | 0,5 | 1 | 1 | 1 |
| Bandit | `sast` | 0,5 | 1 | 0 | 1 |
| actionlint | `workflow-lint` | 0,5 | 1 | 0,5 | 1 |
| hadolint | `iac` | 0 | 1 | 0 | 2 |

## Warunki: chmura i obraz runnera (TN2)

Wersja obrazu runnera we wszystkich liczonych jobach: `20261129.29.1`. Udział chmur wśród jobów:

| Wyzwalacz | Wariant | Joby | AWS | Azure |
| :--- | :--- | ---: | ---: | ---: |
| PR | A | 60 | 19 (32%) | 41 (68%) |
| PR | B | 220 | 75 (34%) | 145 (66%) |
| main | A | 60 | 18 (30%) | 42 (70%) |
| main | B | 260 | 86 (33%) | 174 (67%) |

Czas jobów wspólnych dla A i B według chmury, opisowo. Grupy są małe, więc różnic między chmurami nie testujemy:

| Wyzwalacz | Job | Wariant | AWS, mediana (n) | Azure, mediana (n) |
| :--- | :--- | :--- | ---: | ---: |
| PR | `build` | A | 20 (7) | 17 (13) |
| PR | `build` | B | 59,5 (6) | 61,5 (14) |
| PR | `lint` | A | 13 (7) | 9 (13) |
| PR | `lint` | B | 13 (7) | 8 (13) |
| PR | `test` | A | 43 (5) | 40 (15) |
| PR | `test` | B | 42,5 (8) | 40,5 (12) |
| main | `build` | A | 32,5 (6) | 31 (14) |
| main | `build` | B | 72,5 (8) | 73 (12) |
| main | `lint` | A | 12 (7) | 9 (13) |
| main | `lint` | B | 11,5 (4) | 9 (16) |
| main | `test` | A | 41 (5) | 39 (15) |
| main | `test` | B | 42,5 (2) | 39,5 (18) |
