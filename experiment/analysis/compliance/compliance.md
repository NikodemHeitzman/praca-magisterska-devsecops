<!-- Plik generowany przez experiment/scripts/analyze_compliance.py. Nie edytuj ręcznie. -->
# Zgodność: M7, M8, H3a i H3b

Oceny zatwierdził autor 2026-12-19 (E09-06). Dowód przy każdej pozycji: `experiment/results/compliance.md`, a dla SLSA `docs/ocena-slsa.md`. Definicje: `docs/metodyka.md`, p. 3.2. Reguły: p. 4.3.

**H3a: odrzucona.** Wariant B spełnia 6/7 (85,7%) pozycji MUST (próg 80%) i 23/50 (46%) pozycji SHOULD (próg 50%). Do progu SHOULD brakuje pozycji: 2.

**H3b: potwierdzona.** Wariant B osiąga SLSA Build L2, jeśli przyjąć wymaganie SLSA-0 z zastrzeżeniem Z5, jak zdecydował autor. Przy przyjęciu wszystkich zastrzeżeń (własna ocena wymagań, `docs/ocena-slsa.md`) jest to L3. Wariant A: L0, bo nie tworzy provenance.

## Pokrycie listy kontrolnej (M7)

| Wariant | Moc | Spełniona | Częściowo | Niespełniona | M7 | M7′ (opisowo) | Próg H3a |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| B | MUST | 6 | 1 | 0 | 6/7 (85,7%) | 92,9% | ≥ 80% |
| B | SHOULD | 23 | 24 | 3 | 23/50 (46%) | 70% | ≥ 50% |
| A | MUST | 1 | 2 | 4 | 1/7 (14,3%) | 28,6% | ≥ 80% |
| A | SHOULD | 14 | 22 | 14 | 14/50 (28%) | 50% | ≥ 50% |

M7′ dolicza 0,5 za ocenę „częściowo” i nie rozstrzyga hipotezy.

![Pokrycie listy kontrolnej](fig-coverage.svg)

### Wrażliwość wyniku

| Zakres | B, MUST | B, SHOULD | Progi w B | A, MUST | A, SHOULD |
| :--- | ---: | ---: | :--- | ---: | ---: |
| Cała lista (H3a) | 6/7 (85,7%) | 23/50 (46%) | nieosiągnięte | 1/7 (14,3%) | 14/50 (28%) |
| Tylko SP 800-204D (tabele A i B) | 6/7 (85,7%) | 16/33 (48,5%) | nieosiągnięte | 1/7 (14,3%) | 7/33 (21,2%) |
| Tylko SP 800-204D, rozdz. 5 (tabela A) | 6/7 (85,7%) | 15/25 (60%) | osiągnięte | 1/7 (14,3%) | 6/25 (24%) |
| Bez warunkowej PULL-PUSH-REQ-4 | 6/6 (100%) | 23/50 (46%) | nieosiągnięte | 1/6 (16,7%) | 14/50 (28%) |
| Ścisłe odczytanie mocy | 7/10 (70%) | 22/47 (46,8%) | nieosiągnięte | 1/10 (10%) | 14/47 (29,8%) |
| Oceny sporne na niekorzyść | 3/7 (42,9%) | 17/50 (34%) | nieosiągnięte | 1/7 (14,3%) | 11/50 (22%) |
| Oceny sporne na korzyść | 7/7 (100%) | 26/50 (52%) | osiągnięte | 2/7 (28,6%) | 16/50 (32%) |

Pozycje sporne mają drugą ocenę, której też da się bronić. Wynik H3a zależy od nich: na korzyść B osiąga oba progi, na niekorzyść żadnego.

### Źródła pozycji

| Źródło | A, MUST | B, MUST | A, SHOULD | B, SHOULD |
| :--- | ---: | ---: | ---: | ---: |
| SP 800-204D, rozdz. 5 (tabela A) | 1/7 | 6/7 | 6/25 | 15/25 |
| SP 800-204D, 3.2.1 (tabela B) | – | – | 1/8 | 1/8 |
| OWASP Top 10 CI/CD, pozycje bez odpowiednika w SP 800-204D | – | – | 7/17 | 7/17 |

