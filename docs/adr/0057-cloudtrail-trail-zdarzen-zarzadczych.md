# 0057. CloudTrail: wieloregionowy trail zdarzeń zarządczych w warstwie stałej, SSE-S3, walidacja integralności, bez zdarzeń danych

- **Status:** przyjęty
- **Data:** 2026-12-01
- **Decydujący:** autor pracy
- **Powiązane:** [0019](0019-srodowisko-efemeryczne-aws.md), [0026](0026-stan-terraform-i-warstwy.md), [0029](0029-uprawnienia-uzytkownika-terraform.md), [0030](0030-region-aws-eu-north-1.md), [0032](0032-potok-bez-poswiadczen-aws-wdrozenie-pull.md), [0047](0047-skanowanie-iac-checkov-trivy-hadolint.md), [0052](0052-polityka-wyjatkow-bramek.md), [0054](0054-zamrozenie-wariantu-b.md) (P8), zadania E08-01, E08-02, E08-04, E15-08, [dziennik 2026-12-01](../log/2026-12-01.md)

## Kontekst

Epik E08 ma zapewnić audytowalność działań w potoku i w AWS. Konto AWS bez żadnej konfiguracji pokazuje zdarzenia zarządcze z ostatnich 90 dni w CloudTrail Event history. Nie ma jednak żadnego traila (sprawdzone 2026-12-01, `DescribeTrails` z `includeShadowTrails`: pusta lista). Definicja E08-01 wymaga traila zdarzeń zarządczych do S3 z szyfrowaniem i walidacją integralności plików logów, zdefiniowanego w Terraformie.

Ograniczenia:

- konto z rejestracji „Sign up for AWS (new)” ma niezmienialne SCP. `RegionFloor` dopuszcza tylko `eu-north-1`, `us-east-1` i `us-west-2`. `UsEast1Partitional` w `us-east-1` odrzuca wszystkie akcje CloudTrail poza `LookupEvents`, więc traila nie da się utworzyć w `us-east-1` ([ADR-0030](0030-region-aws-eu-north-1.md); AWS, *Managed policies for your organization*),
- według dokumentacji tego typu konta funkcje wieloregionowe nie są obsługiwane w żadnej usłudze (AWS, *Supported AWS services for Sign up for AWS (new)*). CloudTrail jest na liście usług planu darmowego,
- zdarzenia usług globalnych (IAM, STS, logowanie do konsoli) CloudTrail zapisuje w regionie, w którym działa usługa globalna (AWS, *AWS Regions for your projects*). Trail jednoregionowy poza `us-east-1` ich nie dostaje, bo `include_global_service_events` działa tylko w trailu wieloregionowym albo w trailu z regionem domowym `us-east-1` (AWS, dokumentacja API `UpdateTrail`),
- skan IaC wariantu B (ADR-0047) obejmuje `infra/terraform/shared/`, a plik wyjątków bramek jest zamrożony w tagu `pipeline-b-v1` (ADR-0054, P5),
- koszt: 100 USD kredytów do 2027-05-10 ([ADR-0020](0020-nowe-konto-aws-plan-darmowy.md)).

## Czynniki decyzyjne

- audytowalność całego projektu, także po upływie 90 dni,
- wykrywalność zmian i usunięć logów,
- koszt,
- prostota i zgodność z decyzjami dla kubełka stanu (ADR-0026),
- zgodność z wytycznymi (OWASP CICD-SEC-10, NIST),
- wpływ na zamrożony wariant B.

## Rozważane opcje

| Sprawa | Opcje (pierwsza wybrana) |
|---|---|
| T1. Trail czy tylko Event history | własny trail do S3; tylko Event history (90 dni, bez kosztów i kodu) |
| T2. Zasięg | trail wieloregionowy z usługami globalnymi; trail jednoregionowy `eu-north-1` |
| T3. Szyfrowanie logów | SSE-S3; SSE-KMS z kluczem zarządzanym przez klienta |
| T4. CloudWatch Logs | integracja dopiero w E08-02; grupa logów i rola od razu w E08-01 |
| T5. Retencja plików logów | bez wygasania (do E15-08); 365 dni; 90 dni |
| T6. Ochrona przed usunięciem | wersjonowanie, `prevent_destroy` i walidacja digestów; S3 Object Lock w trybie governance; same digesty |
| T7. Zdarzenia danych | tylko zdarzenia zarządcze (odczyt i zapis); dodatkowo zdarzenia danych S3 |
| T8. Plan awaryjny, gdy trail wieloregionowy zostanie odrzucony | trail jednoregionowy `eu-north-1` z opisem luki; wstrzymanie i ponowna analiza |
| T9. Nowe trafienia skanu IaC a zamrożenie B | wyjątki na `main` teraz, tag `pipeline-b-v2` raz po E08-02, przed pilotażem E09; tag `pipeline-b-v2` w tym zadaniu; trail poza skanowanym katalogiem |

