# Podrozdział 2.1: lista cytowań do sprawdzenia w źródłach

Lista do zadania E10-01. Każda pozycja to jedno cytowanie ze stroną albo sekcją w tekście 2.1 (dokument pracy w Claude Docs). Agent (Claude Code) 2026-12-09 odnalazł każde miejsce w tekście PDF. Pierwotnie autor miał otworzyć każdą wskazaną stronę i sam odhaczyć pozycję.

**Stan z 2026-12-09:**
- Autor zdecydował, że sprawdzenie robi agent. Agent ponownie porównał z tekstem PDF wszystkie cytowania z książek Suehringa i Brikmana. Każde miejsce się znalazło i każda parafraza zgadza się z tekstem. Numery stron w stopkach PDF potwierdzają przeliczenie stron.
- Cytowania OWASP agent sprawdził w plikach z commita `a2cd4f9`.
- Na tej podstawie autor zgodził się usunąć wiersze `TODO: autor sprawdza…` z dokumentu, a pozycje odhaczono.
- Autor nie czytał tych stron sam. Odhaczenie oznacza sprawdzenie przez agenta, zaakceptowane przez autora.

- **Suehring2024:** `Zrodla/pdf/Suehring2024-LearningDevSecOps.pdf`, PDF = s. + 14.
- **Brikman2022:** `Zrodla/pdf/Brikman2022-TerraformUpAndRunning-3ed.pdf`, PDF = s. + 26.
- **Rajapakse2022:** `Zrodla/pdf/Rajapakse2022-preprint-arXiv2103.08266v2.pdf`, PDF = s. preprintu. Decyzja autora z 2026-12-09: w tekście cytujemy numery punktów i wyzwań (np. „pkt 4.3.1, Ch4”), nie strony, bo strony preprintu różnią się od wersji wydawcy. Strony PDF niżej służą tylko do odszukania miejsca.
- **NIST-SP800-204D:** status `tak`, nie wymaga sprawdzenia. Lokalizacje podano niżej dla porządku.
- **OWASP-DevSecOps-Guideline:** repozytorium `OWASP/DevSecOpsGuideline`, commit `a2cd4f9`, pliki `current-version/0-Intro/0-1-Intro.md` i `0-2-Overview.md`.

**Uwaga do pozycji oznaczonych ⚠:** agent znalazł tam rozbieżność albo proponuje poprawkę.

## 2.1.1. Od modelu kaskadowego do metod zwinnych

- [x] **[@Suehring2024, s. 1, 15]** DevSecOps jako naturalny etap rozwoju wytwarzania. PDF s. 15: początek rozdz. 1, ostatni akapit („evolution of software development”). PDF s. 29: sekcja „Summary”, pierwsze zdanie („natural progression”).
- [x] **[@Suehring2024, s. 2–4]** Fazy modelu kaskadowego i przekazywanie artefaktów. PDF s. 16–18: sekcja „Developing Software”, rys. 1-1 i 1-2.
- [x] **[@Suehring2024, s. 3]** Pomijanie wymagań niefunkcjonalnych, w tym bezpieczeństwa. PDF s. 17, akapit o *nonfunctional requirements*.
- [x] **[@Suehring2024, s. 4–5]** Iteracje 2–4 tygodnie, zaczynając od funkcji o największej wartości. PDF s. 18: sekcja „Developing Agility”, koniec strony. PDF s. 19: rys. 1-3.
- [x] ⚠ **[@Suehring2024, s. 6] i [s. 7–8]** Silosy i przekazanie oprogramowania zespołowi operacyjnemu. PDF s. 20: sekcja „Developing Broken Software”, rys. 1-4. PDF s. 21–22: sekcja „Operating in a Darkroom”. Suehring wiąże silosy z modelem kaskadowym „or similar methodology”, a nie z metodami zwinnymi, dlatego zdanie zmieniono (sugestia przyjęta przez autora 2026-12-09).

## 2.1.2. DevOps: geneza i definicja

