# Suehring (2024), *Learning DevSecOps*: pytania kontrolne z odpowiedziami (rozdz. 1, 2 i 8)

Ściąga do podrozdziału 2.1 i na obronę. Uzupełnia mapę rozdziałów w [`ksiazki.md`](ksiazki.md).

- Odpowiedzi opracował agent (Claude Code) na podstawie tekstu książki [@Suehring2024], 2026-12-09 (zadanie E10-01). Przykłady „w naszym projekcie” to propozycje agenta, a nie treść książki.
- Tekst: egzemplarz PDF autora, plik `Zrodla/pdf/Suehring2024-LearningDevSecOps.pdf` w vaulcie.
- **Strony:** podaję numer wydrukowany w książce (s. N). **W przeglądarce PDF dodaj 14**, np. s. 1 książki to strona 15 w PDF, a s. 155 to strona 169.
- Zakres: rozdz. 1 „The Need for DevSecOps” (s. 1–16), fragment rozdz. 2 o triadzie CIA (s. 31–33) i rozdz. 8 „Beyond DevSecOps” (s. 155–157). Pozostałe rozdziały opisuje mapa w `ksiazki.md`.

---

## Najpierw w pięciu zdaniach

1. Autor przedstawia DevSecOps jako **naturalny etap rozwoju wytwarzania oprogramowania**: od modelu kaskadowego, przez iteracyjne metody zwinne, po połączenie zespołów Dev, Ops i Sec (s. 1, 15).
2. Najważniejszym czynnikiem powodzenia jest według niego **kultura organizacji**, a nie narzędzia. Narzędzie pomaga wykonać pracę, ale jej nie definiuje (s. 9, 11).
3. DevSecOps opiera się na **powtarzalności i automatyzacji** („as Code”), co daje widoczność, niezawodność, szybkość i skalowalność (s. 11–13).
4. W cyklu życia DevSecOps bezpieczeństwo **nie jest osobną fazą**, tylko obejmuje wszystkie osiem faz (s. 14–15).
5. Autor przyznaje, że termin „DevSecOps” **znaczy różne rzeczy dla różnych ludzi**, a CI/CD i przesunięcie bezpieczeństwa w lewo (*shift left*) nazywa wzorcami dojrzałego DevSecOps (s. 155–156).

---

## 1. Skąd się wziął DevSecOps (rozdz. 1, s. 1–8)

**Jak autor opisuje zmianę w sposobie wytwarzania oprogramowania?** (s. 1)

Na przełomie lat 90. i 2000. nacisk przesunął się ze zbierania wymagań na iteracje i szybkość. Powtarzalne procesy, automatyzacja i pętle informacji zwrotnej, razem ze zmianą kultury w stronę otwartości, prowadzą do zespołów międzyfunkcyjnych i połączenia Development, Operations i Security, czyli DevSecOps.

**Jaki problem ma model kaskadowy?** (s. 2–4)

- Cztery fazy (wymagania, projekt, implementacja, testy) idą po kolei, a każda przekazuje artefakty następnej (rys. 1-1, 1-2).
- Wymaganie pominięte na początku trafia do kolejnego projektu, a między pomysłem a wydaniem mijają miesiące albo lata. W tym czasie przewaga konkurencyjna może zniknąć (s. 4).
- Wymagania niefunkcjonalne, w tym bezpieczeństwo, łatwo pominąć (s. 3).

**Co zmieniają metody zwinne?** (s. 4–6)

Wszystkie cztery fazy nadal występują, ale w krótkich cyklach po 2–4 tygodnie, zaczynając od funkcji o najwyższej wartości. Pominięte wymaganie można dodać w kolejnej iteracji, czyli za kilka tygodni, a nie miesięcy (s. 4–5). Autor opisuje ceremonie Scruma: planowanie sprintu, codzienne spotkanie, przegląd, retrospektywę i porządkowanie backlogu (s. 5–6).

**Dlaczego praca w silosach daje wadliwe oprogramowanie?** (s. 6–8)

- Programiści interpretują wymagania sami, bez kontaktu z Ops i Sec (rys. 1-4, s. 6).
- Przekazanie oprogramowania zespołowi operacyjnemu jest „ciemnią” (*Operating in a Darkroom*): oprogramowanie testowane na stacjach deweloperów i w małym środowisku QA zachowuje się inaczej na produkcji (s. 7–8).

**Co autor mówi o bezpieczeństwie jako dodatku na końcu?** (s. 8–9)

- Przy presji terminów bezpieczeństwo jest pierwszym wymaganiem, które się poświęca, o ile ktoś w ogóle o nim pomyślał (s. 8).
- Dział bezpieczeństwa bywa postrzegany jako ten, który mówi „nie”. Bezpieczeństwo i operacje są niewidoczne, dopóki coś się nie zepsuje (s. 8).
- Regulacje nie nadążają za rzeczywistością: zgodność dotyczy wczorajszych podatności, a atakujący używają najnowszych (s. 8).
- W DevSecOps bezpieczeństwo trzeba włączyć wcześnie, żeby np. hasła w repozytorium w ogóle nie były rozważane (s. 9).

