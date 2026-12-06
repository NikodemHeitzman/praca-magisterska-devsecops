# 0059. Retencja śladów potoku: archiwum przebiegów w `experiment/data/`, eksport rekordu wdrożeń przy teardown, GHCR bez czyszczenia

- **Status:** przyjęty
- **Data:** 2026-12-06
- **Decydujący:** autor pracy
- **Powiązane:** [0019](0019-srodowisko-efemeryczne-aws.md), [0027](0027-rejestr-obrazow-ghcr.md), [0033](0033-mechanizm-wdrozenia-pull.md), [0034](0034-automatyczne-sprzatanie-eventbridge-scheduler.md), [0039](0039-skrypt-zbierajacy-czasy-potoku.md), [0040](0040-tag-sha-z-nazwa-galezi.md), [0041](0041-zamrozenie-wariantu-a.md), [0049](0049-sbom-syft.md), [0050](0050-atestacje-i-weryfikacja-przed-wdrozeniem.md), [0054](0054-zamrozenie-wariantu-b.md), [0057](0057-cloudtrail-trail-zdarzen-zarzadczych.md), [0058](0058-cloudwatch-logi-i-alarmy.md), [`docs/audyt.md`](../audyt.md), zadania E08-03, E08-04, E09, E15-08, [dziennik 2026-12-06](../log/2026-12-06.md)

## Kontekst

Zadanie E08-03 wymaga polityki retencji artefaktów potoku i ścieżki „wdrożona wersja → przebieg → commit → raporty”. Inwentarz śladów jest w [`docs/audyt.md`](../audyt.md), sekcja 1. Problemy, które wyszły przy inwentarzu (stan z 2026-12-06):

- **90 dni GitHuba.** Raporty skanerów, SBOM, `findings.json` i logi jobów są artefaktami i logami GitHub Actions. Repozytorium jest publiczne, a wtedy retencja wynosi najwyżej 90 dni (ustawienie repozytorium: 90, maksimum 90). Termin w przebiegu 47345137697 liczy się od utworzenia przebiegu: wszystkie artefakty wygasają 2027-03-04. Raporty przebiegu kontrolnego `pipeline-a-v1` (44747792543) i `pipeline-b-v1` (46600121078) wygasną przed obroną, a z nimi dowód, na którym stoją tagi.
- **Ślad wdrożenia w warstwie roboczej.** Agent wdrożenia (ADR-0033) zapisuje `deployments.log` (czas, tag, digest, commit, wynik). Od E08-02 plik trafia do grupy `host` w CloudWatch, ale ta grupa należy do warstwy roboczej i znika przy `terraform destroy` (ADR-0058, C3). CloudTrail w warstwie stałej nie widzi digestu wdrożonego obrazu.
- **GHCR.** Pakiet ma 116 wersji, w tym 52 bez tagu. Wśród nich są dawniej wdrożone wersje `main`, bo tag gałęzi przesuwa się na nowy digest.
- **Wariant A** (`pipeline-a-v1`) nie ma artefaktów ani atestacji. Łącze „digest → commit” daje w nim tylko etykieta OCI `org.opencontainers.image.revision` i tag `<gałąź>-sha-<commit>` (ADR-0040).

Ograniczenia: wariant A jest zamrożony (ADR-0041), wariant B też (ADR-0054); żadna z decyzji nie może zmieniać plików, które czyta potok. Konto AWS wygasa 2027-05-10 (ADR-0020).

## Czynniki decyzyjne

- trwałość dowodów do obrony i dostęp recenzenta bez konta AWS,
- dane eksperymentu w jednym miejscu z analizą (`experiment/PROTOCOL.md`, P4),
- koszt zmiany i liczba ręcznych kroków,
- efemeryczność warstwy roboczej (ADR-0019),
- brak zmian w zamrożonych wariantach.

## Rozważane opcje

**R1. Gdzie archiwizować raporty i logi przebiegów**

