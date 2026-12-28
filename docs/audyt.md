# Audyt: retencja artefaktów, ścieżka od wdrożenia do raportów i mapa audytowalności

Dokument z E08-03 (2026-12-06): co zostaje po potoku i po wdrożeniu, jak długo, i jak dojść od wdrożonej wersji do raportów. Uzasadnienie polityki: [ADR-0059](adr/0059-retencja-i-archiwizacja-artefaktow.md). Sekcję 4 (mapa audytowalności: zdarzenie → zapis → dostęp → zalecenie) dopisało E08-04 (2026-12-06). Otwarte kwestie z E08-03 i E08-04 zamknięto 2026-12-28 przy pisaniu podrozdziału 4.5 (E12-05).

## 1. Inwentarz śladów i ich retencja

Stan sprawdzony 2026-12-06: ustawienia repozytorium przez API, przebieg kontrolny `pipeline-b-v2` (47345137697) i pakiet w GHCR.

| # | Ślad | Gdzie leży | Retencja | Źródło |
|---|---|---|---|---|
| 1 | Raporty skanerów, SBOM (CycloneDX i SPDX), `findings.json` (9 artefaktów wariantu B) | artefakty GitHub Actions | `retention-days: 90` w `devsecops-ci.yml`. Ustawienie repozytorium: 90 dni, maksimum 90 (API `actions/permissions/artifact-and-log-retention`). W przebiegu 47345137697 `expires_at` = chwila utworzenia przebiegu + 90 dni (2027-03-04T13:34:42Z) dla wszystkich artefaktów | GitHub Docs: domyślnie 90 dni, w repozytorium publicznym 1–90 dni, `retention-days` nie może przekroczyć ustawienia repozytorium. Od czego liczony termin: dokumentacja nie mówi, obserwacja jak obok |
| 2 | `image-archive` (archiwum obrazu dla SBOM i DAST) | artefakt Actions | 1 dzień; dane pośrednie (ADR-0049) | workflow |
| 3 | Logi jobów | GitHub Actions | to samo ustawienie co artefakty: 90 dni | GitHub Docs |
| 4 | Rekord przebiegu (metadane, czasy jobów i kroków w REST API), wyniki kontroli i statusy commitów | GitHub Actions | 90 dni, jak artefakty i logi. GitHub objął je tym limitem od 2026-10-01, wcześniej trzymał je ponad 400 dni | GitHub Docs, *Managing GitHub Actions settings for a repository* (sprawdzone 2026-12-28) |
| 5 | Obrazy aplikacji | GHCR, pakiet publiczny `praca-magisterska-devsecops` | GHCR nie usuwa wersji automatycznie (dokumentacja nie podaje retencji). Usunięta wersja da się przywrócić przez 30 dni. Stan: 116 wersji, w tym 52 bez tagu i 17 indeksów atestacji pod tagami `sha256-<hex>` | GitHub Docs (deleting and restoring a package); API pakietu |
| 6 | Atestacje provenance i SBOM SPDX | API atestacji GitHuba (`repos/<repo>/attestations/<digest>`) i GHCR (indeks pod tagiem `sha256-<hex>`, ADR-0050) | Dokumentacja nie podaje retencji. Atestację można usunąć (UI, REST) | GitHub Docs (manage attestations) |
| 7 | Wpisy atestacji w logu przejrzystości Sigstore (Rekor) | publiczna instancja Rekor | Log jest tylko do dopisywania, wpisów się nie zmienia ani nie usuwa. Instancja publiczna zaczyna nowy log mniej więcej co rok, a stare dalej da się odpytać | docs.sigstore.dev (logging overview, sharding) |
| 8 | SARIF w zakładce Security (code scanning) | GitHub | TODO: zweryfikować | — |
| 9 | Commity, PR, tagi `pipeline-*` z adnotacją | repozytorium Git na GitHubie | bez terminu; tagi chronione rulesetem (bez usuwania i przesuwania) | `docs/ustawienia-github.md` |
| 10 | Surowe dane eksperymentu (odpowiedzi API, raporty z artefaktów, manifesty) | `experiment/data/` w repozytorium | bez terminu (w Gicie); PROTOCOL P4 i 3.1 pkt 3 każą pobrać raporty z artefaktów do tego katalogu | `experiment/PROTOCOL.md` |
| 11 | `deployments.log` (czas, tag, digest, commit, wynik, wersje Dockera) | instancja EC2 i grupa `host` w CloudWatch (warstwa robocza) | 30 dni w CloudWatch, ale grupa znika przy `terraform destroy`. Automatyczne sprzątanie (ADR-0034) usuwa tylko instancję, grupa zostaje do teardown. Od ADR-0059 `teardown.ps1` kopiuje strumienie do `experiment/data/deployments/` | ADR-0058 (C3), `user-data.sh`, ADR-0059 |
| 12 | Logi kontenerów, hosta, sesji SSM, Flow Logs (REJECT) | CloudWatch, warstwa robocza | 30 dni; znikają przy `destroy` | ADR-0058 |
| 13 | Zdarzenia zarządcze AWS | CloudTrail: kubełek S3 (warstwa stała) i grupa `/devsecops-thesis/cloudtrail` | S3: bez wygasania, wersjonowanie, walidacja integralności, do E15-08. CloudWatch: 30 dni | ADR-0057, ADR-0058 |
| 14 | Dziennik bezpieczeństwa konta GitHub | GitHub | ostatnie 90 dni | `docs/notes/owasp-devsecops.md` (sprawdzone 2026-11-16) |