- [x] **[@Brikman2022, s. 1–2]** Podział Dev i Ops, ręczne wdrożenia. PDF s. 27: początek rozdz. 1 i sekcja „What Is DevOps?”. PDF s. 28: pierwsze akapity („toss it over the wall”).
- [x] **[@Brikman2022, s. 2]** Wolne wydania, *snowflake servers*, *configuration drift*, silosy, przejście do chmury. PDF s. 28, środek strony.
- [x] **[@Brikman2022, s. 2]** Definicja: nie zespół, stanowisko ani technologia; cel to znacznie wydajniejsze dostarczanie. PDF s. 28, dół strony (zdanie wyróżnione wcięciem).
- [x] **[@Suehring2024, s. 9–11]** Kultura jako główny czynnik; narzędzie pomaga, ale nie definiuje pracy. PDF s. 23: sekcja „Culture First”. PDF s. 24: sekcja „Processes over Tools”. PDF s. 25: podsekcja „Hammers and screwdrivers”, ostatnie zdanie.
- [x] **[@Brikman2022, s. 3]** IaC: definiowanie, wdrażanie, aktualizowanie i usuwanie infrastruktury kodem. PDF s. 29: sekcja „What Is Infrastructure as Code?”.
- [x] **[@Rajapakse2022, pkt 2.1.1–2.1.3]** (wcześniej s. 2) Definicje CI, Continuous Delivery, Continuous Deployment. PDF s. 2, prawa kolumna, punkty 2.1.1–2.1.3.
- [x] ⚠ **[@NIST-SP800-204D, s. 1–2]** Niespójne rozwinięcie CI/CD. *Continuous deployment* jest w streszczeniu (*Abstract*, PDF s. 5, bez numeru strony), a *Continuous Delivery* na s. 1 i 2 (PDF s. 10–11). Zmiana na „[@NIST-SP800-204D, streszczenie i s. 1–2]” przyjęta przez autora w dokumencie (2026-12-09), bo s. 1–2 nie obejmuje streszczenia.

## 2.1.3. Od DevOps do DevSecOps

- [x] **[@Suehring2024, s. 8]** Bezpieczeństwo poświęcane jako pierwsze, dział, który mówi „nie”, niewidoczność do awarii, zgodność z wczorajszymi podatnościami. PDF s. 22: sekcja „Security as an Afterthought”, cztery akapity od „When deadlines loom”.
- [x] **[@Suehring2024, s. 10]** Najpierw DevOps; bez bezpieczeństwa wracają późno wykrywane problemy; bezpieczeństwo „wszechobecne, ale nie inwazyjne”. PDF s. 24: ramka „DevOps Without Sec”.
- [x] **[@Brikman2022, s. 1]** Ochrona przed atakującymi jako część dostarczania. PDF s. 27, pierwszy akapit rozdziału.
- [x] **[@Brikman2022, s. 3]** Cztery wartości: kultura, automatyzacja, pomiar, dzielenie się. PDF s. 29, akapit przed sekcją o IaC.

## 2.1.4. Porównanie definicji DevSecOps (tekst i tabela 2.1)