## Decyzja

Opcje przygotował agent, autor wybrał w każdej sprawie (wywiad 2026-12-01). W T2–T6, T8 i T9 autor wybrał rekomendację agenta.

| # | Decyzja | Powody autora |
|---|---|---|
| T1 | Własny trail `devsecops-thesis-trail` do kubełka `devsecops-thesis-cloudtrail-7602609f`, w warstwie stałej (`infra/terraform/shared/cloudtrail.tf`) | retencja ponad 90 dni (ślad całego projektu do obrony), integralność logów (Event history nie ma digestów), podstawa alarmów z E08-02, zgodność z wytycznymi |
| T2 | Trail wieloregionowy (`is_multi_region_trail`) ze zdarzeniami usług globalnych | rejestruje działania w każdym regionie, także próby w regionach zablokowanych przez SCP, i zdarzenia usług globalnych |
| T3 | SSE-S3 (`AES256`) dla kubełka logów, bez klucza KMS dla traila | koszt, prostota, kontem administruje jedna osoba, spójność z kubełkiem stanu |
| T4 | Trail tylko do S3. Grupę logów, rolę CloudTrail, filtr metryk i alarm dokłada E08-02 w `cloudwatch.tf` | mniejsze zadanie, czystszy podział |
| T5 | Bez wygasania plików logów, w tym wersji nieaktualnych. Kubełek zostaje do E15-08 | wolumen kilku MB miesięcznie (TODO: zweryfikować po miesiącu działania), ślad całego projektu |
| T6 | Wersjonowanie kubełka, `prevent_destroy`, walidacja integralności (`enable_log_file_validation`), polityka tylko-TLS. Bez Object Lock | wykrywa usunięcie i zmianę, nie utrudnia sprzątania w E15-08 |
| T7 | Tylko zdarzenia zarządcze, odczyt i zapis (`read_write_type = "All"`) | koszt, mała wartość w tym projekcie, lekki potok |
| T8 | Jeśli `apply` odrzuci trail wieloregionowy: trail jednoregionowy w `eu-north-1`. Zdarzenia IAM i STS zostają wtedy tylko w Event history `us-east-1` (90 dni, `LookupEvents` dopuszczone przez SCP). Luka do opisu w 5.3 | wybór rekomendacji |
| T9 | 12 nowych trafień skanu IaC dla `cloudtrail.tf` trafia do `.github/gate-exceptions.yaml` na `main` w tym zadaniu (zgoda autora 2026-12-01, tabela niżej). Tag `pipeline-b-v2` według ADR-0054 (P8) powstaje raz, po E08-02, przed pilotażem E09 | wybór rekomendacji; E08-02 i tak zmieni trafienia (CloudWatch) |

Decyzje agenta:

- **Polityka kubełka** według wymagań CloudTrail: `s3:GetBucketAcl` i `s3:PutObject` do `AWSLogs/<konto>/` dla `cloudtrail.amazonaws.com`, z warunkiem `aws:SourceArn` równym ARN tego traila (ochrona przed „confused deputy”), oraz odrzucenie połączeń bez TLS jak w innych kubełkach projektu. ARN traila jest składany z nazwy, bo polityka musi istnieć przed trailem.
- **Kubełek** jak kubełek stanu: `BucketOwnerEnforced`, blokada publicznego dostępu, lifecycle tylko z przerwaniem niedokończonych przesyłań po 7 dniach. Ten sam losowy przyrostek nazwy co kubełek stanu.
- **Uprawnienia użytkownika `terraform`** ([ADR-0029](0029-uprawnienia-uzytkownika-terraform.md)): nowe instrukcje `CloudTrailProjectTrail` (zarządzanie trailami z prefiksem `devsecops-thesis-` w `eu-north-1`) i `CloudTrailReadInRegion` (`DescribeTrails`, `ListTrails`, `ListPublicKeys` w `eu-north-1`; ostatnia jest potrzebna do `aws cloudtrail validate-logs`). Kubełek obejmuje istniejąca instrukcja `S3ProjectBuckets`.