*W naszym projekcie:* ten fragment uzasadnia, dlaczego skaner sekretów działa w potoku od pierwszego commita.

---

## 2. Kultura i procesy przed narzędziami (rozdz. 1, s. 9–13)

**Co jest najważniejszym czynnikiem powodzenia DevSecOps?** (s. 9)

Kultura organizacji. Organizacja sterowana odgórnie i nastawiona na kontrolę może używać technologii, która „wygląda jak DevSecOps”, ale bez współpracy między zespołami nie osiągnie prawdziwego sukcesu.

**Jak autor opisuje relację DevOps i DevSecOps?** (ramka „DevOps Without Sec”, s. 10)

Najpierw był DevOps. Szybko okazało się, że Dev i Ops nie odniosą sukcesu bez włączenia dobrych praktyk bezpieczeństwa. Jeśli bezpieczeństwo jest omawiane od początku projektu, może być „wszechobecne, ale nie inwazyjne”. DevOps bez Sec może działać, ale wraca ten sam problem, który doprowadził do DevOps: kłopoty z wdrożeniem wychodzą za późno, tym razem przez kontrole bezpieczeństwa na produkcji.

**Procesy czy narzędzia?** (s. 10–11)

- DevOps i DevSecOps to przede wszystkim procesy. Bez zmiany kultury i procesów narzędzia często przeszkadzają i spowalniają pracę (s. 10).
- O powodzeniu ostatecznie decyduje widoczne zaangażowanie kierownictwa (s. 10).
- „Narzędzie powinno pomagać wykonać pracę, ale nie definiuje pracy” (parafraza, s. 11).

**Jakie cechy procesu DevSecOps wymienia autor?** (s. 11–13)

| Cecha | Co znaczy | Strona |
|---|---|---|
| Powtarzalność | Automatyzacja i powtarzalne procesy wzajemnie się wspierają. Paradygmat „as Code”: infrastruktura, konfiguracja, „wszystko jako kod” w systemie kontroli wersji. Powtarzalne wdrożenie łączy się bezpośrednio z CI/CD. | 11–12 |
| Widoczność | Zespół widzi, jaki kod i konfiguracja są w którym środowisku. | 13 |
| Niezawodność, szybkość, skala | Wynikają z powtarzalności i widoczności. | 13 |
| Mikroserwisy | Ułatwiają szybkość i skalę, ale nie są wymagane. | 13 |

*W naszym projekcie:* Terraform, Dockerfile i workflowy GitHub Actions w repozytorium to praktyczna realizacja „as Code”.

---

## 3. Cykl życia DevSecOps (rozdz. 1, s. 13–16)

**Czym różni się cykl DevSecOps od modelu czterofazowego?** (s. 13–14)

Zamiast czterech faz jest osiem (rys. 1-6). Autor wyróżnia krok *build* (składanie elementów aplikacji) i *release* (bramki zatwierdzenia przed wdrożeniem) oraz dodaje *operate* i *monitor*, bez których zespół operacyjny znowu staje się niewidoczny (s. 14). Nazw wszystkich ośmiu faz tekst nie wylicza, są tylko na rysunku. TODO: autor sprawdza nazwy faz na rys. 1-6 (PDF s. 28).

**Gdzie w tym cyklu jest bezpieczeństwo?** (s. 14–15)

Nie jako osobna faza. Faza „dodaj bezpieczeństwo” po planowaniu nie wyłapie błędu wprowadzonego przy kodowaniu, a faza przy testach lub wydaniu może zatrzymać cały projekt. Przesunięcie bezpieczeństwa do operacji oznacza, że problem wyjdzie na produkcji. Dlatego bezpieczeństwo **obejmuje każdą fazę** (rys. 1-7, s. 15).

**Jak autor podsumowuje rozdział?** (s. 15)

DevSecOps jest naturalnym etapem rozwoju wytwarzania oprogramowania. Wyrasta z metod zwinnych i otwartej kultury i usuwa silosy. Bez zaangażowania kierownictwa sprowadza się do narzędzi używanych połowicznie.

---

## 4. Triada CIA (rozdz. 2, s. 31–33)

**Co to jest triada CIA?** (s. 31–32)

Klasyczna triada bezpieczeństwa: poufność (*confidentiality*), integralność (*integrity*) i dostępność (*availability*). Problemy bezpieczeństwa da się sprowadzić do naruszenia co najmniej jednej z nich.

- **Poufność:** dane widzi ktoś nieuprawniony. Dotyczy danych w spoczynku i w transmisji (s. 32).
- **Integralność:** dane pozostają w znanym, dobrym stanie. Atakujący nie musi ich widzieć, wystarczy, że może je zmienić (s. 32).
- **Dostępność:** nie da się korzystać z systemu lub danych, np. przez kradzież sprzętu albo atak DoS (s. 32).

**Od czego autor radzi zacząć naukę bezpieczeństwa?** (s. 33)

Od OWASP Top 10, listy kategorii podatności aplikacji webowych.