- [x] **[@Suehring2024, s. 155]** Termin znaczy różne rzeczy dla różnych ludzi. PDF s. 169: początek rozdz. 8, przed sekcją „DevSecOps Patterns”.
- [x] **[@Rajapakse2022, pkt 2.3]** (wcześniej s. 3) SecDevOps i DevOpsSec oznaczają to samo. PDF s. 3, lewa kolumna, akapit z przypisami [26] i [27].
- [x] **Tabela, Suehring, istota (s. 1, 15, 155):** jak wyżej (PDF s. 15, 29, 169). Proces iteracyjny, nie stan końcowy: PDF s. 169.
- [x] **Tabela, Rajapakse, istota (pkt 2.3, wcześniej s. 3):** definicja DevSecOps. PDF s. 3, lewa kolumna.
- [x] **Tabela, Suehring, rola narzędzi (s. 10–11):** PDF s. 24, sekcja „Processes over Tools” (narzędzia bez zmiany kultury spowalniają pracę), i PDF s. 25.
- [x] **Tabela, Suehring, CI/CD jako „ostateczny cel” (s. 156):** PDF s. 170, sekcja „Shifting Left and Adding CI/CD”, pierwsze zdanie.
- [x] **Tabela, Suehring, osiem faz (s. 14–15):** PDF s. 28: rys. 1-6. PDF s. 29: rys. 1-7. Nazwy faz są tylko na rys. 1-6, tekst ich nie wylicza.
- [x] **Tabela, Rajapakse, praktyki ciągłe (pkt 2.1, wcześniej s. 2):** jak w 2.1.2.
- [x] **Tabela, OWASP, definicja negatywna i rola narzędzi (rozdz. 0-1):** `0-1-Intro.md`, sekcja „What DevSecOps is NOT”, pięć punktów; o narzędziach punkt „DevSecOps is not tool procurement”.
- [x] **Tabela, OWASP, potok jako powierzchnia ataku (rozdz. 0-1):** `0-1-Intro.md`, sekcja „A note on the pipeline itself”.
- [x] **Tabela, OWASP, filary i siedem etapów:** `0-1-Intro.md`, sekcja „How this guideline is organized”.
- NIST-SP800-204D w tabeli (status `tak`): definicja jako *agile paradigm* na PDF s. 5, 10, 11, 12 i 22; odesłanie do SP 800-204C na PDF s. 11 (s. 2); provenance i „Actively defend the CI/CD pipeline” na PDF s. 22 (s. 13).

## 2.1.5. Przesunięcie bezpieczeństwa w lewo

- [x] **[@Suehring2024, s. 14–15]** Bezpieczeństwo nie jako osobna faza; argument z trzech możliwych miejsc tej fazy. PDF s. 28: akapit pod rys. 1-6 („add security” jako nowa faza). PDF s. 29: rys. 1-7.
- [x] **[@Suehring2024, s. 156]** Bezpieczeństwo domyślne i nienachalne; zgłoszenie przy commicie i pushu; przykład sekretów. PDF s. 170: podsekcja „Integrated and Automatic Security”.
- [x] **[@OWASP-DevSecOps-Guideline, rozdz. 0-1]** Cel: wykrywać jak najwcześniej i najtaniej, potem w sposób ciągły. `0-1-Intro.md`, zdanie wyróżnione na początku (wiersz 7).
- [x] **[@OWASP-DevSecOps-Guideline, rozdz. 0-2]** *Shift everywhere*: szybkie kontrole na początku, głębsza weryfikacja dalej. `0-2-Overview.md`, sekcja „From DevOps to DevSecOps”. Termin pada też w pierwszym akapicie `0-1-Intro.md`.
- [x] **[@OWASP-DevSecOps-Guideline, rozdz. 0-1]** Nieweryfikowalne proporcje kosztów przypisywane IBM. `0-1-Intro.md`, sekcja „Why DevSecOps — the cost of waiting”. Ta sama sekcja przywołuje pracę Boehma i Basiliego (2001); to kandydat do rejestru źródeł, jeśli tekst ma mówić o kosztach.
- NIST-SP800-204D, pkt 3.2.2 (status `tak`): zalecenie unikania *alert fatigue* na s. 12 (PDF s. 21). Decyzja autora z 2026-12-09: dopisać stronę; zmiana na „[@NIST-SP800-204D, pkt 3.2.2, s. 12]” przyjęta w dokumencie.
- [x] **[@Rajapakse2022, pkt 4.6.5]** (wcześniej s. 21) Brak zgody, co przesuwać w lewo i dokąd. PDF s. 21, prawa kolumna, punkt 4.6.5.

## 2.1.6. Wyzwania wdrożeniowe