1. `experiment/data/` w Gicie: raporty z artefaktów i logi jobów prób serii oraz przebiegów kontrolnych, pobierane skryptem zaraz po przebiegu.
2. Tylko minimum z PROTOCOL: raporty prób serii, bez logów jobów i bez przebiegów kontrolnych.
3. Zasoby wydania GitHub (archiwum `.zip` przy tagu serii).
4. Kubełek S3 w warstwie stałej.

**R2. Ślad wdrożeń po `terraform destroy`**

1. Eksport strumieni `deployments.log` z CloudWatch w `teardown.ps1`, przed `destroy`.
2. Bez archiwizacji: ścieżka audytu tylko przez GHCR, atestacje i Rekor.
3. Grupa logów wdrożeń w warstwie stałej, z dłuższą retencją.

**R3. Czyszczenie GHCR**

1. Bez czyszczenia do E15-08; ręcznie tylko obrazy gałęzi tymczasowych (jak w E08-02).
2. Workflow usuwający wersje bez tagu starsze niż N dni.
3. Jednorazowe czyszczenie po serii E09.

**R4. Forma zapisu:** ADR i `docs/audyt.md` albo tylko `docs/audyt.md`.

**R5. Brak atestacji i raportów w wariancie A:** ograniczenie opisane w 5.3 albo `pipeline-a-v2` z atestacją.

## Decyzja

Decyzje autora z 2026-12-06. Opcje i rekomendacje przygotował agent, autor wybrał je i wskazał powody z listy. We wszystkich pytaniach autor wybrał rekomendację agenta.

| # | Decyzja | Powody autora |
|---|---|---|
| R1 | Archiwum w `experiment/data/` w Gicie: raporty z artefaktów (bez `image-archive`) i logi jobów, dla prób serii i przebiegów kontrolnych, pobierane skryptem zaraz po przebiegu | jedno miejsce z analizą; trwałość i publiczność (przetrwa 90 dni GitHuba i wygaśnięcie konta AWS, recenzent widzi dane bez AWS); bez ręcznych kroków; rozmiar akceptowalny |
| R2 | `teardown.ps1` przed `destroy` eksportuje strumienie `<instance_id>/deployments.log` z grupy `host` do `experiment/data/deployments/<instance_id>.log` | mały koszt zmiany; warstwa robocza zostaje efemeryczna |
| R3 | GHCR bez automatycznego czyszczenia do E15-08; ręcznie usuwamy tylko obrazy gałęzi tymczasowych | brak kosztu; prostota |
| R4 | Osobny ADR (ten) i `docs/audyt.md` | — (wybór bez osobnego pytania o powody) |
| R5 | Wariant A bez zmian; brak atestacji i raportów to ograniczenie opisane w 5.3, a logi jobów A archiwizujemy tak jak w B | — (wybór bez osobnego pytania o powody) |
| R6 | Artefakty i logi zapisane jako oryginalne zipy z API, bajt w bajt (digest zipa artefaktu = digest z API), sumy SHA-256 w osobnym pliku `SHA256SUMS` | potok bez zmian; wierność danych; bramka nie traci zasięgu; mniejszy rozmiar i odporność na kolejne fałszywe alarmy |

**Skąd R6.** Pierwsza wersja skryptu zapisywała artefakty i logi rozpakowane. Na PR #57 bramka `secrets` (Gitleaks, „każde zgłoszenie blokuje”, ADR-0044) zablokowała przebieg 47674189586. Było 216 zgłoszeń, wszystkie fałszywe:
- 214 w `semgrep-ruleset.json`, czyli zrzucie zestawu reguł `p/default` z przykładowymi kluczami we wzorcach reguł (`generic-api-key`, `jfrog-identity-token`),
- po jednym w `archive.json` każdego przebiegu B: suma SHA-256 przy ścieżce z `secrets` w nazwie.

Te same zgłoszenia wróciłyby przy archiwizacji każdej próby serii. Autor wybrał R6 tego samego dnia, już po przyjęciu R1–R5; ADR nie był jeszcze scalony, więc decyzja trafia tutaj, a nie do nowego ADR. Odrzucone w R6:
- wyjątek ścieżki `experiment/data/` w `.gitleaks.toml`: zmiana konfiguracji wariantu B, czyli tag `pipeline-b-v3` i nowy przebieg kontrolny przed serią (ADR-0054, P8), a bramka nie widziałaby całego katalogu danych,
- pominięcie zrzutu reguł i zmiana formatu `archive.json`: kruche, bo każdy nowy raport może dać kolejny fałszywy alarm.

