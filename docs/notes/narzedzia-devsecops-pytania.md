# Narzędzia DevSecOps: pytania kontrolne z odpowiedziami (do podrozdziału 2.4)

Ściąga do podrozdziału 2.4 i na obronę (zadanie E10-04).

- Odpowiedzi opracował agent (Claude Code) 2026-12-19 na podstawie dokumentacji narzędzi pobranej tego dnia, ośmiu rozdziałów OWASP DevSecOps Guideline (commit `a2cd4f9`) oraz tekstu PDF trzech książek i SP 800-204D. Fragmenty „w naszym projekcie” i „ocena agenta” to propozycje agenta, a nie treść źródeł.
- Dokumentacja narzędzi i Guideline nie mają numerów stron. Miejsce wskazuje nazwa sekcji albo ścieżka rozdziału.
- **Strony w PDF:** Suehring: strona książki + 14. Brikman: + 26. Hoffman: + 36. SP 800-204D: + 9.
- Wyników eksperymentu tu nie ma. Należą do rozdziału 5.

---

## Najpierw w pięciu zdaniach

1. Każda klasa narzędzi widzi inny obiekt (kod, zależności, obraz, infrastrukturę, działającą aplikację, definicję potoku), więc żadna nie zastępuje pozostałych.
2. Narzędzia statyczne działają wcześnie i wskazują miejsce w kodzie, ale zgłaszają fałszywe alarmy. Dynamiczne widzą rzeczywiste zachowanie, ale potrzebują uruchomionej aplikacji.
3. SCA i skan obrazu znajdują tylko podatności już opisane w bazach, więc nie wykryją nowego złośliwego pakietu.
4. SBOM i atestacja niczego nie wykrywają: pierwszy mówi, co jest w artefakcie, a druga, skąd artefakt pochodzi.
5. Narzędzia wybrano według definicji lekkiego potoku: bezpłatne, bez własnego serwera, z raportem maszynowym, aktywnie rozwijane i możliwe do przypięcia.

---

## 1. Klasy narzędzi (do 2.4.1)

### SAST: analiza statyczna kodu

**Na czym polega?** [@OWASP-DevSecOps-Guideline, `2-3-1-1`]

Narzędzie bada kod bez uruchamiania go. Prostsze dopasowuje wzorce do drzewa składni. Dokładniejsze śledzi przepływ danych od niezaufanego wejścia do niebezpiecznej operacji (*taint analysis*).

**Co mówią o tym książki?**

- Suehring: analiza statyczna jest częścią przeglądu kodu i znajduje błędy, podatności oraz problemy z utrzymaniem kodu. Tester ma dostęp do kodu, więc to testowanie „white box” [@Suehring2024, s. 59–60]. TODO: autor sprawdza w źródle, PDF s. 73–74.
- Hoffman: dobrze znajduje typowe podatności, ale daje dużo fałszywych alarmów i gorzej radzi sobie z językami dynamicznie typowanymi [@Hoffman2024, s. 301]. TODO: autor sprawdza w źródle, PDF s. 337.

*W naszym projekcie:* Python jest językiem dynamicznie typowanym, więc uwaga Hoffmana dotyczy aplikacji badawczej. Hoffman pisze o JavaScripcie, a przeniesienie na Pythona to wniosek agenta.

**Czego SAST nie zobaczy?** (`2-3-1-1`, „Strengths and limitations”)

Kontekstu działania: błędów logiki i uprawnień zależnych od stanu danych.

### SCA: analiza zależności

**Na czym polega?** [@OWASP-DevSecOps-Guideline, `2-3-2-1`]

Narzędzie ustala listę zależności, także przechodnich, i porównuje ją z bazami znanych podatności. SP 800-204D wymaga, żeby zależności były wyliczone i ocenione wobec polityki, razem z przechodnimi [@NIST-SP800-204D, pkt 5.1.4, s. 20].

**Czego SCA nie zobaczy?** [@pip-audit-README, „Security Model”]

Dokumentacja pip-audit mówi wprost, że narzędzie nie chroni przed złośliwymi pakietami. Guideline ostrzega przed tym samym: bazy CVE opisują podatności, a nie złośliwe oprogramowanie.

*W naszym projekcie:* to ta sama granica, którą 2.2.5 pokazuje na przykładzie xz-utils.

