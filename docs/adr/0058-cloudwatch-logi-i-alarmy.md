# 0058. CloudWatch: logi kontenerów i hosta w warstwie roboczej, alarmy z traila przez filtry metryk, sesje SSM i odrzucony ruch VPC

- **Status:** przyjęty
- **Data:** 2026-12-04
- **Decydujący:** autor pracy
- **Powiązane:** [0019](0019-srodowisko-efemeryczne-aws.md), [0020](0020-nowe-konto-aws-plan-darmowy.md), [0026](0026-stan-terraform-i-warstwy.md), [0029](0029-uprawnienia-uzytkownika-terraform.md), [0031](0031-konfiguracja-hosta-user-data.md), [0033](0033-mechanizm-wdrozenia-pull.md), [0047](0047-skanowanie-iac-checkov-trivy-hadolint.md), [0052](0052-polityka-wyjatkow-bramek.md), [0054](0054-zamrozenie-wariantu-b.md) (P8), [0057](0057-cloudtrail-trail-zdarzen-zarzadczych.md) (T4), zadania E08-02, E08-03, E08-04, E09, [dziennik 2026-12-04](../log/2026-12-04.md)

## Kontekst

Trail `devsecops-thesis-trail` z E08-01 zapisuje zdarzenia zarządcze do S3, ale nikt nie dowiaduje się o nich na bieżąco. ADR-0057 (T4) przeniósł do E08-02 grupę logów traila, rolę CloudTrail, filtr metryk i alarm. ADR-0057 wskazał też lukę: trail nie widzi, co dzieje się w systemie instancji (polecenia w sesji SSM, `docker compose`, agent wdrożenia). Teraz kontenery piszą logi sterownikiem `json-file` na dysk instancji (`user-data.sh`), więc logi giną razem z instancją przy `terraform destroy`.

Definicja E08-02 wymaga logów aplikacji w CloudWatch, retencji logów i co najmniej jednego przetestowanego alarmu z filtra metryk.

Ograniczenia:

- konto „Sign up for AWS (new)”: Amazon CloudWatch, CloudWatch Logs, SNS, Systems Manager i VPC są na liście usług planu darmowego (sprawdzone 2026-12-04). VPC Flow Logs nie są tam wymienione osobno,
- środowisko efemeryczne: warstwa robocza istnieje tylko w czasie pracy ([ADR-0019](0019-srodowisko-efemeryczne-aws.md)), trail jest w warstwie stałej ([ADR-0057](0057-cloudtrail-trail-zdarzen-zarzadczych.md)),
- host to Ubuntu z AMI Canonical; agenta CloudWatch nie ma w repozytoriach Ubuntu,
- SCP konta odrzuca wiele wywołań (regiony, usługi), więc zdarzeń `AccessDenied` jest dużo,
- repozytorium jest publiczne: adres e-mail do powiadomień nie może trafić do kodu,
- koszt: 100 USD kredytów do 2027-05-10 ([ADR-0020](0020-nowe-konto-aws-plan-darmowy.md)).

## Czynniki decyzyjne

- pokrycie luki „co dzieje się w instancji” z ADR-0057,
- prostota i liczba ruchomych części na hoście,
- odtwarzalność (przypięte wersje, AGENTS.md pkt 6),
- koszt i zgodność ze środowiskiem efemerycznym,
- zgodność z typowymi kontrolami (CIS AWS Foundations Benchmark przez kontrole Security Hub CloudWatch.1–14),
- liczba nowych wyjątków bramki `iac` i wpływ na zamrożony wariant B.

## Rozważane opcje