- [x] ⚠ **[@Rajapakse2022, s. 7–9]** 54 prace, czerwiec 2020, 21 wyzwań, 31 rozwiązań, cztery tematy. 21 wyzwań i 31 rozwiązań są na PDF s. 7, tabela 3 na PDF s. 9. Liczba 54 prac jest na s. 1 (streszczenie) i s. 6, a czerwiec 2020 na s. 5. Zmiana na „[@Rajapakse2022, pkt 3 i 4.1–4.2]” przyjęta przez autora w dokumencie (2026-12-09): metoda (czerwiec 2020, 54 prace) w pkt 3 i 4.1, wyniki (21 wyzwań, 31 rozwiązań, cztery tematy) w pkt 4.2.
- [x] **[@Rajapakse2022, pkt 4.3.1, Ch4]** (wcześniej s. 10) Ch4: fałszywe alarmy SAST i długi czas skanów. PDF s. 10, lewa kolumna. Skrót w tabeli 3 na PDF s. 9.
- [x] **[@Rajapakse2022, pkt 4.3.3, Ch14]** (wcześniej s. 12) Ch14: konflikt szybkości i bezpieczeństwa. PDF s. 12, lewa kolumna.
- [x] **[@Rajapakse2022, pkt 4.3.1, Ch6–Ch9]** (wcześniej s. 10–11) Ch6–Ch9: obrazy kontenerów, systemy CI, IaC, potok CD. PDF s. 10, prawa kolumna, do PDF s. 11.
- [x] ⚠ **Twierdzenie o łańcuchu dostaw** (wcześniej bez cytowania). Agent przeszukał tekst preprintu 2026-12-09. Termin *supply chain* nie występuje w nim ani razu, a wśród 21 wyzwań nie ma osobnego wyzwania o łańcuchu dostaw. Komponenty zewnętrzne pojawiają się tylko pobocznie: przy Ch6 jako elementy stron trzecich w kontenerach (PDF s. 10, prawa kolumna) i przy Ch14 jako zależności od bibliotek open source (PDF s. 12, lewa kolumna). W dokumencie przyjęto sugestię (2026-12-09), która zastępuje „nie omawia osobno” sformułowaniem „nie wyodrębnia jako osobnego wyzwania” i dodaje „[@Rajapakse2022, pkt 4.3.1 i 4.3.3, Ch6 i Ch14]”.

## Poza listą

- **Strony Rajapakse2022 w wersji wydawcy** (*Information and Software Technology*, t. 141, art. 106700). Sprawdzone online 2026-12-09:
  - Crossref podaje tylko numer artykułu 106700, bez zakresu stron. Wersja wydawcy ma własną numerację stron artykułu, inną niż preprint.
  - Wersja wydawcy nie jest w otwartym dostępie.
  - Preprint arXiv:2103.08266v2 ma adnotację, że uwzględnia uwagi recenzentów IST. Jest więc wersją po recenzji, ale nie złożem wydawcy.
  - Decyzja autora z 2026-12-09: zamiast stron cytujemy numery punktów i wyzwań. Strony usunięto z cytowań Rajapakse w 2.1, autor przyjął te zmiany w dokumencie. Numeracja punktów też pochodzi z preprintu. TODO o jej sprawdzeniu w wersji wydawcy przeniesiono z dokumentu do notatki źródła `Zrodla/Rajapakse2022.md` w vaulcie (decyzja autora).
  - Liczba 54 prac jest potwierdzona w preprincie (s. 1 i 6). Wyszukiwarka podała 52, ale to pomyłka.
- **Źródło pierwotne genezy DevOps: zamknięte 2026-12-09.** Decyzja autora: akapit zostaje przy Brikmanie, a TODO zostało usunięte z dokumentu. Uzasadnienie: tekst 2.1.2 nie podaje dat ani nazwisk, tylko streszcza wywód Brikmana, więc Brikman wystarcza jako źródło tego akapitu. Jeśli autor chce dodać zdanie o historii, najlepszy kandydat to P. Debois, „Agile Infrastructure and Operations: How Infra-gile are You?”, Agile 2008 Conference, IEEE, s. 202–207, doi:10.1109/Agile.2008.42 (metadane sprawdzone w Crossref 2026-12-09). Ten tekst nie używa jeszcze nazwy „DevOps”. Nazwa pochodzi od konferencji DevOpsDays w Gandawie w 2009 r., co opisują już tylko źródła wtórne (blogi firm, książki praktyków). Kandydat nie jest w rejestrze `Zrodla/`, a dodanie go wymaga decyzji autora.