Wariant A (`pipeline-a-v1`, `baseline-ci.yml`) nie ma artefaktów ani atestacji. Zostają po nim logi jobów (90 dni), obraz w GHCR i rekord wdrożenia.

## 2. Ścieżka: wdrożona wersja → przebieg → commit → raporty

Sprawdzone na przebiegu kontrolnym `pipeline-b-v2` (2026-12-06).

1. **Wdrożona wersja → digest.** Na działającej instancji digest jest w odpowiedzi `/version` i w `deployments.log` (także w strumieniu `<instance_id>/deployments.log` grupy `host`). Bez instancji: tag gałęzi w GHCR (`main`) albo tag `<gałąź>-sha-<commit>` (ADR-0040). Dla 47345137697: `sha256:3b511c3c553dbf893653b7647008d5dfd64d786f76217e48b3e584ef9c031325`, tag `main-sha-4b7fce25e020abac7e35ccb0ba98da3570f4a04d`.
2. **Digest → przebieg i commit (wariant B).** Provenance z API atestacji (`gh api repos/<repo>/attestations/<digest>`, zweryfikowana przez `gh attestation verify`):
   - `runDetails.metadata.invocationId` = `.../actions/runs/47345137697/attempts/1`,
   - `buildDefinition.resolvedDependencies[0].digest.gitCommit` = `4b7fce25e020abac7e35ccb0ba98da3570f4a04d`,
   - `externalParameters.workflow` = `.github/workflows/devsecops-ci.yml` na `refs/heads/main`.

   Wpisy w Rekorze: `logIndex` 4253167087 i 4253166942.
3. **Digest → commit (oba warianty).** Etykieta OCI `org.opencontainers.image.revision` obrazu; z niej korzysta agent wdrożenia. Przebieg wariantu A znajdzie się po `head_sha` w API przebiegów.
4. **Przebieg → raporty.** `gh run download 47345137697` (9 artefaktów, do 2027-03-04). SBOM SPDX jest też w atestacji, więc przetrwa termin artefaktów.
5. **Commit → PR i przegląd.** `gh api repos/<repo>/commits/<sha>/pulls`.

Po 90 dniach krok 4 korzysta z archiwum: `experiment/data/control-runs/<run_id>/` (przebiegi kontrolne) albo katalog serii E09. Zipy artefaktów i logów są w nim bajt w bajt takie, jak dało je API: `archive.json` podaje commit, gałąź i digest każdego zipa z API, a `archive_run.py --verify` sprawdza `SHA256SUMS`.