### Ryzyka OWASP Top 10 CI/CD

Jedna pozycja może należeć do kilku ryzyk, a pozycje bez przypisanego ryzyka nie są tu liczone, więc kolumny nie sumują się do całej listy.

| Ryzyko | Pozycje | A: spełnione | A: częściowo | B: spełnione | B: częściowo | B: niespełnione |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| CICD-SEC-1, Insufficient Flow Control Mechanisms | 4 | 1 | 2 | 2 | 2 | 0 |
| CICD-SEC-2, Inadequate Identity and Access Management | 3 | 1 | 2 | 1 | 2 | 0 |
| CICD-SEC-3, Dependency Chain Abuse | 5 | 2 | 2 | 2 | 2 | 1 |
| CICD-SEC-4, Poisoned Pipeline Execution | 4 | 2 | 2 | 2 | 2 | 0 |
| CICD-SEC-5, Insufficient PBAC | 3 | 2 | 0 | 2 | 0 | 1 |
| CICD-SEC-6, Insufficient Credential Hygiene | 10 | 3 | 6 | 3 | 7 | 0 |
| CICD-SEC-7, Insecure System Configuration | 4 | 1 | 2 | 2 | 2 | 0 |
| CICD-SEC-8, Ungoverned Usage of 3rd Party Services | 6 | 3 | 3 | 3 | 3 | 0 |
| CICD-SEC-9, Improper Artifact Integrity Validation | 8 | 1 | 1 | 5 | 3 | 0 |
| CICD-SEC-10, Insufficient Logging and Visibility | 3 | 2 | 0 | 2 | 0 | 1 |

### Co zmienia wariant B

Pozycje z inną oceną w A i w B: 22. Gorzej w B: CICD6.7*.

| Pozycja | Moc | Wymaganie | A | B |
| :--- | :--- | :--- | :--- | :--- |
| PRE-4* | SHOULD | Zautomatyzować cały potok narzędziami (SAST, DAST, SCA). Orkiestrator działa na wyższym poziomie zaufania niż kroki | częściowo | spełniona |
| PRE-5* | SHOULD | Zdefiniować czynności i wymagania bezpieczeństwa dla kodu aplikacji, IaC, policy as code i konfiguracji (YAML) | niespełniona | spełniona |
| BUILD-2* | MUST | Egzekwować politykę buildu (agent, silnik polityk) | częściowo | spełniona |
| BUILD-3* | MUST | Generować dowody do atestacji buildu równocześnie z buildem, w procesie o wyższym zaufaniu niż sam build | niespełniona | spełniona |
| ATT-1* | SHOULD | Cztery rodzaje atestacji: środowiska, procesu, materiałów, artefaktów (np. wynik SAST jako artefakt) | niespełniona | częściowo |
| ATT-2* | MUST | Atestacje podpisane kryptograficznie bezpiecznym kluczem | niespełniona | spełniona |
| ATT-3* | MUST | Magazyn atestacji odporny na manipulację, z silną kontrolą dostępu | niespełniona | spełniona |
| ATT-4* | SHOULD | Podpisana polityka określa wymagania wobec artefaktu i sprawdza atestacje (klucze, komplet, metoda oceny) | niespełniona | częściowo |
| PULL-PUSH-REQ-1 | SHOULD | Automatyczne kontrole wszystkich artefaktów w zmianie: testy jednostkowe, lintery, testy integralności, kontrole bezpieczeństwa | częściowo | spełniona |
| UPD-1* | SHOULD | Ramy dla systemów aktualizacji chronią przed znanymi atakami: generowanie metadanych, podpisywanie, zarządzanie kluczami, weryfikacja | niespełniona | częściowo |
| UPD-2* | SHOULD | Ograniczyć skutki kompromitacji kluczy: wiele kluczy, progi, brak kluczy online dla ról, którym ufają klienci, HSM dla kluczy online, podpis tylko po spełnieniu polityki z 5.1.1 | niespełniona | częściowo |
| TEST-1* | SHOULD | SAST i DAST dla wszystkich języków, raporty pokrycia (*code coverage*) dla deweloperów i działu bezpieczeństwa | niespełniona | spełniona |
| TEST-2* | MUST | Zależności wyliczone, ocenione wobec polityki (SCA), łącznie z przechodnimi, bez limitu głębokości | niespełniona | spełniona |
| DEPLOY-REQ-1 | SHOULD | Skan sekretów w kodzie gotowym do wdrożenia, a także w repozytorium przed dodaniem kodu | częściowo | spełniona |
| DEPLOY-REQ-2 | SHOULD | Przed scaleniem PR widoczne szczegóły podatnych wersji zależności (*dependency review*) | niespełniona | spełniona |
| DEPLOY-REQ-3 | SHOULD | Wdrażać tylko artefakt (obraz) wytworzony przez zaufany proces budowania | niespełniona | spełniona |
| DEPLOY-REQ-4 | SHOULD | Dowód, że obraz zeskanowano i atestowano wyniki. Liczy się aktualność skanu. Dopuszczanie i blokowanie wdrożeń według polityki | niespełniona | częściowo |
| DEPLOY-REQ-5 | SHOULD | Okresowo sprawdzać skrypty buildu wydania pod kątem złośliwego kodu. Skanować obraz zaraz po zbudowaniu, przed wypchnięciem do rejestru. Narzędzia repozytoriów zintegrowane z CD | niespełniona | spełniona |
| GitOps-REQ-2 | SHOULD | Zachować wszystkie dane wydania: wersje modułów, konfiguracje, metadane | częściowo | spełniona |
| BASE-6* | SHOULD | Regularnie audytować procesy CI/CD i automatyzować | niespełniona | częściowo |
| CICD6.7* | SHOULD | Nie wypisywać sekretów do logów, sprawdzić istniejące logi | spełniona | częściowo |
| CICD7.1* | SHOULD | Inwentarz systemów i wersji z właścicielem, łatanie | częściowo | spełniona |

