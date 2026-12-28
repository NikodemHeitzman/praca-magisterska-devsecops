# DevSecOps w chmurze AWS: pytania kontrolne z odpowiedziami (do podrozdziału 2.3)

Ściąga do podrozdziału 2.3 i na obronę (zadanie E10-03).

- Odpowiedzi opracował agent (Claude Code) 2026-12-14 na podstawie stron AWS i GitHub pobranych tego dnia oraz tekstu PDF trzech źródeł z rejestru. Fragmenty „w naszym projekcie” i „ocena agenta” to propozycje agenta, a nie treść źródeł.
- Strony AWS i GitHub nie mają numerów stron ani dat wydania. Miejsce wskazuje nazwa sekcji, a w bibliografii data dostępu.
- **Strony w PDF:** Brikman: strona książki + 26. Janczewski: strona czasopisma − 76. Alghawli: numeracja rękopisu z arXiv, taka sama jak w przeglądarce.

---

## Najpierw w pięciu zdaniach

1. W chmurze bezpieczeństwo dzieli się między dostawcę i klienta, a granica zależy od wybranej usługi.
2. Potok CI/CD działa poza AWS, więc jego tożsamość wobec chmury jest osobnym problemem: stałe klucze, poświadczenia tymczasowe przez OIDC albo brak poświadczeń (model pull).
3. Federacja OIDC jest bezpieczna tylko wtedy, gdy polityka zaufania ogranicza repozytorium i gałąź.
4. CloudTrail zapisuje operacje na koncie, ale domyślnie nie zapisuje operacji na danych.
5. Skan w potoku bada obraz przed wdrożeniem, a usługi AWS obserwują to, co już działa, więc się uzupełniają.

---

## 1. Model współodpowiedzialności (do 2.3.1)

**Jak AWS dzieli odpowiedzialność?** [@AWS-Shared-Responsibility, sekcja „Overview”]

AWS odpowiada za bezpieczeństwo **chmury**: sprzęt, oprogramowanie, sieć i obiekty, w których działają usługi. Klient odpowiada za bezpieczeństwo **w chmurze**, a zakres jego obowiązków zależy od wybranych usług.

**Co zostaje po stronie klienta w EC2, a co w S3?** (sekcja „Customer responsibility”)

| | EC2 (IaaS) | S3, DynamoDB (usługi abstrakcyjne) |
|---|---|---|
| System operacyjny | klient: aktualizacje i poprawki | AWS |
| Aplikacja i narzędzia | klient | platforma po stronie AWS |
| Zapora (grupa bezpieczeństwa) | klient | strona nie wymienia |
| Dane, szyfrowanie, uprawnienia IAM | klient | klient |

**Co to są kontrole współdzielone?** (sekcja „Shared Controls”)

Obie strony wykonują tę samą kontrolę w swojej warstwie. Przykład: AWS łata infrastrukturę, a klient system gościa i aplikacje. Tak samo jest z konfiguracją.

*W naszym projekcie:* aplikacja działa na EC2 (ADR-0024), więc system hosta należy do nas. Aktualizuje go `unattended-upgrades`, ale nikt go nie skanuje (ADR-0060).

**Uwaga do cytowania:** strona nie wymienia Fargate. Zdanie, że Fargate zdejmuje z klienta system operacyjny, wymaga osobnego źródła. TODO: zweryfikować albo pominąć.

**Co o wyzwaniach chmury pisze literatura?** [@Janczewski2025, s. 81–82]

- Za Rittinghouse’em i Ransome’em (2010): współdzielona odpowiedzialność, wielodostępność, ryzyko utraty kontroli nad danymi i złożone zarządzanie tożsamością.
- Za raportem Gartnera (2021): większość naruszeń w chmurze wynika z błędów konfiguracji i złego zarządzania tożsamością.

*Ocena agenta:* to cytowania wtórne. Tezy Gartnera lepiej nie podawać jako faktu: według bibliografii artykułu to raport o testowaniu bezpieczeństwa aplikacji, a nie o naruszeniach w chmurze.

---

## 2. Tożsamość i dostęp potoku (do 2.3.2)

**Czego AWS wymaga od obciążeń, które korzystają z konta?** [@AWS-IAM-Best-Practices, „Require workloads to use temporary credentials…”]

Tymczasowych poświadczeń przez role IAM. Na EC2 i Lambdzie dostarcza je sama platforma. Zarządzane platformy CI/CD są wymienione wprost jako obciążenia spoza AWS, które też mogą ich używać, ale trzeba im je dostarczyć, np. przez wymianę tokenu JWT (`AssumeRoleWithWebIdentity`).

**Co to znaczy „najmniejsze uprawnienia”?** (sekcja „Apply least-privilege permissions”)