| Sprawa | Opcje (pierwsza wybrana) |
|---|---|
| C1. Mechanizm logów | kontenery przez sterownik Dockera `awslogs`, host przez agenta CloudWatch; tylko agent CloudWatch; tylko `awslogs`, bez hosta |
| C2. Zakres logów | wszystkie kontenery (`app`, `db`, `migrate`, `seed`), agent wdrożenia i logi systemu hosta; tylko `app` |
| C3. Retencja i miejsce logów instancji | warstwa robocza, 30 dni; warstwa stała, 90 dni; warstwa stała bez wygasania; warstwa robocza, 7 dni |
| C4. Alarmy na zdarzenia z traila | trail do CloudWatch Logs, filtry metryk i alarmy; reguła EventBridge; oba |
| C5. Które alarmy | zmiany traila, użycie konta root, zmiany polityk IAM, `AccessDenied`; podzbiór |
| C6. Hałas `AccessDenied` | próg i wykluczenie odmów z SCP; sam próg; bez progu |
| C7. Retencja grupy logów traila | 30 dni; 90 dni; 365 dni |
| C8. Powiadomienia | temat SNS z subskrypcją e-mail; tylko stan alarmu w konsoli |
| C9. VPC Flow Logs | tylko ruch odrzucony, do CloudWatch Logs w warstwie roboczej; bez Flow Logs; cały ruch |
| C10. Szyfrowanie grup logów | domyślne szyfrowanie CloudWatch, bez klucza KMS; własny klucz KMS |
| C11. Instalacja agenta CloudWatch | pakiet `.deb` w przypiętej wersji, sprawdzony podpisem GPG; pakiet SSM Distributor; najnowsza wersja bez przypięcia |
| C12. Sesje SSM | zapis sesji Session Manager do CloudWatch Logs; bez zapisu, opis luki |
| C13. Kontrola kosztu | retencja i istniejące budżety; dodatkowy alarm kosztu |

## Decyzja

Opcje przygotował agent, autor wybrał w każdej sprawie (wywiad 2026-12-04). W C1, C4 i C7 autor wybrał rekomendację agenta.

| # | Decyzja | Powody autora |
|---|---|---|
| C1 | Kontenery: sterownik `awslogs` ustawiony w `/etc/docker/daemon.json`. Host: agent CloudWatch | wybór rekomendacji agenta: sterownik jest wbudowany w Dockera i daje osobny strumień na kontener, a logów hosta sterownik nie obejmie, więc agent i tak jest potrzebny |
| C2 | Do CloudWatch trafiają logi wszystkich kontenerów, agenta wdrożenia (`ticketing-deploy.service` przez syslog i `deployments.log`) oraz logi systemu hosta (`auth.log`, `syslog`) | pełny ślad wdrożenia (uzupełnia atestacje z E08-03); logi przetrwają awarię albo wymianę instancji; zamyka lukę z ADR-0057; materiał do E08-04 i E09 |
| C3 | Grupy logów instancji w warstwie roboczej (`infra/terraform/work/cloudwatch.tf`), retencja 30 dni. Znikają przy `destroy` | środowisko efemeryczne (ADR-0019); koszt; trwały ślad audytowy to trail w S3; 30 dni obejmuje długą sesję pomiarową, a dłuższa retencja nie ma sensu, gdy grupa i tak znika przy `destroy` |
| C4 | Trail wysyła zdarzenia do grupy logów w warstwie stałej (`infra/terraform/shared/cloudwatch.tf`). Filtry metryk tworzą metryki, a na nich są alarmy | wybór rekomendacji agenta: zgodne z definicją zadania i z kontrolami CIS, usuwa wyjątki CKV2_AWS_10 i AWS-0162 z E08-01, zdarzenia traila można przeszukiwać w Logs Insights (testy, E08-04) |
| C5 | Cztery alarmy: zmiany traila (CloudWatch.5), użycie konta root (CloudWatch.1), zmiany polityk IAM (CloudWatch.4), nieautoryzowane wywołania API (CloudWatch.2). Test każdego z nich | kontrole CIS; koszt pomijalny (4 alarmy i 4 metryki mieszczą się w darmowym limicie 10 i 10, cennik CloudWatch dla US East); dane do pracy, także hałas `AccessDenied`; każdy alarm chroni przed innym ryzykiem |
| C6 | Filtr `AccessDenied` pomija odmowy z SCP, a alarm włącza się przy serii: co najmniej 5 odmów w 5 minut (`unauthorized_calls_threshold`). Próg wynika z testu: sam `terraform apply` dał 3 odmowy w jednym oknie (wyniki testów niżej) | odmowy z SCP to nie atak (wywołuje je konsola i narzędzia odpytujące zablokowane regiony i usługi); mniej fałszywych alarmów; liczy się seria, nie pojedyncza odmowa przy normalnej pracy; mniej e-maili |
| C7 | Grupa logów traila z retencją 30 dni | wybór rekomendacji agenta: pełna kopia zdarzeń leży w S3 bez wygasania (ADR-0057, T5), w CloudWatch potrzebne są tylko alarmy i bieżące przeszukiwanie |
| C8 | Temat SNS w warstwie stałej z subskrypcją e-mail. Adres podaje autor w lokalnym `terraform.tfvars` (w `.gitignore`) | alarm dociera do autora; subskrypcję trzeba raz potwierdzić |
| C9 | VPC Flow Logs z filtrem `REJECT` do grupy logów w warstwie roboczej, retencja 30 dni | pokazuje próby dostępu z zewnątrz; mały wolumen i koszt; usuwa wyjątek AWS-0178; ruch zaakceptowany (HTTP) widać w logach aplikacji |
| C10 | Domyślne szyfrowanie CloudWatch Logs, bez klucza KMS. Trafienia skanu IaC jako wyjątki | spójność z ADR-0057 (T3: koszt, prostota, kontem administruje jedna osoba) |
| C11 | `user-data.sh` pobiera pakiet `.deb` agenta w przypiętej wersji i sprawdza przypięty SHA-256. Skrót zapisano po sprawdzeniu podpisu GPG pakietu kluczem AWS | zgodność z zasadą przypinania wersji (AGENTS.md, pkt 6) |
| C12 | Preferencje Session Manager zapisują sesje powłoki do grupy logów w warstwie roboczej | zamyka lukę z ADR-0057: trail widzi tylko `StartSession`, a nie treść sesji |
| C13 | Bez osobnego alarmu kosztu. Ograniczeniem jest retencja 30 dni i budżety z warstwy stałej (ADR-0020). Wolumen sprawdzamy po miesiącu | wystarczą istniejące budżety |

