# Podrozdział 3.3: lista cytowań do sprawdzenia w źródle

Lista do zadania E11-03. Agent (Claude Code) 2026-12-19 porównał cytowania z pięcioma źródłami OWASP. Plików źródłowych nie zapisano w repozytorium.

Stan listy: tekst 3.3 po skróceniu (Claude Docs, rewizja 663, 2026-12-19), przed redakcją autora.

Znaczenie pola: `[ ]` agent porównał cytowanie ze źródłem, ale autor nie potwierdził lektury tego fragmentu. `[x]` ustawia się po potwierdzeniu autora.

## Wersje źródeł

| Klucz | Wersja | Uwagi |
|---|---|---|
| `OWASP-DevSecOps-Guideline` | commit `a2cd4f9` (2026-10-16) | 2026-12-19 gałąź główna wskazywała `9f8e0d9` (2026-12-08). Zmieniło się 14 plików. Z cytowanych rozdziałów 0-1, 0-3 i 2-3-5 bez zmian, 0-2 z nową sekcją z diagramem (tabela kolejności bez zmian), 2-3-6-3 rozbudowany o wspólne definicje potoków |
| `OWASP-Top10-CICD` | PDF z repozytorium projektu | SHA-256 `03e3a07782423370fde2bc7e3a5d2a580cb3747b45fff476c3e76b112f88e98c`. PDF = dok. + 1 |
| `OWASP-Top10-2025` | commit `3a31f35` | bez zmian względem notatek |
| `OWASP-ASVS-5.0` | 5.0.0 | liczby z pliku CSV standardu |
| `OWASP-SAMM-2.2` | tag `v2.2.0`, commit `21352e0` | |

## 3.3.1. OWASP DevSecOps Guideline

- [ ] **[rozdz. 0-1]** `0-1-Intro.md`: organizacje każdej wielkości, trzy filary, siedem etapów.
- [ ] **[rozdz. 0-3]** `0-3-Frameworks-and-Standards.md`: miejsce przewodnika między SSDF, SAMM, DSOMM, SLSA i Top 10 CI/CD. Tekst pomija DSOMM, bo nie ma go w rejestrze źródeł.
- [ ] **[rozdz. 0-2]** „A recommended introduction order”: siedem pozycji, zacząć od 1–3.
- [ ] **[rozdz. 2-3-5]** „Principles for effective gates”, „Defining thresholds and policy”: ryzyko zamiast liczby zgłoszeń, stan bazowy, wyjątki, próg krytyczne i wysokie jako „a common starting point”. Zasada „fail closed” jest w komentarzach przykładów bramek (brak pliku raportu).
- [ ] **[rozdz. 0-2 i 2-3-6-3]** „Pin third-party Actions to immutable commit SHAs”.
- „Nie jest standardem, ponieważ nie zawiera ponumerowanych wymagań ani procedury oceny zgodności”: ocena agenta, nie cytat.

## 3.3.2. OWASP Top 10 CI/CD Security Risks

- [ ] **[s. 25]** PDF s. 26: poświadczenia tymczasowe zamiast statycznych.
- [ ] **[s. 9]** PDF s. 10: ciągłe mapowanie tożsamości.
- [ ] **[s. 12]** PDF s. 13: blokada wersji zależności.
- [ ] **[s. 31]** PDF s. 32: widoczność integracji firm trzecich.
- [ ] **[s. 36]** PDF s. 37: włączenie właściwych źródeł logów, centralne zbieranie logów.
- Rachunek zaleceń (`experiment/results/compliance.csv` i `docs/metodyka.md`): 58 = 28 z odpowiednikiem w SP 800-204D + 12 bez zastosowania i bez odpowiednika + 1 powtórzone (CICD5.8\*) + 17 pozycji listy. Wśród 14 zaleceń bez zastosowania dwa (CICD3.1\*, CICD4.5\*) mają odpowiednik, dlatego tekst podaje 12.

## 3.3.3. OWASP Top 10:2025, ASVS i SAMM

- [ ] **[Top 10:2025, „Introduction”]** osiem kategorii z danych, dwie z ankiety.
- [ ] **[Top 10:2025, A03, „Description”]** zakres kategorii, potok słabiej zabezpieczony niż systemy, które buduje.
- [ ] **[ASVS, „What is the ASVS?”]** „Application”: standard nie określa sposobu budowania w potoku.
- [ ] **[SAMM, I-SB-3-A i I-SD-3-A]** przerywanie budowania i wyjątki, weryfikacja podpisów przed wdrożeniem.
- Liczby policzone ponownie: ASVS 345 wymagań w 17 rozdziałach (L1 70, L2 183, L3 92), SAMM 5 funkcji i 15 praktyk, katalog 18 z 20 pozycji z kategorią Top 10:2025 i 14 z 20 z wymaganiem ASVS.
- Liczba 34 wymagań ASVS (20 L1, 14 L2) pochodzi z `docs/notes/owasp-asvs-samm.md`, nie była liczona ponownie.

## 3.3.4. Porównanie i ograniczenia

- [ ] **[Top 10 CI/CD, s. 2 i 3]** PDF s. 3 i 4: autorzy z Cider Security, analiza setek środowisk.
- Porównanie z SP 800-204D policzone z kolumny `cicd_sec` w `compliance.csv`: 24 z 42 pozycji mają odpowiednik w OWASP, 18 nie ma. 30 z 58 zaleceń OWASP nie ma odpowiednika w SP 800-204D.
- „OWASP wychodzi od ataku, SP 800-204D od przepływu pracy”: interpretacja agenta, do przeglądu autora.

## Odesłania do podrozdziałów, których jeszcze nie ma

- 3.4: poziomy integralności i format dowodu pochodzenia w SLSA (E11-04).
- 4.3: uzasadnienie progów bramek.

## Usunięte przy skracaniu, materiał do innych podrozdziałów

Agent porównał te fragmenty ze źródłami, autor nie potwierdził ich lektury.

- **5.1 lub 5.3:** według ASVS („Assessment and Certification”, „The Role of Automated Security Testing Tools”) narzędzia automatyczne nie zweryfikują wielu wymagań dotyczących logiki biznesowej i kontroli dostępu. Uzasadnia to pozycje GT-18, GT-19 i GT-20.
- **5.1:** CWE-250 (GT-09) i CWE-923 (GT-10) nie występują na listach Top 10:2025, dlatego te pozycje nie mają kategorii.
- **5.2:** wynik zgodności dla samych pozycji SP 800-204D. Liczby są w `experiment/results/compliance.md`.
- **5.3:** Top 10:2025, A03, „Description”: jedna osoba nie powinna móc doprowadzić kodu do produkcji bez nadzoru drugiej.
- **Na obronę:** CICD-SEC-1, -5 i -9 nie mają własnych pozycji na liście, bo ich stosowalne zalecenia mają odpowiedniki w SP 800-204D albo powtarzają się przy innym ryzyku (CICD5.8\*).