Nadaje się tylko uprawnienia potrzebne do zadania: określone działania, na określonych zasobach, pod określonymi warunkami.

**Jak działa OIDC w GitHub Actions?** [@GitHub-OIDC, „How OIDC integrates with GitHub Actions”]

1. W chmurze powstaje relacja zaufania do dostawcy OIDC GitHuba i rola.
2. Przy każdym zadaniu GitHub wystawia podpisany token z opisem przebiegu: repozytorium, gałąź, workflow.
3. Chmura porównuje pole `sub` i inne pola z warunkami roli.
4. Jeśli się zgadzają, wydaje krótkotrwały token ważny tylko przez to zadanie.

**Co daje to w porównaniu ze stałymi kluczami?** (sekcja „Benefits of using OIDC”)

W GitHubie nie ma kopii poświadczeń chmury, dostępem sterują narzędzia chmury, a token sam wygasa.

**Co mówi o tym książka?** [@Brikman2022, s. 204–206]

GitHub Actions od 2021 r. pozwala połączyć CI z chmurą bez ręcznego zarządzania poświadczeniami (s. 204). Warunek w polityce roli ogranicza repozytoria i gałęzie (s. 205), żeby przypadkiem nie wpuścić wszystkich repozytoriów GitHuba (s. 206). TODO: autor sprawdza w źródle, PDF s. 230–232.

**Gdzie jest pułapka?** [@AWS-IAM-OIDC-Role, „Configuring a role for GitHub OIDC identity provider”]

Bez ograniczenia `sub` do organizacji lub repozytorium rolę mogłyby przyjąć workflow z cudzych repozytoriów. IAM odrzuca politykę bez tego warunku albo z samym symbolem wieloznacznym. Nadal przyjmie jednak warunek szeroki, np. całą organizację. GitHub też każe podać co najmniej jeden warunek [@GitHub-OIDC-AWS, „Prerequisites”].

**Dlaczego nasz potok nie używa OIDC?** [@AWS-Project-SCP, „Service control policies for the Free Tier for projects”]

Konto z nowej rejestracji AWS podlega polityce organizacji zarządzanej przez AWS. Instrukcja `DenyIAMRestrictedActions` odrzuca `iam:*Provider*`, czyli tworzenie dostawcy tożsamości. Taką instrukcję mają polityki planu darmowego i płatnego, a żadnej z nich nie można zmienić.

*W naszym projekcie:* wybraliśmy model pull (ADR-0032). Potok nie ma żadnych poświadczeń AWS, a instancja sama pobiera obraz. Przejęcie runnera nie daje dostępu do konta. Ryzyko przechodzi na rejestr: kto może opublikować obraz pod śledzonym tagiem, ten wpływa na wdrożenie. W wariancie B instancja wymaga dlatego ważnej atestacji pochodzenia.

**Czy model pull jest lepszy od OIDC?** (ocena agenta)

Nie da się tego stwierdzić ogólnie. OIDC ogranicza czas życia poświadczeń, a model pull usuwa je z potoku. Ceną modelu pull jest to, że potok nie widzi wyniku wdrożenia.

---

## 3. Logowanie i monitoring (do 2.3.3)

**Co zapisuje CloudTrail?** [@AWS-CloudTrail-Concepts, „CloudTrail events”]

| Typ zdarzeń | Przykład | Domyślnie w trailu |
|---|---|---|
| zarządcze | zmiana polityki IAM, utworzenie podsieci | tak |
| danych | operacje na obiektach S3 | nie, dodatkowo płatne |
| aktywności sieciowej | strona opisuje je osobno | nie |
| Insights | nietypowa liczba wywołań lub błędów | nie |

Bez własnego traila zostaje historia zdarzeń: 90 dni zdarzeń zarządczych w danym regionie.

**Po co CloudWatch Logs, skoro jest CloudTrail?** [@AWS-CloudWatch-Logs, „What is Amazon CloudWatch Logs?”]

CloudTrail odpowiada na pytanie, kto co zrobił na koncie. CloudWatch Logs zbiera logi systemów i aplikacji oraz samego CloudTrail, a filtry zamieniają je w metryki, na których można oprzeć alarmy.

*W naszym projekcie:* cztery alarmy na zdarzeniach CloudTrail i logi kontenerów w CloudWatch (ADR-0057, ADR-0058). CloudTrail nie widzi naszych odczytów stanu Terraformu w S3 ani poleceń wewnątrz instancji. Ponieważ potok nie ma tożsamości w AWS, ślad wdrożeń jest w GitHubie i w atestacjach. Odpowiada to na CICD-SEC-10 z tabeli 2.1.

---

## 4. Skanowanie obrazów i usługi bezpieczeństwa AWS (do 2.3.4)