*W naszym projekcie:* integralność to oś bezpieczeństwa łańcucha dostaw (podpisy, atestacje), więc triada daje prosty most do 2.2 i rozdz. 3.

---

## 5. Wzorce DevSecOps (rozdz. 8, s. 155–157)

**Czy autor podaje jedną definicję DevSecOps?** (s. 155)

Nie. Pisze, że głównym problemem jest sam termin: „DevSecOps” znaczy różne rzeczy dla różnych ludzi, zależnie od kontekstu, doświadczenia i potrzeb organizacji. Technologia nie dojrzała do gotowego przepisu. DevSecOps nie jest celem końcowym, tylko iteracyjnym procesem doskonalenia.

**Jakie wzorce wymienia?** (s. 155)

1. Przesunięcie w lewo w stronę CI/CD.
2. Wdrożenia w wielu chmurach dla redundancji.
3. Mniej bezpieczeństwa po wdrożeniu: bezpieczeństwo przesunięte w lewo i automatyczne.
4. Linux (wiersz poleceń) jako wspólna podstawa, reszta stosu wymienna.
5. Mniej rozwiązywania problemów, więcej refaktoryzacji i ponownego wdrożenia.

**Jak autor rozumie *shift left* i CI/CD?** (s. 156)

- CI/CD to „ostateczny cel” DevSecOps: kod przechodzi przez kilka bramek w drodze na produkcję. Prawdziwe CI/CD wymaga mocnego dostosowania potoku.
- Bezpieczeństwo ma być „domyślne” i nienachalne. Skanery po wdrożeniu są potrzebne, ale bezpieczeństwo trzeba przesunąć w lewo i zautomatyzować.
- Przykład: oznaczanie problemu przy commicie i pushu oraz otwieranie zgłoszenia dla programisty przenosi odpowiedzialność za bezpieczeństwo na lewą stronę potoku. Typowy przypadek to sekrety w kodzie albo konfiguracji.

**Jak autor zamyka książkę?** (s. 157)

Najpierw kultura, potem technologia tam, gdzie ma sens. Dokładanie narzędzi w nadziei, że rozwiążą problem, tworzy dług techniczny.

---

## 6. Do porównania definicji w 2.1

| Źródło | Jak ujmuje DevSecOps | Akcent |
|---|---|---|
| [@Suehring2024] | Połączenie Dev, Ops i Sec jako naturalny etap ewolucji wytwarzania (s. 1, 15). Termin wieloznaczny, proces iteracyjny (s. 155). | Kultura i procesy, bezpieczeństwo w każdej fazie |
| [@Rajapakse2022] | Włączenie zasad i praktyk bezpieczeństwa do DevOps przez współpracę zespołów Dev, Ops i Sec (s. 3). | Współpraca i integracja zespołów |
| [@NIST-SP800-204D] | Zwinny paradygmat cyklu życia oprogramowania dla aplikacji cloud-native, który używa potoków CI/CD (streszczenie, s. 1–2). | Potok CI/CD i łańcuch dostaw |
| [@OWASP-DevSecOps-Guideline] | Definicja negatywna: nie zakup narzędzi, nie „tylko CI/CD” (`0-1 Intro`). | Proces, właściciele, segregacja zgłoszeń |

Obserwacje do tekstu (propozycje agenta):

- Suehring i OWASP zgodnie odrzucają utożsamienie DevSecOps z narzędziami. NIST opisuje DevSecOps przez potok CI/CD, bo to jego przedmiot. To nie sprzeczność, tylko różne poziomy opisu: organizacja i kultura kontra mechanizm techniczny.
- Suehring pisze „continuous integration/continuous deployment” (s. 12, 156) i nie rozróżnia Continuous Delivery od Continuous Deployment, tak jak robi to [@Rajapakse2022] (s. 2). SP 800-204D sam nie jest konsekwentny: w streszczeniu (*Abstract*, PDF s. 5) rozwija CI/CD jako *continuous deployment*, a w podsumowaniu dla kierownictwa i we wstępie (s. 1–2) jako *Continuous Delivery*. W 2.1 trzeba przyjąć jedno znaczenie i je uzasadnić.
- Suehring nie podaje źródeł ani danych dla tez o kulturze. To monografia praktyka, więc tezy ogólne warto potwierdzać przeglądem [@Rajapakse2022], w którym „ludzie” są jednym z czterech tematów wyzwań.

## 7. Pytania na obronę

1. **Czy DevSecOps to zestaw narzędzi?** Nie. Suehring (s. 9–11, 157) i OWASP DevSecOps Guideline mówią wprost, że kultura i proces są pierwsze, a narzędzia bez nich spowalniają pracę.
2. **Dlaczego bezpieczeństwo nie jest osobną fazą cyklu?** Bo każda pozycja tej fazy w cyklu zawodzi: za wcześnie nie wyłapie błędów z kodowania, za późno zatrzyma projekt albo przeniesie problem na produkcję (s. 14–15).
3. **Co znaczy *shift left*?** Wykrywanie problemów bezpieczeństwa jak najwcześniej, np. przy commicie i pushu, z automatycznym zgłoszeniem dla programisty (s. 156).
