# 0060. Zarządzane usługi bezpieczeństwa AWS (GuardDuty, Inspector, Security Hub, Config) nieużyte: niedostępne na planie darmowym

- **Status:** przyjęty
- **Data:** 2026-12-06
- **Decydujący:** autor pracy
- **Powiązane:** [0020](0020-nowe-konto-aws-plan-darmowy.md), [0024](0024-architektura-aws-ec2-docker-compose.md), [0027](0027-rejestr-obrazow-ghcr.md), [0031](0031-konfiguracja-hosta-user-data.md), [0032](0032-potok-bez-poswiadczen-aws-wdrozenie-pull.md), [0046](0046-sca-pip-audit-i-dependabot.md), [0047](0047-skanowanie-iac-checkov-trivy-hadolint.md), [0048](0048-skanowanie-obrazu-trivy.md), [0053](0053-zbiorczy-raport-bezpieczenstwa.md), [0057](0057-cloudtrail-trail-zdarzen-zarzadczych.md), [0058](0058-cloudwatch-logi-i-alarmy.md), zadania E05-03, E08-05, [dziennik 2026-12-06](../log/2026-12-06.md)

## Kontekst

AWS ma zarządzane usługi bezpieczeństwa, które pokrywają część funkcji potoku DevSecOps albo uzupełniają go po wdrożeniu. Należą do nich:

- **GuardDuty:** wykrywanie zagrożeń,
- **Inspector:** podatności EC2, obrazów ECR i Lambdy, a także skan w CI/CD i skan repozytoriów,
- **Security Hub:** zbiorczy widok i ocena zgodności ze standardami (CSPM),
- **AWS Config:** historia konfiguracji i reguły zgodności,
- **natywne skanowanie obrazów ECR,**
- **IAM Access Analyzer.**

Prace z tej dziedziny używają ich w potokach dla AWS, np. Alghawli i in. łączą GuardDuty z CloudWatch i SNS [@Alghawli2024]. Recenzent może więc zapytać, czemu projekt opiera się wyłącznie na narzędziach open source w potoku oraz na CloudTrail i CloudWatch. Zadanie E08-05 wymaga tabeli usług z decyzją i kosztem.

Ograniczenia:

- **Konto działa na nowym planie darmowym ze 100 USD kredytów** (ADR-0020). Plan obsługuje tylko część usług AWS.
- **Potok nie ma poświadczeń AWS** (ADR-0032). SCP konta blokuje dostawcę OIDC.
- **Rejestrem obrazów jest GHCR, nie ECR** (ADR-0027).
- **Środowisko robocze jest efemeryczne** (ADR-0019): jedna instancja `t3.small` (2 vCPU) działa tylko w czasie pracy (ADR-0024).

## Czynniki decyzyjne

- dostępność usługi na planie darmowym konta,
- ryzyko kosztów i odwracalność zmian na koncie,
- dopasowanie do architektury (GHCR, potok bez poświadczeń, środowisko efemeryczne),
- koszt w skali projektu,
- to, czy usługa pokrywa coś, czego potok nie pokrywa.

## Rozważane opcje

1. Nie używać zarządzanych usług bezpieczeństwa AWS. Opisać je jako alternatywę, a luki jako ograniczenie.
2. Przejść na plan płatny i aktywować funkcje zaawansowane („Activate advanced AWS features”), np. na czas eksperymentu. Włączyć GuardDuty i Inspector, a Inspector porównać z Trivy.
3. Włączyć tylko usługi dostępne na planie darmowym: AWS Config, skan podstawowy ECR, walidację polityk Access Analyzera.

### Dostępność na planie darmowym

Stan strony AWS *Supported AWS services for Sign up for AWS (new)* z 2026-12-06 (strona nie podaje daty aktualizacji):

| Usługa | Status na planie darmowym |
|---|---|
| GuardDuty | nieobsługiwana (lista „not supported”) |
| Security Hub | nieobsługiwana; Security Hub CSPM nie jest wymieniony osobno |
| Detective | nieobsługiwana |
| Inspector | niewymieniony na żadnej liście. Według strony usługa spoza obu list wymaga konta zakładanego trybem „advanced” albo aktywacji funkcji zaawansowanych |
| IAM Access Analyzer | nieobsługiwany, poza walidacją polityk („Policy validation is included in the Free Tier”) |
| AWS Config, ECR | obsługiwane |
| CloudTrail, CloudWatch, Systems Manager | obsługiwane (używane: ADR-0057, ADR-0058, ADR-0024) |

Usługi nieobsługiwane da się odblokować tylko w dwóch krokach. Najpierw konto przechodzi na plan płatny, potem aktywuje funkcje zaawansowane. **Oba kroki są nieodwracalne:**