## SLSA Build (M8)

| ID | Wymaganie | Poziom | Stan w B |
| :--- | :--- | :--- | :--- |
| SLSA-0 | najlepsze praktyki bezpieczeństwa | L1 | spełnione z zastrzeżeniem |
| SLSA-P1 | platforma zdolna do docelowego poziomu | L1 | spełnione |
| SLSA-P2 | spójny proces buildu | L1 | spełnione |
| SLSA-P3 | dystrybucja provenance | L1 | spełnione |
| SLSA-B1 | provenance istnieje i wskazuje artefakt digestem | L1 | spełnione |
| SLSA-B2 | provenance autentyczne (podpis, dane z platformy) | L2 | spełnione |
| SLSA-B3 | provenance niepodrabialne | L3 | spełnione z zastrzeżeniem |
| SLSA-B4 | platforma hostowana | L2 | spełnione |
| SLSA-B5a | build bez dostępu do sekretu podpisu | L3 | spełnione z zastrzeżeniem |
| SLSA-B5b | buildy równoległe nie wpływają na siebie | L3 | spełnione |
| SLSA-B5c | efemeryczne środowisko | L3 | spełnione |
| SLSA-B5d | brak zatrucia cache | L3 | spełnione |
| SLSA-B5e | brak zdalnego wpływu na build | L3 | spełnione |
| SLSA-K1 | konsument sprawdza autentyczność | L2 | spełnione |
| SLSA-K2 | konsument sprawdza oczekiwania | L1 (SHOULD) | spełnione z zastrzeżeniem |

Odczyty poziomu: L0 przy odrzuceniu wszystkich zastrzeżeń (SLSA-0 obowiązuje od L1), L2 przy przyjęciu tylko zastrzeżenia do SLSA-0, L3 przy przyjęciu wszystkich. Skrypt sprawdza zapisany wynik `gh attestation verify` dla obrazu `sha256:3a34a9be…`: typ provenance, digest, runner hostowany, podpis `attest.yml` i wpis w logu przejrzystości.