Decyzje agenta (szczegóły wykonania, do potwierdzenia przy przeglądzie):

- **Grupy logów** (nazwy z prefiksem `devsecops-thesis`, którym jest ograniczona polityka użytkownika `terraform`, ADR-0029):
  - warstwa stała: `/devsecops-thesis/cloudtrail`,
  - warstwa robocza: `/devsecops-thesis/containers`, `/devsecops-thesis/host`, `/devsecops-thesis/ssm-sessions`, `/devsecops-thesis/vpc-flow-rejects`.
- **Grupy tworzy Terraform**, nie sterownik ani agent (`awslogs-create-group` wyłączone). Dzięki temu retencja jest zawsze ustawiona, a rola instancji nie potrzebuje `logs:CreateLogGroup`.
- **Sterownik `awslogs`** dostaje strumień według nazwy kontenera (opcja `tag`) i tryb `non-blocking` z buforem, żeby aplikacja nie zatrzymała się, gdy CloudWatch jest nieosiągalny. Docker 29.1.3 przyjął tę konfigurację w `daemon.json` (test 2026-12-04). Zachowania przy niedostępnym CloudWatch nie testowano. `docker logs` ma działać przez podwójne logowanie Dockera (TODO: zweryfikować dla `awslogs`).
- **Agent CloudWatch zbiera tylko logi**, bez metryk hosta (custom metrics są płatne ponad darmowy limit).
- **Rola instancji** dostaje `logs:CreateLogStream`, `logs:PutLogEvents` i `logs:DescribeLogStreams` tylko dla grup instancji oraz `logs:DescribeLogGroups` (wymagane przez Session Manager, dokumentacja profilu instancji SSM).
- **Rola CloudTrail** ma tylko `logs:CreateLogStream` i `logs:PutLogEvents` dla strumieni `<konto>_CloudTrail_<region>*` w grupie traila, według dokumentacji CloudTrail.
- **Filtry metryk** przyjmują wzorce kontroli Security Hub CloudWatch.1, .2, .4 i .5. Filtr CloudWatch.2 dostaje dodatkowy warunek pomijający komunikaty zawierające `service control policy`. Odmowy z SCP mają w komunikacie `with an explicit deny in a service control policy` albo `because no service control policy allows` (dokumentacja IAM). Niektóre usługi nie używają tego formatu komunikatu, więc wykluczenie nie będzie pełne. Wzorzec sprawdzamy przez `aws logs test-metric-filter` na prawdziwych zdarzeniach z traila.
- **Przypięcie agenta CloudWatch** (C11), jak `gh` w ADR-0050: wersja `1.300075.0b2061` (pakiet `1.300075.0b2061-1`), SHA-256 `7b22430a255ebdeae68398f83b1e36d10194c5dc8824526c0d4f26ce3b6ea696`. Sprawdzenie 2026-12-04: `gpg --verify` dał „Good signature from Amazon CloudWatch Agent” (podpis z 2026-11-09, więc wydanie ma ponad 7 dni). Odcisk klucza `9376 16F3 450B 7D80 6CBD 9725 D581 6730 3B78 9C72` zgadza się z dokumentacją AWS. Pakiet pochodzi z regionalnego kubełka `amazoncloudwatch-agent-eu-north-1`. Agent działa jako `root`, bo czyta `auth.log` (grupa `adm`) i pliki użytkownika `app`.
- **Dokument preferencji Session Manager** (`SSM-SessionManagerRunShell`, typ `Session`, `sessionType: Standard_Stream`) w warstwie roboczej, z `cloudWatchEncryptionEnabled: false` (C10) i `cloudWatchStreamingEnabled: true`. Jeśli dokument o tej nazwie już istnieje w koncie (tworzy go konsola przy pierwszej edycji preferencji), trzeba go zaimportować albo usunąć przed `apply`. W tym koncie go nie było: `apply` utworzył wersję 1 o 13:01:04 UTC (2026-12-04), bez importu.

