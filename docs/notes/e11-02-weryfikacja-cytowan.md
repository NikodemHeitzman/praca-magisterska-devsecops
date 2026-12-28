# Podrozdział 3.2: lista cytowań do sprawdzenia w źródle

Lista do zadania E11-02. Agent (Claude Code) 2026-12-19 porównał cytowania z tekstem ostatecznej wersji [@NIST-SP800-204D] z lutego 2024 r. (`pdftotext`). Plik pobrano 2026-12-19 z https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-204D.pdf (835 149 B, SHA-256 `74e404d98c9dd74722b678246e5127ffeede71c4b80d0c631c995650128174e8`). Nie zapisano go w repozytorium.

Stan listy: tekst 3.2 po skróceniu (Claude Docs, rewizja 598, 2026-12-19). Strony: PDF = dok. + 9.

Znaczenie pola: `[x]` agent porównał z tekstem PDF, a autor czytał ten fragment wcześniej (rozdz. 4–6 i dodatek A, potwierdzenie z 2026-11-16). `[ ]` agent porównał z tekstem PDF, ale autor nie potwierdził lektury tego fragmentu.

## Do przeczytania przez autora

- [ ] **[strona redakcyjna, PDF s. 3]** Sekcja „Authority”: wytyczne, stosowanie dobrowolne przez „nongovernmental organizations”. W tekście: „organizacje spoza administracji publicznej”, bo „organizacje pozarządowe” znaczą po polsku co innego.
- [ ] **[pkt 1.1 i 1.2, s. 2]** PDF s. 11: cel i zakres, brak specyfikacji SBOM i atestacji.
- [ ] **[pkt 1.4, s. 2]** PDF s. 11: seria SP 800-204 i aplikacje cloud-native.
- [ ] **[pkt 3.2 i 3.2.1, s. 11–12]** PDF s. 20–21: „Audit and monitoring”, osiem środków bazowych dla OSS.

## 3.2.1. Cel i zakres

- [x] **[pkt 5.1, s. 15]** PDF s. 24: „both cloud-native and other types of applications” jako cel ram dla potoków CI. Wniosek, że zalecenia stosują się do badanej aplikacji, pochodzi od agenta.
- [x] **[pkt 5.1, s. 15]** PDF s. 24: zapis testów odporny na manipulację jest ważnym celem, ale poza zakresem.
- [x] **[rozdz. 6, s. 23]** PDF s. 32: brak zaleceń co do SBOM, podpisywania kodu i atestacji.

## 3.2.2. Zalecenia dla ciągłej integracji

- [x] **[rozdz. 5, s. 15]** PDF s. 24: pięć warunków wstępnych, cztery obszary CI.
- [x] **[pkt 5.1.1, s. 16–17]** PDF s. 25–26: trzy zadania, proces o wyższym zaufaniu lub izolacji, cztery rodzaje atestacji, podpis i magazyn („must”), podpisana polityka.
- [x] **[pkt 5.1.2, s. 17–18]** PDF s. 26–27: zgodność z rolą, zakaz zatwierdzania własnych scaleń, PULL-PUSH-REQ-1…3. Dokument nie wspomina o SHA ani o przypinaniu (wyszukiwanie w tekście PDF).
- [x] **[pkt 5.1.3, s. 18–19]** PDF s. 27–28: systemy aktualizacji, ochrona podpisywania, skutki przejęcia kluczy.
- [x] **[pkt 5.1.4, s. 19–20]** PDF s. 28–29: SAST i DAST, zależności przechodnie, COMMIT-REQ-1 i 2.

## 3.2.3. Zalecenia dla ciągłego wdrażania

- [x] **[pkt 5.2, s. 20–21]** PDF s. 29–30: polityki dopuszczania, DEPLOY-REQ-1…5.
- [x] **[pkt 5.2.1, s. 21–22]** PDF s. 30–31: GitOps-REQ-1…4.
- [x] **[pkt 5.3, s. 22]** PDF s. 31: wdrożenie wszystkich kroków naraz wymagałoby dużych zakłóceń i kosztów.

## 3.2.4. Rola w pracy i ograniczenia

- [x] **Tabela 3.2:** liczby pozycji i MUST policzone z `experiment/results/compliance.csv` (źródło `204D-A`): 34 pozycje, w tym 8 MUST i 15 z identyfikatorem z dokumentu. W M7 liczy się 7 MUST, bo UPD-3\* nie dotyczy projektu.
- [x] **[pkt 5.1.2 i 5.1.4, s. 17 i 19]** PDF s. 26 i 28: „two forms of checks are required”, „the following requirements must be met”, SAST i DAST „should be run”. Wynik przy ścisłym odczytaniu (10 stosowalnych MUST) jest w `experiment/results/compliance.md`. Podaje go akapit w 5.2 (Claude Docs, rewizja 599).
- [x] **[pkt 5.2.1, s. 21–22]** Dokument mówi o „cluster” i `kubectl`, ale nie wymienia nazwy Kubernetes. Wcześniejsza notatka („zakłada Kubernetes”) to interpretacja.
- ~~**[dod. A, s. 26–31]**~~ Punkt o niepełnym mapowaniu na SSDF usunięto przy skracaniu, materiał do 5.3. Sprawdzone: PDF s. 35–40: brak COMMIT-REQ-1…2 oraz wymagań wobec podpisu i magazynu atestacji. To samo dotyczy GitOps-REQ-1, 3 i 4, których tekst nie wymienia.
- Brak osobnego wymagania o logowaniu: w tekście PDF słowo „audit” występuje tylko na s. 11–12. Monitorowanie pojawia się też w 5.2.1 (wykrywanie odchyleń), dlatego tekst mówi tylko o audycie.

## Odesłania do podrozdziałów, których jeszcze nie ma

- 3.3: wybrane zalecenia OWASP i model zagrożeń (E11-03).
- 3.4: formaty i poziomy SLSA (E11-04).
