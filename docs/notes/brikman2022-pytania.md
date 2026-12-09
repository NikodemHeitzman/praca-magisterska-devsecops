# Brikman (2022), *Terraform: Up and Running*, wyd. 3: pytania kontrolne z odpowiedziami (rozdz. 1, s. 1–5)

Ściąga do podrozdziału 2.1 i na obronę. Uzupełnia mapę rozdziałów w [`ksiazki.md`](ksiazki.md).

- Odpowiedzi opracował agent (Claude Code) na podstawie tekstu książki [@Brikman2022], 2026-12-09 (zadanie E10-01). Przykłady „w naszym projekcie” to propozycje agenta, a nie treść książki.
- Tekst: egzemplarz PDF autora, plik `Zrodla/pdf/Brikman2022-TerraformUpAndRunning-3ed.pdf` w vaulcie.
- **Strony:** podaję numer wydrukowany w książce (s. N). **W przeglądarce PDF dodaj 26**, np. s. 1 książki to strona 27 w PDF.
- Zakres: początek rozdz. 1 „Why Terraform”, czyli „What Is DevOps?” i definicja IaC (s. 1–5). Dalsza część rozdz. 1 (rodzaje narzędzi IaC, porównanie Terraform z innymi narzędziami, s. 5–36) jest materiałem do 2.3 i 4.2, nie do 2.1.

---

## Najpierw w pięciu zdaniach

1. DevOps wyrósł z rozdziału na zespół programistów (Dev) i zespół administratorów sprzętu (Ops), który przy ręcznych wydaniach prowadził do wolnych, bolesnych i nieprzewidywalnych wdrożeń (s. 1–2).
2. Chmura i narzędzia takie jak Chef, Puppet, Terraform, Docker i Kubernetes sprawiły, że obie grupy pracują głównie nad oprogramowaniem, więc granica między nimi się zaciera (s. 2).
3. DevOps to według autora nie zespół, stanowisko ani technologia, tylko zestaw procesów, idei i technik, a jego celem jest **znacznie wydajniejsze dostarczanie oprogramowania** (s. 2).
4. Ruch DevOps ma cztery wartości: kultura, automatyzacja, pomiar i dzielenie się (CAMS). Książka skupia się na automatyzacji (s. 3).
5. Automatyzacja infrastruktury to **infrastruktura jako kod** (IaC): infrastrukturę definiuje się, wdraża, aktualizuje i usuwa przez kod (s. 3).

---

## 1. Skąd się wziął DevOps (s. 1–2)

**Czym według autora jest dostarczanie oprogramowania?** (s. 1)

Oprogramowanie nie jest gotowe, kiedy działa na komputerze programisty, przechodzi testy albo ma akceptację w przeglądzie kodu. Jest gotowe dopiero, gdy trafi do użytkownika. Dostarczanie (*software delivery*) to cała praca potrzebna, żeby kod był dostępny dla klienta: uruchomienie na serwerach produkcyjnych, odporność na awarie i skoki ruchu oraz **ochrona przed atakującymi**.

*W naszym projekcie:* ta definicja już zawiera bezpieczeństwo, co dobrze prowadzi do tezy, że DevSecOps nie dodaje nowego celu, tylko jawnie włącza bezpieczeństwo do dostarczania.

**Jak wyglądał model przed DevOps?** (s. 1–2)

- Firma zarządzała własnym sprzętem, więc naturalny był podział: Dev pisze oprogramowanie, Ops zarządza sprzętem.
- Dev „przerzucał aplikację przez mur” do Ops, który wdrażał ją głównie ręcznie (s. 2).

**Co się psuje, gdy firma rośnie?** (s. 2)

- Ręczne wydania stają się wolne, bolesne i nieprzewidywalne.
- Serwery różnią się konfiguracją (*snowflake servers*, *configuration drift*), rośnie liczba błędów.
- Zespół operacyjny ogranicza częstotliwość wydań do raz na tydzień, miesiąc, pół roku. Scalanie zmian przed rzadkim wydaniem kończy się konfliktami, zespoły obwiniają się nawzajem, powstają silosy.

**Co zmieniło sytuację?** (s. 2)

Przejście do chmury (AWS, Azure, GCP) i narzędzi (Chef, Puppet, Terraform, Docker, Kubernetes). Administratorzy zamiast montować serwery piszą kod. Dev i Ops pracują nad oprogramowaniem i muszą ściślej współpracować. Z tego wyrasta ruch DevOps.

---

## 2. Czym jest DevOps (s. 2–3)

**Jak autor definiuje DevOps?** (s. 2)

- Negatywnie: DevOps to nie nazwa zespołu, nie stanowisko i nie konkretna technologia.
- Pozytywnie: zestaw procesów, idei i technik.
- Autor zaznacza, że każdy ma nieco inną definicję, i przyjmuje własną, skupioną na celu: celem DevOps jest uczynienie dostarczania oprogramowania znacznie wydajniejszym. TODO: autor sprawdza w źródle dokładne brzmienie zdania przed ewentualnym cytatem, PDF s. 28.