Odrzucone w R1: zasoby wydania (osobne miejsce i ręczny krok), S3 (poświadczenia przy zapisie, znika przy E15-08 albo z kontem), samo minimum z PROTOCOL (tagi `pipeline-*` traciłyby dowód z przebiegu kontrolnego). W R2: grupa w warstwie stałej (zmiana ADR-0058 C3 i polityki IAM), brak archiwizacji (luka w odpowiedzi „co było wdrożone o danej godzinie”). W R3: workflow czyszczący (usuwa wdrożone wersje i cele rollbacku, wymaga uprawnień do usuwania pakietów), czyszczenie po serii (niepotrzebne przy braku kosztu).

**Realizacja:**

- **Skrypt** [`experiment/scripts/archive_run.py`](../../experiment/scripts/archive_run.py) (biblioteka standardowa, token jak w `collect_timings.py`). Dla każdego przebiegu zapisuje w `<katalog>/<run_id>/`:
  - `run.json` (obiekt przebiegu z API),
  - `artifacts/<nazwa>.zip` (zip artefaktu z API, poza `--skip`, domyślnie `image-archive`),
  - `logs.zip` (zip logów jobów próby 1 z API),
  - `archive.json`: chwila archiwizacji, commit, gałąź, zdarzenie, dla każdego artefaktu id, rozmiar, termin wygaśnięcia, digest zipa z API i wynik porównania z pobranym zipem,
  - `SHA256SUMS`: SHA-256 pozostałych plików w formacie `sha256sum -c`; `--verify` sprawdza je bez sieci.

  Niezgodny digest albo uszkodzony zip (CRC każdego elementu) przerywa skrypt. `.gitattributes` zapisuje zipy jako binarne, a pliki tekstowe archiwum bez zamiany końców wierszy.
- **Przebiegi kontrolne zarchiwizowane** w [`experiment/data/control-runs/`](../../experiment/data/control-runs/) (2026-12-06): 44747792543 (`pipeline-a-v1`, sam log), 46600121078 (`pipeline-b-v1`) i 47345137697 (`pipeline-b-v2`), po 9 artefaktów, digest wszystkich 18 zipów zgodny z API.
- **Seria E09:** archiwizacja każdej próby zaraz po przebiegu, katalog serii według struktury ustalonej w E09 (PROTOCOL P4).
- **`teardown.ps1`, krok 0:** nazwa grupy z `terraform output -json` (`log_groups.host`), strumienie kończące się na `/deployments.log`, zdarzenia przez `filter-log-events`. Błąd eksportu nie zatrzymuje `destroy` (koszt działających zasobów jest ważniejszy od brakującego rekordu); skrypt wypisuje ostrzeżenie. Polityka użytkownika `terraform` już pozwala na `DescribeLogStreams` i `FilterLogEvents` w grupach `/devsecops-thesis/*`.

## Konsekwencje