### Wykrywanie sekretów

**Na czym polega i gdzie działa?** [@OWASP-DevSecOps-Guideline, `2-2-1-2`]

Narzędzie szuka wzorców kluczy, haseł i tokenów. Guideline opisuje pięć warstw: hook lokalny, skan w CI, ochronę przy wypychaniu (*push protection*), skan historii i monitoring publicznych wycieków. Sekret, który trafił do repozytorium, trzeba uznać za ujawniony, a pierwszym krokiem jest jego wymiana.

**Skąd narzędzie wie, że to sekret?** [@Gitleaks-README, „Configuration”]

Z wyrażenia regularnego i, w części reguł, z progu entropii, czyli miary losowości ciągu.

### Skan IaC

**Na czym polega?** [@OWASP-DevSecOps-Guideline, `2-3-4-1`]

Narzędzie sprawdza kod infrastruktury przed jej utworzeniem, np. otwarte grupy bezpieczeństwa, brak szyfrowania i zbyt szerokie uprawnienia IAM.

**Jakie ma zalety i granice?** [@Brikman2022, s. 366]

Jest szybki, stabilny i nie wymaga logowania do chmury. Widzi jednak tylko to, co da się odczytać z kodu. Wykryje regułę otwartą na `0.0.0.0/0` zapisaną na stałe, ale nie taką, której wartość przychodzi ze zmiennej. TODO: autor sprawdza w źródle, PDF s. 392.

**Uwaga do tabel Brikmana:** tabele 9-1 i 9-2 (s. 365–367) pochodzą z lutego 2022. tfsec wszedł od tego czasu do Trivy (`2-3-4-1`, „Tools”), a Checkov jest u Brikmana w grupie narzędzi badających plan, choć dokumentacja Checkova opisuje skan plików IaC. Liczb z tych tabel nie cytujemy.

### Skan obrazu kontenera

**Na czym polega?** [@OWASP-DevSecOps-Guideline, `2-3-3-1`]

Narzędzie bada gotowy obraz: pakiety systemu, biblioteki aplikacji, błędną konfigurację i sekrety w warstwach. Częściowo pokrywa się z SCA, ale widzi to, co naprawdę trafiło do obrazu.

**Dlaczego wynik się starzeje?** (`2-3-3-1`, „The container vulnerability lifecycle”)

Skan pokazuje stan wiedzy z dnia skanu. Obraz się nie zmienia, a podatności przybywa.

**Skąd skaner bierze ważność?** [@Trivy-Docs, „Severity Selection”]

Najpierw od dostawcy systemu, potem z NVD. Ta sama podatność może więc mieć w Trivy inną ważność niż w NVD.

### DAST: testy działającej aplikacji

**Na czym polega?** [@OWASP-DevSecOps-Guideline, `2-4-2`]

Narzędzie wysyła żądania do uruchomionej aplikacji i ocenia odpowiedzi, bez dostępu do kodu. Znajduje m.in. brak nagłówków bezpieczeństwa i błędy konfiguracji. Nie wskaże linii kodu i pominie ścieżki, do których nie dotarło.

**Czym różni się skan pasywny od aktywnego?** [@ZAP-Baseline]

Skan baseline przechodzi po stronach i analizuje odpowiedzi, ale nie wykonuje ataków. Skan aktywny wysyła ładunki ataku. Suehring ostrzega, że nawet zwykły skan ZAP może zostać uznany za atak, więc skanuje się tylko własne systemy [@Suehring2024, s. 64]. TODO: autor sprawdza w źródle, PDF s. 78.

*W naszym projekcie:* ZAP działa pasywnie i bez logowania (ADR-0051), więc podatności, które wymagają ataku, zostają dla SAST.

**Co Hoffman mówi o porównaniu obu technik?** [@Hoffman2024, s. 301–302]

Analiza dynamiczna jest droższa i wolniejsza, ale lepiej potwierdza rzeczywiste podatności i daje mniej fałszywych alarmów. TODO: autor sprawdza w źródle, PDF s. 337–338.

### Kontrola definicji potoku

**Po co osobna klasa?** [@OWASP-DevSecOps-Guideline, `2-3-1-1`, „SAST for infrastructure code”]