## 3. Polityka retencji

Decyzje autora z 2026-12-06 ([ADR-0059](adr/0059-retencja-i-archiwizacja-artefaktow.md), R1–R6).

| Ślad | Polityka | Kto i kiedy |
|---|---|---|
| Artefakty i logi przebiegów (próby serii, przebiegi kontrolne) | Retencja w GitHubie bez zmian (90 dni, maksimum dla repozytorium publicznego). Kopia w `experiment/data/` przez [`archive_run.py`](../experiment/scripts/archive_run.py): oryginalne zipy artefaktów poza `image-archive` i zip logów jobów próby 1, `run.json`, `archive.json` (digesty z API), `SHA256SUMS` (R6: zipy omijają fałszywe alarmy Gitleaks bez zmiany potoku) | agent albo autor, zaraz po przebiegu; przebiegi kontrolne po każdym tagu `pipeline-*` |
| `image-archive` | 1 dzień, bez kopii (dane pośrednie) | — |
| Obrazy w GHCR | bez automatycznego czyszczenia do E15-08; ręcznie tylko obrazy gałęzi tymczasowych | autor przy sprzątaniu gałęzi |
| Atestacje i wpisy w Rekorze | bez kopii; atestacji nie usuwamy | — |
| `deployments.log` | kopia w `experiment/data/deployments/<instance_id>.log` | `teardown.ps1`, krok 0, przed `destroy` |
| Logi kontenerów, hosta, SSM, Flow Logs | 30 dni, znikają z warstwą roboczą; bez kopii (materiał roboczy, ADR-0058) | — |
| CloudTrail (S3) | bez wygasania do E15-08 | warstwa stała |
| Commity, PR, tagi, `experiment/data/` | bez terminu; tagi chronione rulesetem | repozytorium |

Zarchiwizowane 2026-12-06 (`experiment/data/control-runs/`):

| Przebieg | Tag | Artefakty | Logi | Wygasają w GitHubie |
|---|---|---|---|---|
| 44747792543 | `pipeline-a-v1` | — (wariant A nie ma artefaktów) | tak | logi: około 2027-02-18 (90 dni od 2026-11-20T13:50Z, przy założeniu tej samej reguły co dla artefaktów) |
| 46600121078 | `pipeline-b-v1` | 9, digest zgodny | tak | 2027-03-01 |
| 47345137697 | `pipeline-b-v2` | 9, digest zgodny | tak | 2027-03-04 |

## 4. Mapa audytowalności

Tabela do podrozdziału 4.5. Pokazuje, gdzie zostaje ślad każdego zdarzenia istotnego dla bezpieczeństwa w potoku i w AWS, kto może go odczytać i zmienić oraz które zalecenia ten ślad realizuje. Zakres, kolumny i sposób przypisywania zaleceń wybrał autor 2026-12-06 (wywiad w E08-04). Do sześciu zdarzeń z definicji zadania (1–6) autor dodał cztery zdarzenia, które projekt już rejestruje (7–10). Stan konfiguracji: tag `pipeline-b-v2`, warstwy Terraformu z E08-01 i E08-02, polityka IAM v7.

**Jak czytać.**