### Wyjątki bramki `iac`

Lokalny przebieg Checkov 3.4.5 i Trivy config z wersji zamrożonych w `pipeline-b-v1` (2026-12-04) dał 17 nowych trafień w 8 parach reguła + plik. Autor zatwierdził 8 wyjątków 2026-12-04. Cztery wpisy stały się zbędne i zostały usunięte: CKV2_AWS_10 i AWS-0162 z E08-01 (trail ma teraz CloudWatch Logs) oraz CKV2_AWS_11 i AWS-0178 z E07-06 (są Flow Logs). W pliku jest 61 wpisów. Z wyjątkami bramka `iac` przechodzi: 31 trafień Checkova i 17 trafień Trivy, wszystkie objęte wyjątkami, 0 blokujących.

| Reguły | Pliki | Powód (zatwierdzony przez autora 2026-12-04) |
|---|---|---|
| CKV_AWS_158, AWS-0017 | `shared/cloudwatch.tf`, `work/cloudwatch.tf` | grupy logów bez klucza KMS klienta (C10) |
| CKV_AWS_338 | `shared/cloudwatch.tf`, `work/cloudwatch.tf` | retencja 30 dni zamiast roku: pełna kopia traila jest w S3 (C7), a grupy robocze i tak znikają przy `destroy` (C3) |
| CKV_AWS_26, AWS-0095 | `shared/cloudwatch.tf` | temat SNS bez klucza KMS (C10). Wiadomości zawierają tylko nazwy i stany alarmów |

### Co obejmuje, a czego nie

Obejmuje:

- stdout i stderr wszystkich kontenerów stosu, w tym jednorazowych `migrate` i `seed`,
- logi agenta wdrożenia: który digest, kiedy i z jakim wynikiem,
- logowania i `sudo` na hoście (`auth.log`), pozostałe komunikaty systemu (`syslog`, w tym `ticketing-deploy` przez journald) i przebieg pierwszego startu (`cloud-init-output.log`, utwardzenie hosta z ADR-0031),
- treść sesji powłoki Session Manager,
- odrzucone połączenia sieciowe do interfejsów VPC,
- alarmy na cztery klasy zdarzeń zarządczych z traila, ze wszystkich regionów: trail wieloregionowy wysyła zdarzenia ze wszystkich regionów do jednej grupy logów (dokumentacja CloudTrail).

Nie obejmuje:

- sesji Session Manager przez przekierowanie portów i SSH: dokumentacja SSM wyklucza je z logowania,
- zdarzeń traila większych niż 256 KB: CloudTrail nie wysyła ich do CloudWatch Logs (zostają w S3),
- logów kontenerów utraconych, gdy CloudWatch jest nieosiągalny dłużej, niż pomieści bufor trybu `non-blocking`,
- logów po `destroy` warstwy roboczej. Ten ślad nie jest trwały, z wyboru (C3),
- realnego testu alarmu użycia konta root (wyniki testów niżej).

Zdarzenia trafiają do grupy traila średnio po około 5 minutach, bez gwarancji (dokumentacja CloudTrail). Alarm reaguje więc z opóźnieniem, nie w czasie rzeczywistym.

### Wyniki testów (2026-12-04, czasy UTC)

Warstwa stała: `apply` dodał 13 zasobów i zmienił 1 (trail). Warstwa robocza: instancja `i-0270a6540a43dfa2c`. Subskrypcję e-mail autor potwierdził przed testami.