Plik workflow to też kod: może zawierać wstrzyknięcie poleceń, ujawniony sekret albo zbyt szerokie uprawnienia. actionlint sprawdza głównie poprawność, a przy okazji wstrzyknięcia skryptu [@actionlint-README]. zizmor szuka problemów bezpieczeństwa [@zizmor-Docs].

*W naszym projekcie:* definicja zadania nie wymienia tej klasy. Proponuję ją dodać, bo odpowiada na ryzyka CICD-SEC-4, -5 i -8 z tabeli 2.1.

### SBOM i podpisy

**Czym jest SBOM?** [@Suehring2024, s. 101; @OWASP-DevSecOps-Guideline, `2-3-6-1`]

To spis składników oprogramowania z wersjami i dostawcami. Po ogłoszeniu podatności pozwala sprawdzić, czy dotyczy ona aplikacji. TODO: autor sprawdza w źródle, PDF s. 115.

**Co daje atestacja?** [@GitHub-Artifact-Attestations]

Wiąże artefakt z workflow, repozytorium i commitem. Samo jej wystawienie nie poprawia bezpieczeństwa, dopóki nikt jej nie sprawdza. Nie gwarantuje też, że artefakt jest bezpieczny.

**Czym różnią się SBOM i atestacja pochodzenia?** (`2-3-6-1`, „SBOM vs SLSA”)

SBOM odpowiada na pytanie „co jest w środku”, a atestacja pochodzenia na pytanie „kto, jak i z czego to zbudował”.

---

## 2. Kryteria wyboru (do 2.4.2)

Kryteria wynikają z definicji lekkiego potoku (`docs/metodyka.md`, p. 1.1) i z zasady odtwarzalności (ADR-0042, D9).

| Kryterium | Co sprawdzamy | Skąd |
|---|---|---|
| K1. Koszt i otwartość | narzędzie bezpłatne albo otwartoźródłowe | definicja lekkiego potoku |
| K2. Brak własnej infrastruktury | działa na runnerze GitHuba, bez serwera; bez konta u dostawcy skanera (warunek dodany przez agenta) | definicja lekkiego potoku |
| K3. Raport maszynowy | JSON wymagany, SARIF jako atut | bramka czyta raport; SARIF zasila alerty GitHuba [@GitHub-SARIF] |
| K4. Aktywność projektu | repozytorium niezarchiwizowane, wydanie w ostatnich 12 miesiącach | ryzyko porzuconego narzędzia |
| K5. Przypięcie wersji | digest obrazu albo suma kontrolna pakietu | odtwarzalność, CICD-SEC-8 |

**Czy kryteria powstały przed wyborem?**

Nie w tej postaci. Narzędzia wybrały E02-10 i ADR-y z listopada 2026, a tabelę K1–K5 agent ułożył 2026-12-19 z przesłanek zapisanych w tamtych dokumentach. Próg 12 miesięcy w K4 jest nowy. Tekst pracy powinien więc mówić, że kryteria **porządkują** wybór, a nie że go poprzedziły.

**Czego kryteria nie obejmują?**

Czasu. Próg 10 minut z definicji dotyczy całego potoku, a nie pojedynczego narzędzia, więc sprawdza go eksperyment.

**Dlaczego SARIF nie jest wymagany?**

pip-audit i skan baseline ZAP nie wymieniają SARIF wśród formatów raportu [@pip-audit-README; @ZAP-Baseline]. Oba zapisują JSON, a to wystarcza bramce.

**Gdzie kryteria są spełnione z zastrzeżeniem?**

- **Semgrep (K1, K5):** silnik jest na LGPL 2.1, ale reguły z rejestru mają osobną licencję, która nie jest licencją OSI [@OWASP-DevSecOps-Guideline, `2-3-1-1`, „Tools”]. Zestawu reguł nie można zapisać w publicznym repozytorium, więc jego wersję potwierdza tylko suma kontrolna (ADR-0045).
- **Atestacje GitHuba (K2):** to usługa platformy, a nie samodzielne narzędzie. Repozytorium publiczne używa jej bezpłatnie.

---

## 3. Porównanie narzędzi (do tabeli 2.3)