- **Dostęp.** „O” oznacza odczyt, „Z” zmianę albo usunięcie zapisu. Tożsamości: *publiczny* (każdy, repozytorium i pakiet są publiczne), *autor* (właściciel repozytorium i konta GitHub), *Owner* (właściciel konta AWS z MFA, [ADR-0021](adr/0021-dostep-do-konsoli-owner.md)), *`terraform`* (użytkownik IAM do Terraformu, `infra/iam/terraform-user-policy.json`), *rola instancji*.
- **Retencja.** Numer wiersza ze spisu w sekcji 1.
- **Zalecenia.** Bez znacznika: zadanie albo przykład wdrożenia mówi wprost o rejestrowaniu, logach, audycie, monitorowaniu albo ochronie zapisu. **(i)**: interpretacja autora, bo zalecenie dotyczy śladu pośrednio (ta sama zasada co D10 w [ADR-0042](adr/0042-projekt-potoku-wariantu-b.md)). Strony według numeracji dokumentu. Brzmienie sprawdzone 2026-12-06 w PDF: SSDF 1.1 [@NIST-SP800-218] i ostateczna wersja SP 800-204D [@NIST-SP800-204D]. Identyfikatory z gwiazdką (np. BASE-8*) nadała notatka `docs/notes/nist-800-204d.md`, nie dokument.
- **OWASP.** Zalecenia CICD-SEC-10 *Insufficient Logging and Visibility* [@OWASP-Top10-CICD] w numeracji z `docs/notes/owasp-devsecops.md`: CICD10.1* inwentarz systemów, CICD10.2* logi audytowe ludzi i dostępu programowego, CICD10.4* alerty o anomaliach. CICD10.3* (SIEM) nie występuje, bo jest poza lekkim potokiem.

### 4.1. Zdarzenie → zapis → dostęp → zalecenie