### Co trail rejestruje, a czego nie

Rejestruje (zdarzenia zarządcze, wszystkie regiony):

- wywołania API płaszczyzny sterowania wszystkich usług, odczyt i zapis, z tożsamością, adresem IP, `userAgent` i wynikiem,
- wywołania odrzucone, także przez SCP, z `errorCode` (np. `AccessDenied`, `Client.UnauthorizedOperation`, jak w teście sprzątania w ADR-0034),
- zdarzenia usług globalnych: zmiany IAM, `AssumeRole`, logowanie do konsoli (także na root),
- działania użytkownika `terraform` (`apply`, `destroy`), roli instancji (np. SSM) i roli sprzątania (EventBridge Scheduler),
- `StartSession` i `SendCommand` Systems Manager.

Nie rejestruje:

- zdarzeń danych: odczytów i zapisów obiektów S3 (stan Terraformu, załączniki, same pliki logów), wywołań Lambda i podobnych. Są płatne: 0,10 USD za 100 000 zdarzeń (cennik CloudTrail, sprawdzone 2026-12-01),
- zdarzeń aktywności sieciowej i CloudTrail Insights (płatne, niewłączone),
- tego, co dzieje się w systemie instancji: poleceń w sesji SSM, działań `docker compose` i agenta wdrożenia poza wywołaniami API AWS. To jest zakres logów aplikacji i hosta (E08-02),
- działań w GitHubie: potok nie ma tożsamości w AWS ([ADR-0032](0032-potok-bez-poswiadczen-aws-wdrozenie-pull.md)), więc nie ma `AssumeRoleWithWebIdentity`. Ślad wdrożeń jest w historii przebiegów i w atestacjach (E08-03),
- zdarzeń sprzed włączenia traila. Te są tylko w Event history (90 dni wstecz).

Pliki logów trafiają do S3 z opóźnieniem (TODO: zweryfikować typowy czas dostarczenia w dokumentacji CloudTrail). Pliki digest powstają co godzinę i zawierają skróty SHA-256 plików logów z podpisem SHA-256 z RSA (AWS, *Validating CloudTrail log file integrity*; CloudTrail FAQ). Obserwacja z 2026-12-01 (jeden przebieg): pierwszy plik logu dotarł około 8 minut po włączeniu traila, a digest za godzinę 12:54–13:54 UTC dopiero między 14:08 a 14:10 UTC.

### Wyjątki bramki `iac` (T9)

Lokalny przebieg Checkov i Trivy config z obrazów i pakietów zamrożonych w `pipeline-b-v1` dał 12 nowych trafień w `infra/terraform/shared/cloudtrail.tf`. Z wyjątkami bramka `iac` przechodzi: 22 trafienia Checkova i 13 trafień Trivy, wszystkie objęte wyjątkami, 0 blokujących.

| Reguły | Powód (zatwierdzony przez autora 2026-12-01) |
|---|---|
| CKV_AWS_35, CKV_AWS_145, AWS-0015, AWS-0132 | SSE-S3 zamiast klucza KMS (T3) |
| CKV2_AWS_10, AWS-0162 | integracja z CloudWatch Logs w E08-02 (T4); wpisy do usunięcia w E08-02 |
| CKV_AWS_18, AWS-0089, AWS-0163 | brak logów dostępu S3 dla kubełka logów: wywołania API na kubełku rejestruje sam trail, dostęp do obiektów wymagałby płatnych zdarzeń danych (T7), a kubełek na logi dostępu potrzebowałby własnego logowania |
| CKV_AWS_144 | brak replikacji międzyregionowej: SCP konta (ADR-0030), koszt drugiego kubełka; wersjonowanie i digesty (T6) |
| CKV2_AWS_62 | brak powiadomień S3: cel powiadomień kosztuje, zmiany logów pokazują digesty |
| CKV_AWS_252 | brak tematu SNS dla dostarczanych plików: nikt nie odbiera powiadomienia o każdym pliku, alarmy daje CloudWatch (E08-02) |

## Konsekwencje