- strona *Upgrade your account*: „You cannot reverse the upgrade process”,
- strona *Activate advanced AWS features*: „Activation cannot be reversed”.

Aktywacja zdejmuje limit wydatków („Without a spend limit, you will be responsible for all costs incurred by your resources”). Lista usług planu płatnego nie zawiera GuardDuty, Security Hub, Detective ani Inspectora, więc samo przejście na plan płatny ich nie odblokowuje.

### Tabela usług

Ceny z AWS Price List API, region `eu-north-1`, bez VAT, sprawdzone 2026-12-06. Wersje cenników:

- AmazonGuardDuty `20261030005614`,
- AmazonInspectorV2 `20261125150140`,
- AWSSecurityHub `20261125150202`,
- AWSConfig `20261125150057`,
- AmazonECR `20261203144204`,
- AWSIAMAccessAnalyzer `20261108172329`.

Koszt w scenariuszu ADR-0024: jedna instancja `t3.small` (2 vCPU), praca 24/7 (730 h) albo 100 h miesięcznie.

| Usługa | Co daje | Model ceny | Koszt miesięczny (24/7 / 100 h) | Okres próbny | Dopasowanie do architektury | Odpowiednik w projekcie | Decyzja |
|---|---|---|---|---|---|---|---|
| GuardDuty | Wykrywanie zagrożeń. Analizuje zdarzenia zarządcze CloudTrail, VPC Flow Logs i zapytania DNS bez osobnego włączania tych logów. Tylko zgłasza, niczego nie blokuje. Opcjonalnie Runtime Monitoring z agentem na EC2 | 4,20 USD za 1 mln zdarzeń CloudTrail; 1,05 USD/GB logów VPC i DNS (pierwsze 500 GB); Runtime Monitoring EC2 2,40 USD za vCPU-miesiąc | Runtime Monitoring 4,80 / 0,66 USD; zdarzenia i logi: TODO: zweryfikować wolumen konta | 30 dni na region | niedostępna na planie darmowym | CloudTrail (ADR-0057), 4 alarmy CIS z filtrów metryk, Flow Logs ruchu odrzuconego (ADR-0058) | nieużyta |
| Inspector: EC2 | Podatności pakietów systemu na instancji, z agentem SSM albo bez agenta (migawki EBS) | 0,0021 USD/h (z agentem); 0,00289 USD/h (bez agenta, plus koszt migawek) | 1,53 / 0,21 USD (z agentem) | 15 dni | niedostępny na planie darmowym | `unattended-upgrades` i przypięte AMI (ADR-0028, ADR-0031); systemu hosta nikt nie skanuje | nieużyty |
| Inspector: obrazy | Ciągły skan obrazów w rejestrze: pakiety systemu i języków | 0,11 USD za pierwszy skan, 0,01 USD za ponowny | zależny od liczby obrazów | 15 dni | niedostępny; obsługuje ECR (oraz ACR i GAR), GHCR nie jest wymieniony | Trivy w potoku (ADR-0048), pip-audit (ADR-0046) | nieużyty |
| Inspector: CI/CD | SBOM tworzony na runnerze i wysyłany do API Inspectora; jest akcja GitHub | 0,03 USD za ocenę obrazu; 25 ocen bezpłatnie raz na konto | zależny od liczby przebiegów | 25 ocen | niedostępny; potok potrzebuje roli IAM z `inspector-scan:ScanSbom`, akcja loguje się przez OIDC | Trivy i Syft (ADR-0048, ADR-0049) | nieużyty |
| Inspector: code security | SAST, SCA i IaC na repozytorium | 0,18 USD za ocenę (na typ skanu) | zależny od liczby skanów | TODO: zweryfikować | niedostępny; obsługa GitHuba niepotwierdzona | Semgrep, Bandit, pip-audit, Checkov, Trivy (ADR-0045 do ADR-0047) | nieużyty |
| Security Hub (Essentials) | Zbiorczy widok, CSPM, analiza ryzyka; w cenie skany Inspectora. Wykrywanie zagrożeń GuardDuty to osobny płatny dodatek | 0,0056944 USD/h za instancję EC2; 0,0003164 USD/h za obraz kontenera | 4,16 / 0,57 USD za instancję, plus obrazy i role IAM | 30 dni | niedostępny na planie darmowym | zbiorczy raport bezpieczeństwa w potoku (ADR-0053) | nieużyty |
| Security Hub CSPM | Kontrole standardów (CIS AWS Foundations, AWS FSBP, NIST SP 800-53). Do większości kontroli wymaga AWS Config z nagrywaniem zasobów | 0,001 USD za kontrolę (pierwsze 100 tys. miesięcznie); strona cennika opisuje model zasobowy, TODO: zweryfikować, który obowiązuje | TODO: zweryfikować liczbę kontroli | 30 dni | niedostępny na planie darmowym | Checkov i Trivy na Terraformie przed wdrożeniem (ADR-0047); kontrole CloudWatch.1–14 odtworzone jako alarmy (ADR-0058) | nieużyty |
| AWS Config | Historia konfiguracji zasobów, reguły zgodności | 0,003 USD za element konfiguracji; 0,001 USD za ocenę reguły | TODO: zweryfikować; każde `apply` i `destroy` tworzy nowe elementy konfiguracji | brak | dostępny | stan Terraformu (ADR-0026) i CloudTrail (ADR-0057) | nieużyty |
| ECR: skan podstawowy | Skan pakietów systemu przy wypchnięciu obrazu albo na żądanie | cennik ECR nie ma pozycji za skan podstawowy; TODO: zweryfikować, że jest bezpłatny | 0 USD (przechowywanie ECR 0,10 USD/GB-miesiąc) | nie dotyczy | dostępny, ale rejestrem jest GHCR (ADR-0027) | Trivy (ADR-0048) | nieużyty |
| IAM Access Analyzer | Bezpłatnie: analiza dostępu zewnętrznego, walidacja i generowanie polityk. Płatnie: nieużywany dostęp, dostęp wewnętrzny, własne kontrole polityk | nieużywany dostęp 0,20 USD za rolę lub użytkownika; dostęp wewnętrzny 9,00 USD za zasób; własne kontrole 0,002 USD za wywołanie | 0 USD dla funkcji bezpłatnych | nie dotyczy | na planie darmowym tylko walidacja polityk | Checkov (polityki IAM w Terraformie) | nieużyty |