| # | Zdarzenie | Gdzie zapisane | Dostęp | Retencja | SSDF | SP 800-204D | OWASP |
|---|---|---|---|---|---|---|---|
| 1 | Zmiana kodu (commit, push) | Historia Git w repozytorium na GitHubie: autor, committer, czas, treść zmiany. Na `main` tylko przez PR (zdarzenie 2) | O: publiczny. Z: na `main` nikt (ruleset `main`: zakaz force push i usunięcia, bez obejść; ruleset zmienia tylko autor, zdarzenie 8); na innych gałęziach autor | 9 | PS.1.1 przykł. 2–3 (s. 9) | PP-INT* (i) (s. 17) | CICD10.2* |
| 2 | Scalenie (merge PR) | PR na GitHubie: kto otworzył i scalił, kiedy, wyniki wymaganych checków, komentarze; commit scalający w historii | O: publiczny. Z: autor może edytować opis i komentarze; usunięcie PR przez autora: TODO: zweryfikować. Logi checków jak w zdarzeniu 3 | 9, 3 | PO.4.1 przykł. 5 (s. 8); PS.1.1 przykł. 4 (i) (s. 9) | PP-AUTH* (i) (s. 17); PULL-PUSH-REQ-1 (i) (s. 18) | CICD10.2* |
| 3 | Build (przebieg potoku) | Rekord przebiegu i logi jobów w GitHub Actions; artefakty (raporty skanerów, SBOM, `findings.json`); obraz w GHCR (digest, etykieta OCI `revision`); atestacje provenance i SBOM (API atestacji, GHCR, Rekor); kopia w `experiment/data/` (`archive_run.py`) | O: obrazy, atestacje i Rekor publicznie; pobranie artefaktów i logów przez API wymaga logowania (test 2026-12-28 bez logowania: 401 i 403). Z: autor może usunąć przebieg z logami, artefakty, wersje obrazu (przywracalne przez 30 dni) i atestacje; wpisów w Rekorze nikt; archiwum tylko przez PR, a zmianę zipów wykrywa `SHA256SUMS` | 1–7, 10 | PO.3.3 przykł. 1–3, PO.3.1 przykł. 4 (s. 7); PS.3.1, PS.3.2 (s. 10) | ATT-3* (s. 17); GitOps-REQ-2 (i) (s. 21); BASE-6* (i) (s. 12) | CICD10.2* |
| 4 | Wdrożenie | `deployments.log` agenta (czas, tag, digest, commit, wynik; odrzucona atestacja w B daje wynik `failed`) na instancji i w strumieniu `<instance_id>/deployments.log` grupy `host`; pozostałe komunikaty agenta w dzienniku systemowym (strumień `syslog`, potwierdzone w E09-01); logi kontenerów; kopia w `experiment/data/deployments/` (`teardown.ps1`); `/version` działającej instancji | O: Owner, `terraform`; kopia publicznie. Zapis: rola instancji. Z: root na instancji (przez SSM), `terraform` (`logs:DeleteLogGroup`, `terraform destroy`); kopia tylko przez PR | 11, 12 | PO.5.1 przykł. 7 (s. 8); PS.3.1 (i) (s. 10) | DEPLOY-REQ-4 (i), GitOps-REQ-2 (i) (s. 21) | CICD10.2* |
| 5 | Zmiana IAM | CloudTrail: pliki w kubełku S3 z walidacją integralności, grupa `/devsecops-thesis/cloudtrail`, historia zdarzeń w konsoli; alarm zmian polityk IAM (CloudWatch.4) z e-mailem przez SNS; polityka użytkownika `terraform` w `infra/iam/` | O: Owner, `terraform` (`s3:Get*`, odczyt grup logów). Zapis do kubełka: tylko usługa CloudTrail (`aws:SourceArn`). Z: Owner i `terraform` mogą zatrzymać albo usunąć trail i usuwać wersje obiektów; zatrzymanie albo zmiana traila wyzwala alarm CloudWatch.5 i zostaje w historii zdarzeń | 13 | PO.5.1 przykł. 4, 6, 7 (s. 8); PO.4.2 przykł. 4 (i) (s. 8) | 3.2 „Audit and monitoring” (s. 11); BASE-8* (i) (s. 12) | CICD10.2*, CICD10.4* |
| 6 | Logowanie | AWS: zdarzenia logowania (`ConsoleLogin`) w CloudTrail, alarmy użycia roota (CloudWatch.1) i nieautoryzowanych wywołań API (CloudWatch.2). GitHub: dziennik bezpieczeństwa konta | AWS: jak w zdarzeniu 5. GitHub: O: tylko autor; Z: nikt (interfejs nie daje edycji) | 13, 14 | PO.5.1 przykł. 4 (s. 8); PO.5.2 przykł. 3 (i) (s. 9) | 3.2 (s. 11); BASE-8* (i) (s. 12) | CICD10.2*, CICD10.4* |
| 7 | Wyjątek bramki (dodanie, zmiana) | `.github/gate-exceptions.yaml` z polami `reason` i `expires`, zmieniany przez PR; `findings.json` oznacza trafienia objęte wyjątkiem; zasady w `docs/polityka-wyjatkow.md` | O: publiczny. Z: tylko przez PR na `main` (zdarzenie 2) | 9, 1 | PO.4.1 przykł. 5 (s. 8); RV.2.2 (i) (s. 18) | DEPLOY-REQ-4 (i) (s. 21) | — |
| 8 | Zmiana ustawień GitHuba (rulesety, ustawienia repozytorium) | Pliki `infra/github/` zmieniane przez PR i stosowane przez `settings.sh apply`; stan faktyczny z `settings.sh show`; dziennik bezpieczeństwa konta (zdarzenia `repository_ruleset.*`) | O: pliki publicznie, dziennik tylko autor. Z: autor może zmienić ustawienia w interfejsie z pominięciem plików | 9, 14 | PO.3.2 przykł. 3 (i) (s. 7); PO.5.1 przykł. 6 (i) (s. 8) | BASE-6* (i) (s. 12); PULL-PUSH-REQ-4 (i) (s. 18) | CICD10.1*, CICD10.2* |
| 9 | Dostęp do instancji | Zapis sesji Session Manager w grupie `ssm-sessions`; `StartSession` w CloudTrail; odrzucony ruch w Flow Logs (grupa `vpc-flow-rejects`). SSH wyłączone, z zewnątrz otwarty tylko HTTP aplikacji | O: Owner, `terraform`. Zapis: usługi AWS. Z: `terraform` (`logs:DeleteLogGroup`, `terraform destroy`) | 12, 13 | PO.5.1 przykł. 4, 7 (s. 8) | 3.2 (s. 11); BASE-8* (i) (s. 12) | CICD10.2* |
| 10 | Zamrożenie wersji potoku | Tag `pipeline-*` z adnotacją, manifest `experiment/versions/variant-*.yaml`, `docs/wersje.md`, przebieg kontrolny w `experiment/data/control-runs/` | O: publiczny. Z: tagu nikt (ruleset `tags`: zakaz usunięcia i przesunięcia; ruleset zmienia autor, zdarzenie 8); manifest i archiwum tylko przez PR | 9, 10 | PS.3.1 (i) (s. 10); PO.3.2 przykł. 3 (i) (s. 7) | GitOps-REQ-2 (i) (s. 21) | — |