- (+) Ślad działań w koncie z całego okresu projektu, niezależny od okna 90 dni Event history. Materiał do mapy audytowalności (E08-04) i do 4.5.
- (+) Usunięcie albo zmianę pliku logu wykrywa `aws cloudtrail validate-logs`. Wersjonowanie pozwala odzyskać usunięty plik. Test 2026-12-01 (profil `terraform`, okres 12:54–14:10 UTC): `2/2 digest files valid`, `4/4 log files valid`. Digesty powstały dla 17 regionów, a pliki logów do tej chwili tylko w `eu-north-1`, bo w tym czasie nie było zdarzeń usług globalnych.
- (+) Pierwsza kopia zdarzeń zarządczych jest bezpłatna (cennik CloudTrail, sprawdzone 2026-12-01). Koszt to tylko przechowywanie w S3.
- (+) Wyjątki AWS-0089 i CKV_AWS_18 dla kubełków stanu i załączników, uzasadnione w E07-06 odwołaniem do E08-01, mają teraz pokrycie w kodzie, w zakresie zdarzeń zarządczych.
- (−) Ochrona jest wykrywająca, nie zapobiegająca: osoba z uprawnieniami administratora może zatrzymać trail albo usunąć logi. `StopLogging` i `DeleteTrail` same są zdarzeniami zarządczymi, więc zostają w Event history, a alarm na nie może dodać E08-02.
- (−) Zdarzenia danych S3 nie są rejestrowane, więc odczyt stanu Terraformu albo załączników nie zostawia śladu w trailu. Materiał do 5.3.
- (+) Konto „Sign up for AWS (new)” przyjęło trail wieloregionowy mimo ogólnego zapisu w dokumentacji o braku funkcji wieloregionowych. Wynik `apply` 2026-12-01: `IsMultiRegionTrail: true`, `IncludeGlobalServiceEvents: true`, `LogFileValidationEnabled: true`, rejestrowanie od 12:54:28 UTC. Plan awaryjny T8 nie był potrzebny.
- (−) `main` odjeżdża od `pipeline-b-v1` w pliku wyjątków. Seria i pilotaż muszą użyć `pipeline-b-v2` (T9), inaczej czysta wersja z `cloudtrail.tf` zostanie zablokowana przez bramkę `iac`.
- (−) Autor musi zaktualizować politykę `devsecops-thesis-terraform` w konsoli AWS przed `apply`.
- Kubełek logów i trail mają `prevent_destroy` (kubełek) albo zależą od niego (trail). E15-08 musi zdjąć `prevent_destroy` i opróżnić kubełek z wersjami.
- Koszt KMS (T3) nie został sprawdzony w cenniku: TODO: zweryfikować, jeśli opis w pracy poda kwotę.

## Źródła

Źródła spoza rejestru `Zrodla/` (rejestrowane dopiero przy cytowaniu w tekście pracy, zob. `README.md`, zasada 8), sprawdzone 2026-12-01:

- AWS, *Supported AWS services for Sign up for AWS (new)*: https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html
- AWS, *AWS Regions for your projects*: https://docs.aws.amazon.com/accounts/latest/reference/project-regions.html
- AWS, *Managed policies for your organization* (SCP projektów): https://docs.aws.amazon.com/accounts/latest/reference/scps-and-rcps-for-projects.html
- AWS, *AWS CloudTrail pricing*: https://aws.amazon.com/cloudtrail/pricing/
- AWS, *AWS CloudTrail FAQs* (trail we wszystkich regionach, pliki digest): https://aws.amazon.com/cloudtrail/faqs/
- AWS, *Validating CloudTrail log file integrity*: https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-log-file-validation-intro.html
- AWS SDK for Python, `update_trail`, pole `include_global_service_events`: https://docs.aws.amazon.com/sdk-for-python/v4/reference/clients/cloudtrail/operations/update_trail/
- AWS re:Post, *How do I resolve CloudTrail encryption permission errors…* (polityka kubełka z `aws:SourceArn`): https://repost.aws/knowledge-center/cloudtrail-encryption-permission-errors
- `docs/notes/owasp-devsecops.md` (CICD-SEC-10, CICD10.2*) jako tło zgodności. Zalecenia NIST dla logów audytowych (sprawdzone 2026-12-06 w PDF, E08-04): SSDF PO.5.1 przykł. 4, 6 i 7 (dok. s. 8) [@NIST-SP800-218]; SP 800-204D, 3.2 „Audit and monitoring” (s. 11) i BASE-8* (s. 12, interpretacja autora) [@NIST-SP800-204D]. Pełne przypisanie w `docs/audyt.md`, sekcja 4 (zdarzenia 5, 6 i 9).