**Jak to wygląda w praktyce?** (s. 2–3)

| Zamiast | DevOps |
|---|---|
| Wielodniowe scalanie zmian | Ciągła integracja kodu i stały stan gotowości do wdrożenia |
| Wdrożenie raz w miesiącu | Wiele wdrożeń dziennie, nawet po każdym commicie |
| Częste awarie i przestoje | Odporne, samonaprawiające się systemy oraz monitoring i alarmy |

**Jakie wyniki transformacji DevOps przytacza autor?** (s. 3)

Nordstrom, HP (dział oprogramowania LaserJet) i Etsy. Liczby pochodzą z *The DevOps Handbook* (Kim, Humble, Debois, Willis, IT Revolution Press, 2016), przypis 1 na s. 3. **Nie cytować tych liczb przez Brikmana.** Jeśli mają trafić do pracy, trzeba dodać *The DevOps Handbook* do rejestru `Zrodla\` z metadanymi sprawdzonymi w katalogu.

**Jakie są cztery wartości DevOps?** (s. 3)

Kultura (*culture*), automatyzacja (*automation*), pomiar (*measurement*) i dzielenie się (*sharing*), w skrócie CAMS. Autor nie podaje źródła tego skrótu. TODO: zweryfikować źródło pierwotne CAMS, jeśli skrót trafi do tekstu.

---

## 3. Infrastruktura jako kod (s. 3–5)

**Czym jest IaC?** (s. 3)

Pisanie i uruchamianie kodu, który definiuje, wdraża, aktualizuje i usuwa infrastrukturę. To zmiana podejścia: wszystkie aspekty operacji traktuje się jak oprogramowanie, także te, które dotyczą sprzętu. Według autora kluczowym spostrzeżeniem DevOps jest to, że kodem można zarządzać prawie wszystkim: serwerami, bazami, sieciami, logami, konfiguracją, dokumentacją, testami i procesem wdrażania.

**Jakie są kategorie narzędzi IaC?** (s. 3–4)

Skrypty doraźne, narzędzia zarządzania konfiguracją, narzędzia do szablonów serwerów, narzędzia orkiestracji i narzędzia do provisioningu. Szczegóły i porównanie są dalej w rozdziale (materiał do 2.3 i 4.2).

*W naszym projekcie:* infrastruktura AWS jest w Terraformie, więc IaC jest częścią potoku i jego powierzchni ataku. To też powód, dla którego potok skanuje IaC (Checkov).

---

## 4. Do porównania definicji w 2.1

| Źródło | Jak ujmuje DevOps | Akcent |
|---|---|---|
| [@Brikman2022] | Zestaw procesów, idei i technik. Celem jest wydajniejsze dostarczanie oprogramowania (s. 2). Wartości CAMS (s. 3). | Cel (dostarczanie) i automatyzacja |
| [@Suehring2024] | Ruch, który poprzedził DevSecOps. Procesy ważniejsze niż narzędzia (s. 10). | Kultura i procesy |
| [@Rajapakse2022] | Definiuje praktyki ciągłe: CI, Continuous Delivery, Continuous Deployment (s. 2). | Praktyki techniczne |

Obserwacje do tekstu (propozycje agenta):

- Brikman i Suehring zgodnie mówią, że DevOps nie jest technologią ani stanowiskiem. Różnią się akcentem: Brikman definiuje DevOps przez cel (wydajne dostarczanie), Suehring przez kulturę i współpracę.
- U Brikmana ochrona przed atakującymi jest częścią dostarczania już w definicji (s. 1), ale wśród wartości CAMS bezpieczeństwo się nie pojawia. Ta luka dobrze otwiera przejście od DevOps do DevSecOps.
- Brikman to podręcznik narzędzia, nie praca o DevOps. Autor sam odsyła do literatury o DevOps (s. 3). W 2.1 warto go cytować jako źródło pomocnicze, a genezę DevOps oprzeć na źródle pierwotnym. TODO: zweryfikować, które (kandydat: *The DevOps Handbook*, do deep research).

## 5. Pytania na obronę

1. **Czy DevOps to stanowisko albo zespół?** Nie. Według Brikmana to zestaw procesów, idei i technik nastawionych na wydajne dostarczanie oprogramowania (s. 2).
2. **Skąd wziął się DevOps?** Z problemów modelu, w którym Dev przekazywał aplikację do Ops wdrażającego ją ręcznie: rzadkie, ryzykowne wydania, rozbieżne konfiguracje serwerów, silosy (s. 1–2).
3. **Co łączy DevOps z IaC?** Automatyzacja, jedna z wartości CAMS. Infrastrukturą zarządza się kodem, a nie ręcznie (s. 3).