**Alarmy.** Okres 5 minut, statystyka `Sum`, jeden okres oceny. Każde przejście stanu wysłało powiadomienie do SNS (historia akcji alarmu: „Successfully executed action”). Autor potwierdził e-mail ALARM dla `iam-policy-changes` i e-mail OK dla `trail-changes` (przejście z `INSUFFICIENT_DATA` po utworzeniu alarmu).

| Alarm | Wywołanie | Zdarzenie | ALARM | Punkt, który włączył alarm | Powrót do OK |
|---|---|---|---|---|---|
| `iam-policy-changes` | `terraform apply` warstwy roboczej (polityki ról instancji i Flow Logs) | 12:59:58 | 13:01:04 | 3 w oknie od 12:56 | 13:19:02 |
| `trail-changes` | `aws cloudtrail stop-logging`, zaraz potem `start-logging` | 13:03:25–13:03:26 | 13:05:50 | 2 w oknie od 13:00 | 13:20:50 |
| `unauthorized-api-calls` | 6× `aws iam list-users` z profilu bez tego uprawnienia | 13:03:31–13:03:40 | 13:06:28 | 9 w oknie od 13:01 (6 z testu i 3 z `apply`) | 13:11:37 |
| `root-usage` | nie dało się wywołać (niżej) | – | – | – | – |

Okna 5-minutowe alarmu nie zaczynają się na pełnych pięciu minutach (12:56, 13:01). Liczby punktów pochodzą z historii stanów alarmu.

Obserwacje:

- **Opóźnienie** od zdarzenia do alarmu wyniosło od około 1 do 3 minut, mniej niż średnie 5 minut z dokumentacji CloudTrail. Punkt metryki dostaje znacznik czasu późniejszy niż `eventTime`: w statystykach metryki z oknami od pełnych pięciu minut 6 wywołań z 13:03 trafiło do okna od 13:05, a nie od 13:00. Prawdopodobnie to czas dostarczenia do grupy logów (TODO: zweryfikować w dokumentacji CloudWatch Logs).
- **Powrót do OK.** `unauthorized-api-calls` wrócił po 5 minutach, bo przyszedł punkt poniżej progu (1 w oknie od 13:06). `iam-policy-changes` i `trail-changes` nie dostały już punktów. Wróciły do OK dopiero po 18 i 15 minutach, z powodem „no datapoints were received for 1 period and 1 missing datapoint was treated as [NonBreaching]”. Alarm na rzadkiej metryce zostaje więc w stanie ALARM dłużej niż jeden okres (mechanizm: TODO: zweryfikować w dokumentacji alarmów CloudWatch, brakujące dane). Dla pracy liczy się czas włączenia alarmu, nie powrotu.
- **Odmowy z `apply`.** W oknie 13:00 były 3 odmowy niezwiązane z testem: `s3:TagResource` i `s3:ListTagsForResource`, które provider AWS wywołuje przy `apply`, a polityka użytkownika `terraform` ich nie daje. Są to odmowy z polityki tożsamości, nie z SCP, więc filtr je liczy. Stąd próg 5 (C6). Odmów z SCP w czasie testu nie było w grupie traila.
- **Filtr `unauthorized-api-calls`** sprawdzono też przez `aws logs test-metric-filter` na czterech zdarzeniach. Odmowa z komunikatem o SCP nie pasuje. Odmowa z polityki tożsamości i odmowa bez `errorMessage` pasują. Zwykłe zdarzenie nie pasuje.
- **Regiony.** W grupie traila są zdarzenia z `us-east-1` (usługi globalne), więc trail wieloregionowy dostarcza do jednej grupy w `eu-north-1`. To zamyka pytanie otwarte w E08-01.
- **Konto root.** Autor dwa razy zalogował się do konsoli (13:05:22 i 13:07:42). Trail zapisał oba logowania jako `ConsoleLogin` typu `AssumedRole` na rolę `AccountFullAccessRole`, z `BuilderIdLogin: Yes`, a nie jako `Root`. Na stronie logowania nie było opcji „Root user” (obserwacja autora). Konto „Sign up for AWS (new)” loguje więc przez AWS Builder ID (TODO: zweryfikować w dokumentacji AWS). Autor zdecydował, że alarmu nie testujemy zastępczo (`set-alarm-state` ani przykładowym zdarzeniem), tylko opisujemy ograniczenie. Kryterium zadania spełniają trzy przetestowane alarmy.
- **E-mail o aktywacji planu Amplify Basic** (13:08:17) nie wynika z testów: żaden zasób ani wywołanie z tego zadania nie dotyczy Amplify.