- (+) Ścieżka „wdrożona wersja → przebieg → commit → raporty” działa po 90 dniach: digest i commit z atestacji (API GitHuba, GHCR, Rekor) albo z etykiety obrazu, raporty i logi z `experiment/data/`. `SHA256SUMS` pozwala sprawdzić, że pliki nie zmieniły się po archiwizacji, a digest zipa artefaktu jest tym samym, który podawało API (`archive.json`).
- (+) Automatyczne sprzątanie (ADR-0034) usuwa tylko instancję, a grupy logów zostają do `teardown.ps1`, więc eksport obejmuje też instancje usunięte harmonogramem.
- (+) Żadna zmiana nie dotyka plików zamrożonych tagami `pipeline-a-v1` i `pipeline-b-v2`.
- (−) Rozmiar: archiwum jednego przebiegu B to około 1,3 MB (9 zipów artefaktów 1,13 MB, logi 0,12 MB; przebieg 47345137697). Po rozpakowaniu byłoby to około 9 MB (SBOM SPDX 2,6 MB, SARIF Semgrepa 1,9 MB, raport Trivy 1,2 MB). Przy 20 próbach wariantu B repozytorium urośnie o około 26 MB. Wariant A ma tylko logi (około 0,05 MB na przebieg).
- (−) Raportów nie da się przeglądać w interfejsie GitHuba; analiza (np. `aggregate_findings.py`) rozpakowuje zipy (R6).
- (−) Gitleaks pomija pliki binarne, więc zawartość zipów nie przechodzi przez bramkę sekretów. Dotyczy to zwłaszcza próby GT-02 (sekret generowany skryptem, ADR-0056): czy jej raporty albo logi zawierają wartość sekretu, trzeba sprawdzić przed archiwizacją (TODO: zweryfikować w pilotażu E09-01).
- (−) Rekord przebiegu w API (czasy jobów i kroków) może zniknąć po 90 dniach razem z logami: dokumentacja tego nie rozstrzyga (TODO: zweryfikować po 2027-02-11, gdy najstarszy przebieg przekroczy 90 dni). Czasy zapisuje `collect_timings.py` (ADR-0039), a `run.json` zapisuje `archive_run.py`, więc dane serii nie zależą od tej odpowiedzi.
- (−) Eksport `deployments.log` działa tylko przez `teardown.ps1`. Usunięcie warstwy inną drogą (ręczny `terraform destroy`) go pomija. Ostatnie wiersze z instancji usuniętej harmonogramem mogą nie dotrzeć do CloudWatch, jeśli agent nie zdążył ich wysłać (TODO: zweryfikować).
- (−) Krok 0 nie był jeszcze uruchomiony na AWS (brak sesji 2026-12-06). TODO: zweryfikować w najbliższej sesji z warstwą roboczą (pilotaż E09-01).
- (−) Atestacji i wpisów w Rekorze nie archiwizujemy; GitHub nie podaje retencji atestacji i pozwala je usuwać. Rekor jest tylko do dopisywania, a SBOM SPDX jest też w archiwum przebiegu.
- (−) Wariant A: łącze digest → commit opiera się na niepodpisanej etykiecie i tagu (R5, materiał do 5.3).
- Archiwizacja przebiegów kontrolnych staje się częścią zamrażania wariantu (P8 z ADR-0054): po każdym nowym tagu `pipeline-*` przebieg kontrolny trafia do `experiment/data/control-runs/`.
- E08-04 dostaje inwentarz i ścieżkę z `docs/audyt.md` jako wejście do mapy audytowalności.

## Źródła

Sprawdzone 2026-12-06:

- GitHub Docs, usuwanie artefaktów workflow (domyślnie 90 dni): https://docs.github.com/en/actions/how-tos/manage-workflow-runs/remove-workflow-artifacts
- GitHub Docs, ustawienia GitHub Actions repozytorium (repozytorium publiczne: 1–90 dni): https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository
- GitHub Docs, przechowywanie danych z workflow (`retention-days` nie przekracza limitu repozytorium): https://docs.github.com/en/actions/tutorials/store-and-share-data
- GitHub REST API: `GET /repos/{owner}/{repo}/actions/permissions/artifact-and-log-retention` (odpowiedź `{"days":90,"maximum_allowed_days":90}`), lista artefaktów przebiegu 47345137697 (`expires_at`).
- GitHub Docs, usuwanie i przywracanie pakietu (przywrócenie w ciągu 30 dni): https://docs.github.com/en/packages/learn-github-packages/deleting-and-restoring-a-package
- GitHub Docs, rozliczanie GitHub Packages (pakiety publiczne bezpłatne): https://docs.github.com/en/billing/concepts/product-billing/github-packages
- GitHub Docs, zarządzanie atestacjami (usuwanie): https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/manage-attestations
- Sigstore, Rekor (log tylko do dopisywania): https://docs.sigstore.dev/logging/overview/ i https://docs.sigstore.dev/logging/sharding/
