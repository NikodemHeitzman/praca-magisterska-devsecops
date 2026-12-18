# Seria czasowa `time-main-b-v1` (wyzwalacz main, wariant B)

Część main serii czasowej według [`PROTOCOL.md`](../../PROTOCOL.md), sekcja 2: czysta wersja, push pustego commita na `exp/variant-b`, pełny potok z atestacją i wdrożenie na EC2. 1 przebieg rozgrzewkowy i 20 pomiarowych, 2026-12-18, od 20:44 do 22:33 UTC, w oknie AWS opisanym w [`okno-aws.md`](../../okno-aws.md).

## Pliki

Jak w [`../time-main-a-v1/README.md`](../time-main-a-v1/README.md), a dodatkowo `conditions.csv`: baza Trivy i zestaw reguł Semgrep każdego przebiegu. Czas wdrożenia na instancji: [`../deployments/i-0d049cc10f3ff900f.log`](../deployments/i-0d049cc10f3ff900f.log).

## Zakłócenia

Pomiar 4 (przebieg 50387862917) skończył się niepowodzeniem w `sast`: `pip` odrzucił pakiet `semgrep 1.185.0`, bo jego suma SHA-256 nie zgadzała się z przypiętą. Sprawdzenie przed powtórzeniem:

- PyPI podaje i serwuje plik zgodny z przypiętą sumą (trzy pobrania),
- błędna suma to suma pierwszych 4 194 304 bajtów z 72 302 138 tego samego pliku, czyli pobranie się urwało, a pakiet nie był podmieniony.

Pomiar powtórzono jako 50388795396 (PROTOCOL 2.3, zasada 5). Nieudany przebieg jest w `failed-runs/`. W logach udanych przebiegów nie ma ponownych prób połączenia z GitHubem. Pomiar 5 (T_czek 294 s, najdłuższy) miał `Push image` 28 s zamiast 11,5 s.

## Warunki

- Baza: `exp/variant-b` = `487bf6c`; puste commity mają drzewo bazy.
- Wszystkie 21 przebiegów: `success`, próba 1, 13 jobów (na main liczą się też `attest` i `verify`). Obraz runnera `ubuntu-24.04` `20261129.29.1` we wszystkich 273 jobach. Chmura: Azure 186, AWS 87 (TN2).
- Baza Trivy z 2026-11-25 i zestaw Semgrep `p/default` (1074 reguły) te same co w `time-pr-v1` i bez zmian w całej serii.

## Wyniki opisowe, A i B

20 przebiegów pomiarowych na wariant, w sekundach. Przedział ufności mediany: (x₍₆₎, x₍₁₅₎), pokrycie 95,9% (`docs/metodyka.md`, p. 4.3). p90 z interpolacją liniową (typ 7), jak w `time-pr-v1` (TODO: zapisać wybór w analizie).

| Miara | Wariant | Mediana | 95% CI mediany | p90 | Min | Max |
| :--- | :--- | ---: | :--- | ---: | ---: | ---: |
| T_czek | A | 77 | 73–79 | 101,1 | 67 | 132 |
| T_czek | B | 259,5 | 255–271 | 281,5 | 238 | 294 |
| T_wyk | A | 75 | 71–77 | 99,1 | 65 | 130 |
| T_wyk | B | 257,5 | 253–269 | 279,6 | 236 | 292 |
| od utworzenia pierwszego joba do wdrożenia | A | 134,5 | – | 152,4 | 119 | 196 |
| od utworzenia pierwszego joba do wdrożenia | B | 267,5 | – | 320,0 | 254 | 323 |

- **M5 (main):** różnica median T_wyk to 182,5 s (3,04 min), czyli +243%. Testy z `docs/metodyka.md`, p. 4.4, policzymy w analizie.
- **Wdrożenie:** czas z `deployments.log`, czyli z zegara instancji. Agent sprawdza rejestr mniej więcej co minutę, więc ten składnik ma rozrzut do ok. 1 min. Różnica median do wdrożenia (133 s) jest mniejsza niż M5. W A agent wdraża po zakończeniu przebiegu, a w B już po atestacji, czasem zanim skończy się `verify`.
- **Kolejność zabezpieczeń w B:** `build` przesuwa tag gałęzi przed końcem pozostałych bramek, ale agent czeka na atestację (ADR-0050). W każdym z 21 przebiegów wdrożenie nastąpiło najwcześniej 12 s po `attest`.
- **Ograniczenie:** serie main szły kolejno, a nie naprzemiennie (PROTOCOL 2.4). Zakłócenia sieci dotknęły głównie A, więc mogły zawyżyć jego p90 i zaniżyć względny narzut B.

Mediana czasu jobów (s):

| Job | A | B |
| :--- | ---: | ---: |
| `lint` | 10 | 9 |
| `test` | 40 | 40 |
| `build` | 31 | 72,5 |
| `dast` | – | 95,5 |
| `iac` | – | 66 |
| `sast` | – | 58,5 |
| `sca` | – | 29 |
| `attest` | – | 21,5 |
| `verify` | – | 20,5 |
| `secrets` | – | 18,5 |
| `sbom` | – | 17 |
| `report` | – | 16,5 |
| `workflow-lint` | – | 15 |

Joby działają częściowo równolegle, więc ich czasy nie sumują się do T_wyk.