**Logi.** Do zbudowania obrazu i wdrożenia użyto tymczasowej gałęzi `exp/variant-a` na commicie `ae8c2d3` (jak w E06-03), bo `deploy_branch` dopuszcza tylko gałęzie wariantów, a te powstają w E09. Agent wdrożenia zauważył nowy tag o 13:11:52 i potwierdził wdrożenie o 13:12:26 (34 s).

| Grupa | Strumienie | Co sprawdzono |
|---|---|---|
| `/devsecops-thesis/containers` | `ticketing-app-1`, `ticketing-db-1`, `ticketing-migrate-1`, `ticketing-seed-1` | start Uvicorn i żądania `/version` i `/health` (200), start PostgreSQL, migracja Alembic `0001`, seed z poświadczeniami z roli instancji |
| `/devsecops-thesis/host` | `<instancja>/auth.log`, `/syslog`, `/cloud-init-output.log`, `/deployments.log` | `harden: done, 16 change(s)` z pierwszego startu; komunikaty `ticketing-deploy` w `syslog`; wpis `result=deployed` z digestem, commitem, Dockerem 29.1.3 i Compose 2.40.3 |
| `/devsecops-thesis/vpc-flow-rejects` | `<interfejs>-reject` | autor najpierw wybrał w konsoli EC2 Instance Connect (SSH). Połączenie z `13.48.4.202` na port 22 zostało odrzucone przez security group i zapisane jako `REJECT` |
| `/devsecops-thesis/ssm-sessions` | jeden strumień na sesję (identyfikator sesji) | sesja autora o 13:25: każde polecenie i jego wynik jako osobne zdarzenie JSON z ARN roli (`AccountFullAccessRole`), użytkownikiem `ssm-user` i instancją, także pomyłki (`dockerps`) i odmowa dostępu do gniazda Dockera bez `sudo` |

`sudo docker ps` z sesji SSM jest widoczne dwa razy: w treści sesji i w `auth.log` (`sudo: ssm-user : ... COMMAND=/usr/bin/docker ps`). Agent SSM daje `ssm-user` prawo `sudo` bez hasła (TODO: zweryfikować w dokumentacji Session Manager). Kto otworzy sesję, ma więc pełny dostęp do hosta. Granicą jest uprawnienie IAM `ssm:StartSession`, a nie konto w systemie. To materiał do 4.5 i E08-04.

### Koszt (TODO: zweryfikować po miesiącu działania)

- CloudWatch Logs: darmowe 5 GB miesięcznie (ingest, archiwum i dane skanowane przez Logs Insights), dalej ingest 0,50 USD/GB w US East. Cen dla `eu-north-1` nie sprawdzono: TODO: zweryfikować.
- Alarmy i metryki: darmowe 10 alarmów standardowych i 10 metryk, dalej 0,10 USD za alarm i 0,30 USD za metrykę miesięcznie (US East).
- CloudTrail do CloudWatch Logs: cennik CloudTrail podaje 0,25 USD/GB za dostarczenie zdarzeń do grupy logów, ale opisuje to dla dostarczania bez traila. Czy dotyczy to traila: TODO: zweryfikować.
- Flow Logs do CloudWatch Logs są rozliczane jako vended logs: TODO: zweryfikować cenę.
- SNS: cennik nie podaje ceny ani darmowego limitu dla powiadomień e-mail: TODO: zweryfikować.

## Konsekwencje