| Klasa | Co wykrywa | Etap | Wybrane narzędzie | Alternatywy |
|---|---|---|---|---|
| Sekrety | klucze, hasła i tokeny w kodzie i historii | PR | Gitleaks | TruffleHog, detect-secrets |
| SAST | podatne wzorce i przepływy danych w kodzie | PR | Semgrep CE, Bandit | CodeQL, SonarQube Community Build |
| SCA | znane podatności w zależnościach | PR | pip-audit | OSV-Scanner, OWASP Dependency-Check |
| IaC | błędna konfiguracja w Terraformie i Dockerfile | PR | Checkov, Trivy, hadolint | KICS, OPA/Conftest |
| Definicja potoku | wstrzyknięcia, nadmierne uprawnienia, nieprzypięte akcje | PR | actionlint, zizmor | CodeQL (zapytania dla GitHub Actions) |
| Obraz kontenera | znane podatności i sekrety w warstwach | po zbudowaniu, przed publikacją | Trivy | Grype |
| DAST | błędy widoczne w odpowiedziach aplikacji | test zbudowanego obrazu | ZAP (baseline) | Nuclei, Wapiti |
| SBOM | nie wykrywa, spisuje składniki | po zbudowaniu | Syft | Trivy, cdxgen |
| Podpisy i pochodzenie | nie wykrywa, potwierdza pochodzenie | publikacja, weryfikacja przed wdrożeniem | atestacje GitHuba i `gh attestation verify` | Cosign |

Alternatywy pochodzą z list „Tools” w rozdziałach Guideline. Wyjątkiem jest CodeQL dla GitHub Actions [@GitHub-CodeQL].

**Dlaczego nie alternatywy?** Tylko powody zapisane w ADR-ach i `docs/narzedzia.md`:

- **CodeQL:** autor nie chciał kolejnego narzędzia SAST i liczył się z dłuższym czasem PR. CodeQL działa w osobnej serii porównawczej. Kryterium K1 go nie wyklucza: program ma własną licencję GitHuba, ale dla repozytorium publicznego jest bezpłatny.
- **OSV-Scanner:** korzysta z tej samej bazy, z której korzysta tu pip-audit (ADR-0046).
- **Cosign:** weryfikacja przez GitHub CLI jest naturalna dla atestacji GitHuba i mniej podatna na błędy konfiguracji (ADR-0050).
- **Pozostałe:** repozytorium nie zapisuje powodu odrzucenia. Tekst pracy nie powinien go dopisywać.

**Aktywność projektów (K4), API GitHuba, 2026-12-19:**

| Narzędzie | Licencja | Wersja w potoku | Najnowsze wydanie |
|---|---|---|---|
| Semgrep CE | LGPL-2.1 | 1.185.0 | 1.190.0 (2026-12-17) |
| Bandit | Apache-2.0 | 1.9.4 | 1.9.4 (2026-02-25) |
| pip-audit | Apache-2.0 | 2.10.1 | 2.10.1 (2026-06-10) |
| Gitleaks | MIT | 8.30.1 | 8.30.1 (2026-03-21) |
| Checkov | Apache-2.0 | 3.4.5 | 3.4.15 (2026-12-13) |
| Trivy | Apache-2.0 | 0.76.2 | 0.77.0 (2026-12-01) |
| hadolint | GPL-3.0 | 2.15.1 | 2.17.0 (2026-12-18) |
| Syft | Apache-2.0 | 1.57.2 | 1.58.0 (2026-12-16) |
| ZAP | Apache-2.0 | 2.17.0 | 2.17.1 (2026-11-29) |
| actionlint | MIT | 1.7.12 | 1.7.12 (2026-03-30) |
| zizmor | MIT | 1.32.0 | 1.33.1 (2026-11-22) |
| GitHub CLI | MIT | 2.105.0 | 2.108.0 (2026-12-16) |

Żadne repozytorium nie jest zarchiwizowane. Wersje w potoku są starsze, bo zamrożono je przed eksperymentem.

---

## 4. Ograniczenia i wnioski (do 2.4.4)

**Dlaczego fałszywe alarmy są ważne?**