Przeliczenia:

- 2 vCPU × 2,40 = 4,80 USD; 4,80 × 100/730 = 0,66 USD,
- 0,0021 × 730 = 1,53 USD; 0,0021 × 100 = 0,21 USD,
- 0,0056944 × 730 = 4,16 USD; 0,0056944 × 100 = 0,57 USD.

## Decyzja

Wybrano **opcję 1: projekt nie używa zarządzanych usług bezpieczeństwa AWS.** Decyzje autora z 2026-12-06. Pytania i opcje przygotował agent jako pytania recenzenta, a autor wybrał odpowiedzi z listy.

| # | Pytanie | Odpowiedź autora |
|---|---|---|
| U1 | Czemu nie GuardDuty, Security Hub ani Inspector? | **Są niedostępne na planie darmowym.** Odblokowanie wymaga dwóch nieodwracalnych kroków, które zdejmują limit wydatków konta. To przeczy ADR-0020. |
| U2 | Czemu nie przejść na plan płatny choćby na czas eksperymentu i porównać Inspector z Trivy? (opcja 2) | **Ryzyko kosztów.** Automatyczne zamknięcie konta po wyczerpaniu kredytów jest zabezpieczeniem budżetu, a nieodwracalna aktywacja je usuwa. Porównanie Inspectora z Trivy zostaje jako kierunek dalszych prac. |
| U3 | Czemu nie użyć usług dostępnych na planie darmowym: AWS Config, skanu podstawowego ECR, walidacji polityk Access Analyzera? (opcja 3) | **Żadnej nie włączamy.** Config dubluje stan Terraformu i CloudTrail, a w środowisku efemerycznym każde `apply` tworzy płatne elementy konfiguracji. Skan ECR odpada przy GHCR. Polityki IAM w Terraformie sprawdza Checkov. |
| U4 | Jak opisać luki? | **Jako ograniczenie w 6.3 i rekomendację** dla zespołów na koncie płatnym: najpierw GuardDuty i Inspector EC2, z szacunkiem kosztu z tego ADR. |

Autor wskazał jeden powód rezygnacji z GuardDuty, Security Hub i Inspectora: ich niedostępność na planie konta. Inne fakty z tabeli nie są jego powodami, ale wzmacniają decyzję i trafiają do konsekwencji:

- integracja Inspectora z CI/CD wymaga poświadczeń AWS w potoku (ADR-0032),
- Inspector nie skanuje obrazów w GHCR.

## Konsekwencje