- (+) Zamknięta luka „co dzieje się w instancji” z ADR-0057 w zakresie logów kontenerów, agenta wdrożenia, systemu i sesji powłoki. Materiał do 4.5 i do mapy audytowalności (E08-04).
- (+) `StopLogging` i `DeleteTrail` wywołują alarm, więc wyłączenie śladu audytowego przestaje być ciche (ADR-0057, ochrona wykrywająca).
- (+) Wyjątki CKV2_AWS_10, AWS-0162 (E08-01) i AWS-0178 przestają być potrzebne.
- (−) Nowe zasoby dają 8 nowych par wyjątków bramki `iac` (tabela wyżej). Tag `pipeline-b-v2` (ADR-0054, P8) powstaje po tym zadaniu, przed pilotażem E09. Spis wyjątków zamrożonych w `experiment/versions/variant-b.yaml` opisuje `pipeline-b-v1` i zostaje bez zmian.
- (−) Na hoście jest dodatkowy proces (agent CloudWatch) z własną wersją do aktualizacji, a `user-data.sh` pobiera pakiet spoza repozytoriów Ubuntu.
- (−) Logi instancji nie przetrwają `destroy` (C3). Do pracy nadają się tylko wtedy, gdy zostaną wyeksportowane w czasie sesji (np. do danych E09).
- (−) Grupa logów traila i alarmy kosztują także między sesjami, bo są w warstwie stałej.
- (−) Autor musi zaktualizować politykę `devsecops-thesis-terraform` (CloudWatch Logs, CloudWatch, SNS, dokumenty SSM, Flow Logs, role CloudTrail i Flow Logs). Polityka ma limit 5 wersji, więc najpierw trzeba usunąć najstarszą (ADR-0057, problemy).
- (−) Autor musi potwierdzić subskrypcję e-mail, inaczej alarmy nie dotrą.
- (−) Alarm użycia konta root jest w kodzie, ale w tym koncie nie da się go wywołać ani przetestować, bo konsola loguje przez AWS Builder ID jako rola (wyniki testów niżej). Zostaje na wypadek zmiany typu konta i dla zgodności z CloudWatch.1.
- Alarm zmian IAM włącza każdy `terraform apply`, który zmienia polityki ról. To oczekiwany e-mail przy pracy z warstwą roboczą.

## Źródła

Źródła spoza rejestru `Zrodla/` (rejestrowane dopiero przy cytowaniu w tekście pracy, zob. `README.md`, zasada 8), sprawdzone 2026-12-04:

- AWS, *Supported AWS services for Sign up for AWS (new)*: https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html
- AWS, *Security Hub CSPM controls for CloudWatch* (CloudWatch.1–14, wzorce filtrów, mapowanie na CIS): https://docs.aws.amazon.com/securityhub/latest/userguide/cloudwatch-controls.html
- AWS, *Sending events to CloudWatch Logs* (CloudTrail; rola, trail wieloregionowy, limit 256 KB, opóźnienie): https://docs.aws.amazon.com/awscloudtrail/latest/userguide/send-cloudtrail-events-to-cloudwatch-logs.html
- AWS, *Troubleshoot access denied error messages* (komunikaty odmowy z SCP): https://docs.aws.amazon.com/IAM/latest/UserGuide/troubleshoot_access-denied.html
- AWS, *Download the CloudWatch agent package* i *Verifying the signature of the CloudWatch agent package*: https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/download-cloudwatch-agent-commandline.html, https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/verify-CloudWatch-Agent-Package-Signature.html. Dokumentacja podaje tylko adresy `latest`. Adres z numerem wersji (`…/ubuntu/amd64/<wersja>/amazon-cloudwatch-agent.deb`) i plik `.sig` odpowiadały HTTP 200 dla wersji `1.300075.0b2061` (sprawdzone 2026-12-04, nieudokumentowane)
- AWS, *Logging session activity*, *Session document schema*, *Create an IAM instance profile for Systems Manager* (Session Manager): https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-logging.html, https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-schema.html, https://docs.aws.amazon.com/systems-manager/latest/userguide/getting-started-create-iam-instance-profile.html
- AWS, *Amazon CloudWatch pricing*: https://aws.amazon.com/cloudwatch/pricing/
- AWS, *AWS CloudTrail pricing*: https://aws.amazon.com/cloudtrail/pricing/
- Docker, *Amazon CloudWatch Logs logging driver* i *Dual logging*: https://docs.docker.com/engine/logging/drivers/awslogs/, https://docs.docker.com/engine/logging/dual-logging/
- Zalecenia NIST dla monitorowania i alarmów (sprawdzone 2026-12-06 w PDF, E08-04): SSDF PO.5.1 przykł. 4 i 7 (dok. s. 8) [@NIST-SP800-218]; SP 800-204D, 3.2 „Audit and monitoring” (s. 11) i BASE-8* (s. 12, monitorowanie i alarmy w czasie rzeczywistym, interpretacja autora) [@NIST-SP800-204D]. Pełne przypisanie w `docs/audyt.md`, sekcja 4 (zdarzenia 4–6 i 9).
