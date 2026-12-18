# Podrozdział 2.3: lista cytowań do sprawdzenia w źródłach

Lista do zadania E10-03. Agent (Claude Code) 2026-12-14 porównał cytowania z tekstem stron AWS i GitHub pobranych tego dnia oraz z tekstem PDF. Strony internetowe nie mają numerów stron, więc miejsce wskazuje nazwa sekcji. Opracowanie, które przeczytał autor: [`chmura-aws-pytania.md`](chmura-aws-pytania.md).

## 2.3.1. Model współodpowiedzialności

- [x] **[@AWS-Shared-Responsibility]** Sekcje „Overview”, „Customer responsibility”, „Shared Controls”: podział odpowiedzialności, EC2 jako IaaS, S3 jako usługa abstrakcyjna, wspólne poprawki i konfiguracja. Strona nie wymienia Fargate, więc tekst też go nie wymienia.
- [x] **[@Janczewski2025, s. 81]** PDF s. 5: cztery wyzwania chmury za Rittinghouse’em i Ransome’em (2010), czyli cytowanie wtórne, zaznaczone słowami „za wcześniejszą literaturą”. Teza Gartnera (s. 81–82) celowo pominięta: pozycja w bibliografii artykułu to raport o testowaniu bezpieczeństwa aplikacji.

## 2.3.2. Tożsamość i dostęp potoku

- [x] **[@GitHub-OIDC]** Sekcje „Overview”, „Benefits of using OIDC”, „How OIDC integrates…”: kopia poświadczeń w sekretach, token dla każdego zadania, poświadczenia, które same wygasają.
- [x] **[@AWS-IAM-Best-Practices]** Sekcje „Require workloads to use temporary credentials…” i „Apply least-privilege permissions”. Platformy CI/CD poza AWS są wymienione wprost.
- [x] **[@AWS-IAM-OIDC-Role]** Sekcja „Configuring a role for GitHub OIDC identity provider”, ramka „Important”.
- [x] **[@Brikman2022, s. 205–206]** PDF s. 231–232: warunek w polityce zaufania ogranicza repozytoria i gałęzie. W tekście zostaje `TODO: autor sprawdza w źródle` (zasada 3 w `Zrodla/_Rdzen.md`).
- [x] **[@AWS-Project-SCP]** Instrukcja `DenyIAMRestrictedActions` z `iam:*Provider*` w politykach planu darmowego i płatnego.
- Model pull, atestacja w wariancie B i brak informacji o wyniku wdrożenia: ADR-0032, ADR-0033, ADR-0050.

## 2.3.3. Logowanie i monitoring

- [x] **[@AWS-CloudTrail-Concepts]** Sekcje „CloudTrail events” i „Trails”: typy zdarzeń, zapis domyślny, opłata za zdarzenia danych, definicja traila.
- [x] **[@AWS-CloudWatch-Logs]** Pierwsza sekcja: źródła logów, w tym CloudTrail, i metryki z filtrów.
- Czego CloudTrail nie widzi: ADR-0057 i notatka E08-01.

## 2.3.4. Skanowanie obrazów i usługi bezpieczeństwa AWS

- [x] **[@AWS-ECR-Scanning]** Skan podstawowy i rozszerzony.
- [x] **[@AWS-GuardDuty]** Podstawowe źródła danych.
- [x] **[@AWS-Inspector]** EC2, obrazy w ECR, Lambda. ADR-0060 podaje też ACR i GAR, czego ta strona nie potwierdza: TODO: zweryfikować w ADR.
- [x] **[@AWS-Security-Hub-CSPM]** Standardy i zgłoszenia z innych usług.
- [x] **[@AWS-Supported-Services-New]** GuardDuty i Security Hub na liście nieobsługiwanych; Inspector nie jest wymieniony.
- Odpowiedniki w projekcie i trzy luki: ADR-0060.

## 2.3.5. Wnioski dla badanego potoku

- [x] **[@Alghawli2024, rozdz. 5.2]** Rękopis s. 16–18. Numer rozdziału zamiast stron, bo wersji wydawcy (s. 136–149) agent nie mógł odczytać (ScienceDirect, błąd 403). TODO: sprawdzić, czy wersja wydawcy ma tę samą numerację rozdziałów.
- [x] **[@Janczewski2025, s. 85]** PDF s. 9: CSPM i skanery kontenerów. Liczby respondentów artykuł nie podaje (przeszukany tekst PDF).
- „Artykuł nie mierzy, ile podatności wykrywa potok” to wniosek z `alghawli2024-pytania.md`, a nie zdanie źródła.