SP 800-204D zaleca narzędzia analizy kodu, ale ostrzega przed zalewaniem programistów fałszywymi alarmami, bo prowadzi to do zmęczenia alertami [@NIST-SP800-204D, pkt 3.2.2, s. 12]. Suehring dodaje drugą stronę: fałszywe alarmy zajmują czas, a narzędzie może w tym samym czasie pominąć prawdziwy problem [@Suehring2024, s. 61]. TODO: autor sprawdza w źródle, PDF s. 75.

**Czy źródła są zgodne co do fałszywych alarmów?**

Nie w pełni.

- Guideline przypisuje prostemu dopasowaniu wzorców mało fałszywych alarmów, a analizie przepływu danych więcej (`2-3-1-1`).
- Producent Semgrepa pisze odwrotnie: ograniczony zakres analizy CE może dawać więcej fałszywych alarmów niż wersja komercyjna [@Semgrep-CE, „Scanning and analyses”].
- Hoffman uważa, że analiza statyczna w ogóle daje ich dużo.

*Ocena agenta:* źródła porównują różne rzeczy, a producent ma interes w takim porównaniu. Żadne nie podaje pomiaru, więc to argument za własnym eksperymentem.

**Czy wynik skanera jest stały?**

Nie. Reguły i bazy podatności zmieniają się niezależnie od kodu. Dlatego projekt przypina bazę Trivy (ADR-0048) i zapisuje sumę zestawu reguł Semgrepa (ADR-0045).

**Czy skaner może być zagrożeniem?**

Tak. W marcu 2026 zaatakowano ekosystem Trivy, czyli narzędzia używanego w tym potoku ([@Incydent-Trivy], tabela 1.1; TODO: zweryfikować po lekturze). Skaner działa w potoku z dostępem do kodu, więc sam jest elementem łańcucha dostaw. Stąd K5 i uruchamianie narzędzi bez akcji firm trzecich.

**Wnioski dla badanego potoku**

1. Klasy się uzupełniają, więc skuteczność trzeba mierzyć dla całego zestawu, a nie dla jednego narzędzia.
2. Nakładanie się narzędzi jest celowe, np. Checkov i Trivy dla IaC. Kosztem jest więcej zgłoszeń do oceny.
3. Dokumentacja opisuje możliwości narzędzi, a nie ich skuteczność. Tę sprawdza rozdział 5.

---

## 5. Prace naukowe poza opracowaniem

[@Li2023], [@Imtiaz2021] i [@Johnson2013] dotyczą skuteczności SAST, rozbieżności narzędzi SCA i niechęci programistów do analizy statycznej. Agent zna je tylko z abstraktów, więc opracowanie ich nie streszcza. Propozycja: 2.4 ich nie cytuje, a do 5.1 i 5.3 wejdą po lekturze.

---

## 6. Pytania na obronę

**Dlaczego dwa narzędzia SAST?** Semgrep daje wiele języków i własne reguły, a Bandit jest wyspecjalizowany w Pythonie. Ich wyniki częściowo się pokrywają.

**Dlaczego nie jedno narzędzie do wszystkiego, np. Trivy?** Trivy obejmuje kilka klas, ale nie ma SAST dla kodu aplikacji ani DAST. Jedno narzędzie byłoby też jednym punktem awarii, co pokazał incydent z marca 2026.

**Czy darmowe narzędzia wystarczą?** Na to odpowiada eksperyment. Przegląd pokazuje tylko, że każda klasa ma bezpłatne narzędzie spełniające K1–K5, z zastrzeżeniami dla Semgrepa i atestacji.

**Skąd wiadomo, że wybór nie był dopasowany do podatności w eksperymencie?** Kryteria nie odwołują się do katalogu. Ryzyko dopasowania dotyczy dwóch reguł własnych Semgrepa i jest opisane w metodyce jako TW1.

---

## 7. Decyzje autora (2026-12-19)

Propozycje agenta, przyjęte przez autora po lekturze opracowania:

1. Kryteria K1–K5 wchodzą do 2.4 jako porządkujące wybór dokonany wcześniej.
2. Przegląd obejmuje dodatkową klasę „definicja potoku” (actionlint, zizmor), której nie ma w definicji zadania.
3. W pracy jest tylko tabela 2.3. Tabela aktywności projektów zostaje w tym pliku.
4. Podrozdział 2.4 nie cytuje [@Li2023], [@Imtiaz2021] i [@Johnson2013], bo agent zna je tylko z abstraktów.