Brzmienie zaleceń, na których opiera się kolumna (skrót własny):

- **SSDF PO.3.1 przykł. 4:** ocenić możliwości podpisywania narzędzi, żeby tworzyć niezmienne zapisy dla audytowalności łańcucha narzędzi.
- **SSDF PO.3.3 przykł. 1–3:** ślad audytowy działań bezpiecznego wytwarzania, częstotliwość audytu zebranych informacji, polityka bezpieczeństwa i retencji danych artefaktów.
- **SSDF PO.4.1 przykł. 5:** rejestrować zatwierdzenia, odrzucenia i wnioski o wyjątki od kontroli bezpieczeństwa.
- **SSDF PO.4.2 przykł. 4:** dostęp do zebranych informacji tylko dla uprawnionych i ochrona przed ich zmianą albo usunięciem.
- **SSDF PO.5.1 przykł. 4, 6, 7:** monitorować i audytować wszystkie próby dostępu i użycie dostępu uprzywilejowanego; logować relacje zaufania; stale logować i monitorować operacje i alerty w środowisku wytwarzania.
- **SSDF PS.1.1 przykł. 2:** śledzić w systemie kontroli wersji wszystkie zmiany kodu z przypisaniem do konta osoby.
- **SP 800-204D, 3.2:** „audyt i monitoring” na liście ogólnych środków ochrony środowiska SDLC.
- **SP 800-204D, BASE-6*:** procesy CI/CD regularnie audytowane.
- **SP 800-204D, BASE-8*:** monitorowanie i alarmy w czasie rzeczywistym dla podejrzanych działań na serwerach CI/CD.
- **SP 800-204D, ATT-3*:** magazyn atestacji odporny na manipulację, z silną kontrolą dostępu.

Rozdział 5 SP 800-204D nie ma osobnego wymagania o logowaniu albo audycie. Wprost o audycie mówią tylko ogólne środki z 3.2 i 3.2.1, a w rozdziale 5 wymaganie wobec magazynu atestacji (ATT-3*). Dlatego większość przypisań do SP 800-204D w tabeli jest oznaczona (i). SSDF wymienia ślad audytowy i ochronę zapisu wprost w PO.3, PO.4 i PO.5.

### 4.2. Wariant A i luki

