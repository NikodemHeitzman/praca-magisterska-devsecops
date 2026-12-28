# Podrozdział 2.4: lista cytowań do sprawdzenia w źródłach

Lista do zadania E10-04. Agent (Claude Code) 2026-12-19 porównał cytowania z tekstem dokumentacji pobranej tego dnia, rozdziałami OWASP DevSecOps Guideline (commit `a2cd4f9`) i tekstem PDF. Dokumentacja i Guideline nie mają numerów stron, więc miejsce wskazuje nazwa sekcji albo rozdziału. Opracowanie, które przeczytał autor: [`narzedzia-devsecops-pytania.md`](narzedzia-devsecops-pytania.md).

Stan listy: tekst 2.4 po skróceniu 2026-12-19 (Claude Docs, rewizja 390).

## Sprawdzone przez autora

Cztery zdania z numerem strony książki (zasada 3 w `Zrodla/_Rdzen.md`). Agent zestawił je z tekstem PDF, a autor potwierdził je 2026-12-19. Uwagi `TODO` usunięto z tekstu:

- [x] **[@Hoffman2024, s. 301]** PDF s. 337: wiele fałszywych alarmów, gorsze wyniki dla języków typowanych dynamicznie. Hoffman podaje JavaScript. Zdanie o Pythonie jest wnioskiem agenta.
- [x] **[@Brikman2022, s. 366]** PDF s. 392: zalety i wady analizy statycznej, przykład z `0.0.0.0/0`.
- [x] **[@Suehring2024, s. 101]** PDF s. 115: SBOM i sprawdzenie, czy podatny komponent jest użyty.
- [x] **[@Suehring2024, s. 61]** PDF s. 75: fałszywe alarmy zajmują czas, narzędzie może pominąć rzeczywisty problem. Kontekst w książce: skany i zgodność z regulacjami, przykład z otwartym portem (s. 60), a nie SAST. Wcześniej cytowano s. 60–61; obie tezy są na s. 61.

## 2.4.1. Klasy narzędzi

- [x] **[@NIST-SP800-204D, pkt 5.1.4, s. 19–20]** PDF s. 28–29: SAST i DAST dla wszystkich języków („should”), zależności wyliczone i ocenione („must”), SCA jako możliwe narzędzie („potentially”).
- [x] **[@OWASP-DevSecOps-Guideline, rozdz. 2-3-1-1]** „Strengths and limitations”, „SAST for infrastructure code”.
- [x] **[@OWASP-DevSecOps-Guideline, rozdz. 2-3-2-1]** „What SCA covers”. Guideline zalicza do SCA także wykrywanie złośliwych pakietów, ale zaznacza, że bazy CVE ich nie opisują. Tekst mówi tylko o porównaniu z bazami podatności.
- [x] **[@OWASP-DevSecOps-Guideline, rozdz. 2-3-3-1]** „What container scanning checks”.
- [x] **[@OWASP-DevSecOps-Guideline, rozdz. 2-2-1-2]** Wstęp i „Incident response for a leaked secret”.
- [x] **[@OWASP-DevSecOps-Guideline, rozdz. 2-3-4-1]** Kontrola konfiguracji przed utworzeniem zasobów.
- [x] **[@OWASP-DevSecOps-Guideline, rozdz. 2-4-2]** „Strengths and limitations”, „Running DAST well”.
- [x] **[@pip-audit-README]** „Security Model”: brak ochrony przed złośliwymi pakietami.
- [x] **[@ZAP-Baseline]** Wstęp: skan pasywny, bez ataków, przeznaczony do CI/CD. Ograniczenie dotyczące ładunku ataku to wniosek zgodny z ADR-0051 (DA3).
- [x] **[@GitHub-Artifact-Attestations]** „Overview”, „When to generate attestations”, „Verifying artifact attestations”.

## 2.4.2. Kryteria wyboru

- Definicja lekkiego potoku: `docs/metodyka.md`, p. 1.1. Warunek „bez konta u dostawcy skanera” i próg 12 miesięcy dodał agent, a autor je przyjął (2026-12-19).
- [x] **[@GitHub-SARIF]** Wstęp: wyniki narzędzi firm trzecich jako alerty code scanning w repozytorium.
- [x] **[@pip-audit-README; @ZAP-Baseline]** Lista formatów raportu: JSON jest, SARIF nie jest wymieniony.
- Kryterium JSON dla actionlint potwierdza `docs/usage.md` w repozytorium narzędzia (v1.7.12, opcja `-format`), a nie README.

## 2.4.3. Porównanie narzędzi

- [x] Wiersze tabeli 2.3: dokumentacja podana w tabeli. Skan IaC w Trivy opisują README i strona „Misconfiguration Scanning” (v0.76.2), a notatka [@Trivy-Docs] wskazuje stronę o podatnościach.
- [x] Alternatywy: sekcje „Tools” w rozdziałach Guideline. CodeQL dla definicji potoku: [@GitHub-CodeQL], lista obsługiwanych języków.
- [x] Licencja reguł Semgrepa: Guideline, rozdz. 2-3-1-1, „Tools”. Suma kontrolna zestawu: ADR-0045 (T2).
- [x] Aktywność projektów: API GitHuba, 2026-12-19. Tabela jest w opracowaniu, sekcja 3. Dodatkowo `actions/attest`: v4.2.2 z 2026-08-04, repozytorium niezarchiwizowane.
- Powody odrzucenia: CodeQL w `docs/narzedzia.md`, p. 4.2 i `docs/metodyka.md`, p. 4.3; OSV-Scanner w ADR-0046 (Z6); Cosign w ADR-0050 (A2).
- „Wiążą potok z jednym dostawcą” to ocena agenta, a nie zdanie źródła.

## 2.4.4. Ograniczenia narzędzi i wnioski dla badanego potoku

- [x] **[@OWASP-DevSecOps-Guideline, rozdz. 2-3-1-1]** „How SAST works mechanically”: mniej fałszywych alarmów przy dopasowaniu wzorców, więcej przy analizie przepływu danych.
- [x] **[@Semgrep-CE]** „Scanning and analyses”: węższy zakres analizy może dawać więcej fałszywych alarmów.
- [x] **[@OWASP-DevSecOps-Guideline, rozdz. 2-3-3-1]** „The container vulnerability lifecycle”: skan to obraz chwili.
- [x] Liczba reguł Semgrepa (1073 i 1074): ADR-0045.
- [x] **[@Trivy-Docs]** „Severity Selection”.
- Incydent Trivy: odesłanie do tabeli 1.1, bez nowego cytowania, bo notatka źródła ma stan `nie`.
- Ostatnie zdanie odsyła do 2.5. Promotor zaakceptował ten podrozdział 2026-11-17 (`docs/wymogi.md` w vaulcie), ale nie jest on jeszcze napisany.