- (+) Konto zostaje na planie darmowym z limitem wydatków. Wyczerpanie kredytów nadal je zamyka (ADR-0020).
- (+) Potok zostaje bez poświadczeń AWS (ADR-0032), a wyniki skanowania zależą wyłącznie od narzędzi open source z przypiętymi wersjami. To ułatwia odtworzenie eksperymentu na innym koncie albo u innego dostawcy.
- (+) Brak dodatkowych kosztów. Przy jednej instancji wyniosłyby one kilka USD miesięcznie przy pracy 24/7.
- (−) **Brak wykrywania zagrożeń w czasie działania** (GuardDuty). Alarmy z filtrów metryk (ADR-0058) wykrywają tylko zdefiniowane z góry wzorce w CloudTrail, bez anomalii i wywiadu o zagrożeniach.
- (−) **Brak skanu podatności systemu hosta** (Inspector EC2). Trivy skanuje obraz aplikacji, ale nie Ubuntu na instancji. Aktualizacje bezpieczeństwa przychodzą przez `unattended-upgrades` (ADR-0031) bez raportu o stanie.
- (−) **Brak ciągłej oceny zgodności konfiguracji po wdrożeniu** (Security Hub CSPM, Config). Checkov i Trivy sprawdzają Terraform przed `apply`, ale zmiany ręczne w konsoli i dryf konfiguracji widać tylko w CloudTrail.
- (−) Projekt różni się od prac, które używają usług natywnych AWS, np. GuardDuty w [@Alghawli2024]. To wątek do dyskusji w 2.3 i 6.3.
- Do 6.3: trzy luki wyżej jako ograniczenie. Do rekomendacji: zespół na koncie płatnym zaczyna od GuardDuty (wykrywanie zagrożeń bez zmian w potoku) i Inspector EC2 (system hosta). Szacunek kosztu jest w tabeli.
- Dalsze prace: porównanie Inspectora (skan w CI/CD albo ECR) z Trivy na tym samym katalogu podatności.
- Otwarte TODO:
  - wolumen zdarzeń CloudTrail na koncie (do kosztu GuardDuty),
  - model cenowy Security Hub CSPM (za kontrolę czy za zasób),
  - bezpłatność skanu podstawowego ECR,
  - czy niewykorzystane kredyty przechodzą na plan płatny (strona *Upgrade your account* nie mówi tego wprost).

## Źródła

- [@Alghawli2024]: potok dla AWS z GuardDuty, CloudWatch i SNS (notatka `docs/notes/alghawli2024-pytania.md`).
- AWS Price List API, cenniki `eu-north-1` (wersje w sekcji „Tabela usług”), sprawdzone 2026-12-06: https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/
- AWS, *Supported AWS services for Sign up for AWS (new)*, sprawdzone 2026-12-06: https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html
- AWS, *Upgrade your account*, sprawdzone 2026-12-06: https://docs.aws.amazon.com/accounts/latest/reference/upgrade-account.html
- AWS, *Activate advanced AWS features*, sprawdzone 2026-12-06: https://docs.aws.amazon.com/accounts/latest/reference/activate-advanced-features.html
- AWS GuardDuty, *Foundational data sources*, *Estimating GuardDuty cost*, *Runtime Monitoring*, sprawdzone 2026-12-06: https://docs.aws.amazon.com/guardduty/latest/ug/guardduty_data-sources.html , https://docs.aws.amazon.com/guardduty/latest/ug/monitoring_costs.html , https://docs.aws.amazon.com/guardduty/latest/ug/runtime-monitoring.html
- Amazon Inspector, *What is Amazon Inspector*, *CI/CD integration*, *Configuring an AWS account for CI/CD*, cennik, sprawdzone 2026-12-06: https://docs.aws.amazon.com/inspector/latest/user/what-is-inspector.html , https://docs.aws.amazon.com/inspector/latest/user/scanning-cicd.html , https://docs.aws.amazon.com/inspector/latest/user/configure-cicd-account.html , https://aws.amazon.com/inspector/pricing/
- AWS, akcja *vulnerability-scan-github-action-for-amazon-inspector* (README), sprawdzone 2026-12-06: https://github.com/aws-actions/vulnerability-scan-github-action-for-amazon-inspector
- Amazon ECR, *Scan images for software vulnerabilities*, sprawdzone 2026-12-06: https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-scanning.html
- AWS Security Hub, *What is Security Hub CSPM*, *Enabling AWS Config*, cennik, sprawdzone 2026-12-06: https://docs.aws.amazon.com/securityhub/latest/userguide/what-is-securityhub.html , https://docs.aws.amazon.com/securityhub/latest/userguide/securityhub-prereq-config.html , https://aws.amazon.com/security-hub/pricing/
- AWS Config, cennik, sprawdzone 2026-12-06: https://aws.amazon.com/config/pricing/
- IAM Access Analyzer, cennik, sprawdzone 2026-12-06: https://aws.amazon.com/iam/access-analyzer/pricing/