| # | Ślad w wariancie A (`pipeline-a-v1`) | Luka (czego zapis nie obejmuje) |
|---|---|---|
| 1 | Od E09-01 (ADR-0062) gałąź `exp/variant-a` ma ruleset z zakazem force push i usunięcia, jak `exp/variant-b`. Na obu gałęziach administrator może go obejść, na `main` nie | Commity nie są podpisane (D11): autor w commicie jest deklarowany, nie dowiedziony. Przypisanie zmiany do konta daje dopiero PR |
| 2 | PR na `exp/variant-a` jest wymagany od E09-01 (administrator może regułę obejść); checki potoku bazowego: `lint`, `test`, `build` | Brak drugiego recenzenta (H5): zatwierdza i scala ta sama osoba, więc zapis dokumentuje decyzję, a nie niezależną kontrolę |
| 3 | Tylko logi jobów i obraz z etykietą OCI; bez artefaktów i atestacji (ADR-0059, R5), więc łącze obraz → commit nie jest podpisane | Rekord przebiegu znika po 90 dniach (sekcja 1, wiersz 4); retencja atestacji nieznana; Gitleaks nie skanuje zipów archiwum |
| 4 | Ten sam agent i ten sam `deployments.log`, bez weryfikacji atestacji przed wdrożeniem | CloudTrail nie widzi digestu wdrożonego obrazu. Kopia rekordu powstaje tylko w `teardown.ps1` (krok 0 sprawdzony na AWS w E09-01) |
| 5 | Bez różnicy (warstwa konta, niezależna od wariantu) | Tożsamość, która zarządza trailem, może go zatrzymać albo usunąć: ochrona wykrywająca (alarm, historia zdarzeń), nie zapobiegająca. Usunięcie obiektu z kubełka to zdarzenie danych S3, którego trail nie rejestruje; ujawnia je dopiero walidacja integralności (`validate-logs`) |
| 6 | Bez różnicy | Dziennik GitHuba obejmuje 90 dni, bez alertów; eksport (JSON, CSV) tylko ręczny. Logowanie Owner przez AWS Builder ID CloudTrail zapisuje jako `AssumedRole` z `MFAUsed = No` mimo MFA (E09-01). Według dokumentacji AWS pole potwierdza MFA tylko dla użytkowników IAM i roota, więc CloudTrail nie dowodzi użycia MFA przez właściciela |
| 7 | Nie dotyczy: wariant A nie ma bramek | Wyjątek wnosi i zatwierdza ta sama osoba (H5) |
| 8 | Ustawienia repozytorium wspólne dla obu wariantów | Ręczną zmianę w interfejsie (dryf) wykrywa tylko ręczne porównanie `settings.sh show` z plikami; brak alertu |
| 9 | Bez różnicy | Zapis sesji i Flow Logs znikają z warstwą roboczą, bez kopii (ADR-0058). Brak alarmu na rozpoczęcie sesji; trwały ślad to tylko `StartSession` w CloudTrail |
| 10 | Tag `pipeline-a-v1`; przebieg kontrolny bez artefaktów | Tagi z adnotacją nie są podpisane (sprawdzone na `pipeline-b-v2`) |

### 4.3. Wnioski do 4.5

- Każde z dziesięciu zdarzeń zostawia co najmniej jeden zapis poza pamięcią autora. Trwałe (bez terminu) są tylko zapisy w Gicie, w Rekorze i w kubełku CloudTrail. Pozostałe wygasają po 30 albo 90 dniach albo znikają z warstwą roboczą, chyba że ADR-0059 każe je skopiować.
- Odporne na zmianę przez autora są tylko wpisy w Rekorze i historia zdarzeń CloudTrail. Kubełek CloudTrail i archiwum `experiment/data/` są *wykrywające*: zmianę ujawnia walidacja integralności albo `SHA256SUMS`, ale autor może ją wykonać. Resztę autor może usunąć bez śladu poza samym brakiem zapisu. W projekcie jednoosobowym jest to ograniczenie z natury (materiał do 5.3).
- Wariant B dodaje względem A zapisy z podpisem (atestacje, Rekor) i rejestr wyjątków bramek. Zapisy AWS są wspólne dla obu wariantów.

## 5. Ograniczenia

- Rekord przebiegu w API (czasy jobów) znika po 90 dniach razem z logami (sekcja 1, wiersz 4). Po tym czasie numer przebiegu z atestacji prowadzi tylko do archiwum. Dane serii są już w `experiment/data/`.
- Eksport `deployments.log` działa tylko przez `teardown.ps1`. Krok 0 sprawdzono na AWS 2026-12-08 (E09-01).
- Trwały ślad w AWS to CloudTrail: widzi zdarzenia zarządcze (np. start instancji), ale nie digest wdrożonego obrazu. Ten łączy z wdrożeniem tylko kopia `deployments.log`.
- Wariant A nie ma atestacji, więc łącze „digest → commit” opiera się na etykiecie OCI i tagu, które nie są podpisane (R5, materiał do 5.3).
- GitHub nie podaje retencji atestacji i pozwala je usuwać. Atestacji nie kopiujemy; SBOM SPDX jest też w archiwum przebiegu.
- Gitleaks pomija pliki binarne, więc zawartość zipów archiwum nie przechodzi przez bramkę sekretów. W próbie GT-02 wartość sekretu trafiła do raportów Bandita (`sast-reports.zip`). Jest fikcyjna, więc archiwum zostało bez zmian (E09-01, D9).
