# Podrozdział 2.5: lista cytowań do sprawdzenia w źródłach

Agent (Claude Code) 2026-12-19 porównał cytowania z tekstem PDF czterech prac. Wersje i numeracja stron: [`../literature-matrix.md`](../literature-matrix.md). Podstawą tekstu jest luka badawcza z macierzy (p. 3), zaakceptowana przez autora 2026-10-18. Na tablicy nie ma zadania na 2.5.

## Do sprawdzenia przez autora

Trzy miejsca mają w tekście `TODO: autor sprawdza w źródle` (zasada 3 w `Zrodla/_Rdzen.md`):

- [ ] **[@Janczewski2025, s. 83–84]** PDF s. 7–8: ankieta wśród ekspertów, deklaracja o mniejszej liczbie krytycznych podatności na produkcji. Liczby respondentów nie ma w całym artykule (wyszukiwanie w tekście).
- [ ] **[@Cheenepalli2025, streszczenie i rozdz. VI]** PDF s. 1 i 5: 41%, 35%, 12% i zakres 1–5000 pracowników.
- [ ] **[@Janczewski2025, s. 81 i 83]** PDF s. 5 i 7: SP 800-53 i ISO/IEC 27001 (s. 81), SBOM (s. 83).

## Sprawdzone przez agenta

- [x] **[@Cheenepalli2025, rozdz. VI]** Dane deklaratywne mogą zawyżać albo zaniżać wdrożenie i skuteczność; autorzy zalecają m.in. studia przypadków.
- [x] **[@Rajapakse2022, pkt 4.6.1, 4.6.4 i 4.6.6]** Preprint, s. 21–22: niedobór zweryfikowanych narzędzi, wskazówek o szybkości i bezpieczeństwie oraz metryk. Numery punktów według preprintu, jak w 2.1 (decyzja autora z 2026-12-09).
- [x] **[@Alghawli2024]** Odesłanie do 2.3.5. Tekst nie podaje liczby wykrytych podatności (rękopis, s. 18–19).
- [x] „Żadna z czterech prac nie odwołuje się do SP 800-204D ani do SLSA”: wyszukiwanie `800-204` i `SLSA` w czterech PDF-ach, zero trafień.
- [x] Pytania badawcze: `docs/metodyka.md`, p. 2.1.

## Uwagi

- [@Biswas2025] pominięto, bo znany jest tylko abstrakt.
- Ocena agenta, a nie źródeł: „żadna z prac sama nie mierzy kosztu kontroli”, „słabo opisuje zespół liczący od jednej do trzech osób”, „nie dotyczą samego potoku CI/CD”.
- Po uzupełnieniu literatury (zalecenie promotora) trzeba sprawdzić, czy luka jest nadal aktualna.
