# Podrozdział 4.2: lista cytowań do sprawdzenia w źródle

Lista do zadania E12-02. Agent (Claude Code) 2026-12-28 porównał cytowania z książek z tekstem PDF (egzemplarze autora, `pdftotext`). Dokumentację AWS cytuje na podstawie notatek w rejestrze źródeł, z wyjątkiem strony o App Runnerze, którą sprawdził tego dnia.

Strony książek: PDF = dok. + 26 (Kane2023 i Brikman2022).

Stan listy: tekst 4.2 w Claude Docs, rewizja 873, 2026-12-28.

Autor zlecił agentowi sprawdzenie książek i stron dokumentacji. Agent porównał fragmenty z oryginałem 2026-12-28, wszystkie są zgodne z tekstem, więc `TODO` przy tych cytowaniach usunięto z pracy. Pola niżej zostają puste, bo autor sam tych fragmentów nie czytał, a stan źródeł w rejestrze się nie zmienia.

Znaczenie pola: `[ ]` autor nie potwierdził lektury tego fragmentu.

## 4.2.1. Konteneryzacja

- [ ] **[@Kane2023, s. 78]** PDF s. 104: budowa wieloetapowa zalecana dla większości kontenerów produkcyjnych, mały obraz. Źródło ma stan `nie`.
- [ ] **[@Kane2023, s. 300]** PDF s. 326: proces z UID 0, który wydostanie się z przestrzeni nazw, daje pełne uprawnienia na hoście. Źródło ma stan `nie`.

## 4.2.2. Wybór architektury AWS

- [ ] **[@AWS-Shared-Responsibility]** aktualizacje systemu gościa w EC2 należą do klienta (teza 3 w notatce źródła).
- [ ] **[@AWS-AppRunner-Availability]** usługa zamknięta dla nowych klientów, AWS poleca ECS Express Mode. Sprawdzone 2026-12-28. Strona nie podaje teraz daty zamknięcia; data 2026-04-30 z ADR-0024 nie weszła do tekstu.
- [ ] **[@Alghawli2024]** użycie ECS, RDS i WAF (teza 1 w notatce źródła).

## 4.2.3. Infrastruktura jako kod

- [ ] **[@Brikman2022, s. 93]** PDF s. 119: przy jednym pliku stanu błąd w dowolnym miejscu może uszkodzić całość.
- [ ] **[@Brikman2022, s. 84]** PDF s. 110: dane w pliku stanu są zapisane jawnym tekstem, także hasła baz danych.

## 4.2.4. Utwardzenie i tożsamość

- [ ] **[@AWS-IAM-Best-Practices]** poświadczenia tymczasowe roli dla usług obliczeniowych (tezy 1 i 2 w notatce źródła).
- [ ] **[@AWS-Project-SCP]** odmowa tworzenia dostawców tożsamości (teza 3 w notatce źródła).
- [ ] **[@Docker-Firewall]** sekcja „Docker and ufw”: ruch do opublikowanych portów omija reguły ufw.
- [ ] **[@Docker-Postinstall]** ostrzeżenie o grupie `docker`: daje uprawnienia na poziomie roota.
- [ ] **[@AWS-IMDSv2]** żądania IMDSv2 wymagają tokenu sesji; instancję można ustawić tak, by odrzucała IMDSv1. Wniosek o utrudnionej kradzieży poświadczeń jest własny, nie z tej strony.

## Liczby

| Liczba w tekście | Skąd |
|---|---|
| koszty w tabeli 4.3, NAT, punkty końcowe VPC, RDS | ADR-0024, ceny `eu-central-1` |
| 21,09 i 2,89 USD | ADR-0030, ceny `eu-north-1` |
| 0,23 USD za 8 h i 0,69 USD za dobę | obliczone: 21,09 / 730 h = 0,0289 USD/h |
| 16 i 0 zmian, 32 zasoby, 29 s, 75 s, 31 s | `docs/log/2026-12-08.md` |
| 8 zgłoszeń Trivy, w tym 5 HIGH | ADR-0022 |
| 0,05 USD (listopad) i 0,19 USD (grudzień) | `docs/koszty.md`, odczyt autora z konsoli 2026-12-28 |
