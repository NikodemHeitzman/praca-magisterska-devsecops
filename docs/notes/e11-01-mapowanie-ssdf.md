# Mapowanie SSDF na kontrole potoku: materiał do 3.5 i 5.3

Pełna wersja tabeli 3.1 i fragmenty, które 2026-12-19 zaproponowano usunąć z podrozdziału 3.1 (E11-01), żeby go skrócić. Opracował agent (Claude Code). Tabela ma posłużyć w E11-05 (synteza, 3.5).

## 20 zadań SSDF z przypisaną kontrolą

Źródła: treść zadań z [@NIST-SP800-218, tab. 1, s. 7–16] (PDF s. 16–19 i 21–25), przypisanie z [`projekt-potoku.md`](../projekt-potoku.md), sekcja 3. Pogrubione zadania zostają w skróconej tabeli 3.1, bo odpowiadają klasom narzędzi z tabeli 2.3.

| Zadanie | Treść (skrót) | Miejsce kontroli | Przykład kontroli |
|---|---|---|---|
| **PO.3.2** | bezpieczne wdrażanie, używanie i utrzymanie narzędzi | kod w żądaniu scalenia | analiza definicji potoku |
| PO.4.2 | zbieranie i ochrona informacji potrzebnych do oceny kryteriów bezpieczeństwa | ustawienia platformy, wyniki potoku | wymagane kontrole przed scaleniem, raport zbiorczy |
| PO.5.1 | rozdzielenie i ochrona środowisk wytwarzania | ustawienia platformy | domyślny token potoku tylko do odczytu |
| **PS.1.1** | przechowywanie kodu według zasady najmniejszych uprawnień | ustawienia platformy, kod w żądaniu scalenia | ochrona gałęzi, wykrywanie sekretów* |
| **PS.2.1** | udostępnienie informacji do weryfikacji integralności wydania | publikacja i weryfikacja przed wdrożeniem | podpisana atestacja obrazu* i jej weryfikacja |
| PS.3.1 | bezpieczna archiwizacja plików i danych wydania | publikacja | obraz i atestacje* w rejestrze |
| **PS.3.2** | zbieranie i ochrona danych o pochodzeniu składników wydania | zbudowany obraz, publikacja | SBOM, atestacja pochodzenia |
| PW.2.1 | przegląd projektu pod kątem wymagań i ryzyka | kod w żądaniu scalenia | skan IaC (realizacja częściowa) |
| PW.4.1 | pozyskiwanie i utrzymanie bezpiecznych komponentów zewnętrznych | ustawienia platformy, kod w żądaniu scalenia | aktualizacje zależności, zgodność z plikiem blokady wersji |
| **PW.4.4** | weryfikacja komponentów zewnętrznych w całym cyklu ich życia | kod w żądaniu scalenia, zbudowany obraz | SCA, skan obrazu |
| PW.5.1 | bezpieczne praktyki kodowania | kod w żądaniu scalenia | linter |
| PW.6.1, PW.6.2 | dobór narzędzi budowania i stosowanie ich zatwierdzonej konfiguracji | kod w żądaniu scalenia, budowanie | kontrola pliku Dockerfile, budowanie obrazu w potoku |
| **PW.7.1, PW.7.2** | wybór oraz wykonanie przeglądu lub analizy kodu | kod w żądaniu scalenia | SAST |
| **PW.8.1, PW.8.2** | wybór oraz wykonanie testów kodu wykonywalnego | uruchomiony obraz | DAST |
| **PW.9.2** | wdrożenie i udokumentowanie bezpiecznych ustawień domyślnych | kod w żądaniu scalenia | skan IaC |
| RV.1.1 | zbieranie informacji o podatnościach | ustawienia platformy | alerty o podatnych zależnościach |
| RV.1.2 | szukanie niewykrytych wcześniej podatności | działające środowisko | audyt po wdrożeniu, poza potokiem |

\* Interpretacja autora (D10), bez odpowiednika w mapowaniu SP 800-204D.

## Materiał do 5.3

- **Ocena zadań jest interpretacją.** Zadania SSDF są ogólne, więc dwie osoby mogą różnie ocenić ich spełnienie. Dlatego każda ocena wskazuje dowód: plik, przebieg albo ustawienie.
- **Przykłady kompilatorowe.** Część przykładów do PW.6 dotyczy kompilatorów [@NIST-SP800-218, tab. 1, s. 14]. W aplikacji w Pythonie ich odpowiednikiem jest kontrola obrazu bazowego i narzędzi budowania (wniosek agenta).