**Czym różni się skan podstawowy od rozszerzonego w ECR?** [@AWS-ECR-Scanning]

| | Podstawowy | Rozszerzony (Inspector) |
|---|---|---|
| Zakres | pakiety systemu | pakiety systemu i języków |
| Kiedy | ręcznie albo przy wypchnięciu | przy wypchnięciu albo ciągle |

Skan ciągły ma znaczenie, bo obraz się nie zmienia, a lista znanych podatności tak. *W naszym projekcie* ten sam obraz dał 3 zgłoszenia ponad progiem na bazie z 2026-11-08 i 16 CVE na bazie z 2026-11-25 (E07-07).

**Co robią pozostałe usługi?**

| Usługa | Co robi | Odpowiednik w projekcie |
|---|---|---|
| GuardDuty [@AWS-GuardDuty] | wykrywa zagrożenia na podstawie CloudTrail, VPC Flow Logs i zapytań DNS; nie trzeba włączać tych logów | alarmy na CloudTrail, tylko dla wzorców z góry |
| Inspector [@AWS-Inspector] | ciągle skanuje EC2, obrazy w ECR i Lambdę | Trivy i pip-audit w potoku, bez skanu hosta |
| Security Hub CSPM [@AWS-Security-Hub-CSPM] | ocenia konto według standardów (CIS, NIST, FSBP) i zbiera zgłoszenia; większość kontroli wymaga AWS Config | Checkov i Trivy na Terraformie przed wdrożeniem |

**Dlaczego ich nie używamy?** [@AWS-Supported-Services-New]

GuardDuty i Security Hub są na liście usług nieobsługiwanych na nowym typie konta, chyba że aktywuje się funkcje zaawansowane. Inspectora strona nie wymienia, a usługi spoza list też wymagają tej aktywacji. Autor zrezygnował z niej, bo jest nieodwracalna i zdejmuje limit wydatków (ADR-0060).

**Rozbieżność do wyjaśnienia:** ADR-0060 podaje, że Inspector obsługuje też rejestry ACR i GAR. Strona *What is Amazon Inspector?* z 2026-12-14 wymienia tylko ECR. W pracy piszemy „ECR”, resztę: TODO: zweryfikować.

---

## 5. Jak robią to inni (do 2.3.5)

**Jak wygląda najbliższa praca pokrewna?** [@Alghawli2024, rękopis s. 16–18]

- Klaster w AWS z Terraformem i Dockerem, obrazy w prywatnym ECR, logi w CloudWatch, powiadomienia SNS i GuardDuty (s. 16–17).
- Dla Terraformu zaleca użytkownika IAM z prawami administratora i dostępem programowym (s. 17).
- Potok Jenkins ma jeden skaner, SonarQube, a obraz trafia do ECR (s. 18).

*Ocena agenta:* zalecenie administratora kłóci się z zasadą najmniejszych uprawnień i z poświadczeniami tymczasowymi, które zaleca AWS. To dobry kontrast do 2.3.2. Praca nie mierzy skuteczności skanera.

**Strony:** pochodzą z rękopisu. Wersja wydawcy (s. 136–149) jest w otwartym dostępie, ale ScienceDirect blokuje odczyt automatyczny, więc agent jej nie sprawdził. TODO: autor podaje strony z wersji wydawcy albo cytujemy numer rozdziału (5.2).

**Co wnosi Janczewski?** [@Janczewski2025, s. 85]

Ankietowani eksperci najbardziej cenią narzędzia CSPM, które wykrywają błędną konfigurację chmury, i skanery kontenerów. Artykuł nie podaje liczby respondentów, więc to deklaracje, a nie dowód skuteczności.

---

## 6. Pytania, które może zadać recenzent

**„Skoro AWS i GitHub zalecają OIDC, dlaczego praca go nie używa?”**

Próbowaliśmy. Polityka konta nowego typu odrzuca utworzenie dostawcy tożsamości, a zniesienie tego ograniczenia wymaga nieodwracalnej aktywacji funkcji zaawansowanych (ADR-0032). Model pull spełnia ten sam cel, czyli brak stałych kluczy w potoku, a nawet idzie dalej, bo potok nie ma żadnych.

**„Czy skan obrazu w potoku wystarczy?”**

Nie. Pokazuje stan w dniu skanu i nie obejmuje systemu hosta. Nowe podatności w działającym obrazie wykrywa dopiero skan ciągły albo ponowny skan. To ograniczenie opisuje rozdział 6.

**„Za co odpowiada AWS, a za co autor pracy?”**

AWS za infrastrukturę, my za system na EC2, kontenery, dane, grupy bezpieczeństwa i uprawnienia IAM.
