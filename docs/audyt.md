# Audyt: retencja artefaktów i ścieżka od wdrożenia do raportów

Dokument z E08-03 (2026-12-06): co zostaje po potoku i po wdrożeniu, jak długo, i jak dojść od wdrożonej wersji do raportów. Uzasadnienie polityki: [ADR-0059](adr/0059-retencja-i-archiwizacja-artefaktow.md). Mapę audytowalności (zdarzenie → zapis → dostęp → zalecenie) dopisze E08-04.

## 1. Inwentarz śladów i ich retencja

Stan sprawdzony 2026-12-06: ustawienia repozytorium przez API, przebieg kontrolny `pipeline-b-v2` (47345137697) i pakiet w GHCR.

| # | Ślad | Gdzie leży | Retencja | Źródło |
|---|---|---|---|---|
| 1 | Raporty skanerów, SBOM (CycloneDX i SPDX), `findings.json` (9 artefaktów wariantu B) | artefakty GitHub Actions | `retention-days: 90` w `devsecops-ci.yml`. Ustawienie repozytorium: 90 dni, maksimum 90 (API `actions/permissions/artifact-and-log-retention`). W przebiegu 47345137697 `expires_at` = chwila utworzenia przebiegu + 90 dni (2027-03-04T13:34:42Z) dla wszystkich artefaktów | GitHub Docs: domyślnie 90 dni, w repozytorium publicznym 1–90 dni, `retention-days` nie może przekroczyć ustawienia repozytorium. Od czego liczony termin: dokumentacja nie mówi, obserwacja jak obok |
| 2 | `image-archive` (archiwum obrazu dla SBOM i DAST) | artefakt Actions | 1 dzień; dane pośrednie (ADR-0049) | workflow |
| 3 | Logi jobów | GitHub Actions | to samo ustawienie co artefakty: 90 dni | GitHub Docs |
| 4 | Rekord przebiegu (metadane, czasy jobów i kroków w REST API) | GitHub Actions | TODO: zweryfikować. Dokumentacja nie mówi jednoznacznie, czy rekord przebiegu znika razem z logami. Najstarszy przebieg repozytorium jest z 2026-11-13, więc obserwacja będzie możliwa dopiero od 2027-02 | — |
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

## 4. Ograniczenia

- Rekord przebiegu w API (czasy jobów) może zniknąć po 90 dniach razem z logami; dokumentacja tego nie rozstrzyga. TODO: zweryfikować po 2027-02-11 (najstarszy przebieg repozytorium: 2026-11-13). Dane serii są już w `experiment/data/`.
- Eksport `deployments.log` działa tylko przez `teardown.ps1`. Krok 0 nie był jeszcze uruchomiony na AWS: TODO: zweryfikować w najbliższej sesji z warstwą roboczą.
- Trwały ślad w AWS to CloudTrail: widzi zdarzenia zarządcze (np. start instancji), ale nie digest wdrożonego obrazu. Ten łączy z wdrożeniem tylko kopia `deployments.log`.
- Wariant A nie ma atestacji, więc łącze „digest → commit” opiera się na etykiecie OCI i tagu, które nie są podpisane (R5, materiał do 5.3).
- GitHub nie podaje retencji atestacji i pozwala je usuwać. Atestacji nie kopiujemy; SBOM SPDX jest też w archiwum przebiegu.
- Gitleaks pomija pliki binarne, więc zawartość zipów archiwum nie przechodzi przez bramkę sekretów. Przy próbie GT-02 (sekret generowany skryptem, ADR-0056) trzeba przed archiwizacją sprawdzić, czy raporty albo logi zawierają wartość sekretu: TODO: zweryfikować w pilotażu E09-01.
