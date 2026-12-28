# Ocena poziomu SLSA Build wariantów A i B (E07-09, E09-06)

Ocena metryki M8 (`docs/metodyka.md`): najwyższy poziom SLSA Build, którego wszystkie wymagania ścieżki Build są spełnione, i niespełnione wymagania poziomu wyższego. Lista wymagań pochodzi z tabeli w `docs/notes/slsa.md`, sekcja 2 [@SLSA-1.2]. Decyzje dotyczące potoku opisuje [ADR-0050](adr/0050-atestacje-i-weryfikacja-przed-wdrozeniem.md).

- **Stan oceniany:** zamrożone wersje `pipeline-a-v1` i `pipeline-b-v2` (2026-12-19, E09-06). Wstępna ocena z E07-09 dotyczyła commita `71ec119` (2026-11-27). Od tego czasu `attest.yml`, `verify-attestation.sh` i `deploy-agent.sh` się nie zmieniły, a do `devsecops-ci.yml` doszły joby `workflow-lint`, `dast` i `report`.
- **Ocena:** sporządzona przez agenta AI, zatwierdzona przez autora 2026-12-19. Na polecenie autora 2026-12-20 poprawiono opis podstawy L3 (zastrzeżenie Z6); stany wymagań i wynik M8 się nie zmieniły. Rozstrzygnięcie H3b (E09-07): potwierdzona, [`hypotheses.md`](../experiment/analysis/hypotheses.md).

## Wynik

**Wariant B, Build L2: spełniony**, z zastrzeżeniem do SLSA-0 (niżej). Próg hipotezy H3b (M8 ≥ L2) jest osiągnięty.

**Wariant B, Build L3: spełniony z zastrzeżeniami, według własnej oceny wymagań specyfikacji.** Podstawą jest rozdzielenie budowania i podpisu: `id-token: write` ma tylko job `attest` (reusable workflow), a weryfikacja używa `--signer-workflow`. Nie jest to układ, dla którego GitHub deklaruje L3 (Z6). Zgodnie z decyzją autora z 2026-10-28 (E02-05, wariant A) L3 jest wynikiem ponad próg i w pracy podaje się go razem z tymi zastrzeżeniami.

**Wariant A: L0.** `baseline-ci.yml` nie tworzy provenance, więc nie spełnia SLSA-P3 ani SLSA-B1, wymaganych od L1. Dla obrazu z produkcji (`sha256:2a872980…d76109`, przebieg [50382716813](https://github.com/NikodemHeitzman/praca-magisterska-devsecops/actions/runs/50382716813)) `gh attestation verify` zwraca HTTP 404: brak atestacji (2026-12-19).

## Dowody wspólne (wariant B)

Provenance ostatniego obrazu B wdrożonego na AWS, z przebiegu push [50403329277](https://github.com/NikodemHeitzman/praca-magisterska-devsecops/actions/runs/50403329277). Katalog `.github/` tego commita jest identyczny z `pipeline-b-v2`. Wynik `gh attestation verify` z 2026-12-19: [`attestation-b.json`](../experiment/data/compliance/attestation-b.json).

| Pole | Wartość |
|---|---|
| podmiot | `ghcr.io/nikodemheitzman/praca-magisterska-devsecops@sha256:3a34a9be…fac1a1` |
| `predicateType` | `https://slsa.dev/provenance/v1` |
| `buildType` | `https://actions.github.io/buildtypes/workflow/v1` |
| `externalParameters.workflow` | `path: .github/workflows/devsecops-ci.yml`, `ref: refs/heads/exp/variant-b`, repozytorium `NikodemHeitzman/praca-magisterska-devsecops` |
| `internalParameters.github` | `event_name: push`, `runner_environment: github-hosted` |
| `resolvedDependencies` | commit `9894870…` |
| `runDetails.builder.id` | `…/.github/workflows/attest.yml@refs/heads/exp/variant-b` |
| `invocationId` | `…/actions/runs/50403329277/attempts/1` |
| certyfikat | `buildSignerURI` = `attest.yml`, `buildConfigURI` = `devsecops-ci.yml` |
| wpis w logu przejrzystości | Rekor, 2026-12-18T22:41:52Z |

Atestacja SBOM (SPDX 2.3) tego samego digestu też przechodzi weryfikację.

Weryfikacja przez konsumenta (ADR-0050):

- **Job `verify`** w każdym przebiegu push uruchamia cztery przypadki bez logowania. Przeszły w przebiegu kontrolnym `pipeline-b-v2` (47345137697) i w przebiegu 50403329277.
- **Agent na instancji AWS** (test z 2026-11-27):
  - obraz z atestacją: wdrożony,
  - obraz bez atestacji: agent czeka,
  - atestacja z innego refu: odrzucona.
- **Wdrożenie z 2026-12-18:** agent wdrożył digest `sha256:3a34a9be…` po weryfikacji ([log wdrożeń](../experiment/data/deployments/i-0d049cc10f3ff900f.log)).

## Tabela wymagań (wariant B)

Stan: ✓ spełnione, ◐ spełnione z zastrzeżeniem, ✗ niespełnione. Kolumna „Poziom” podaje najniższy poziom, który wymaga danej pozycji.

| ID | Wymaganie (skrót) | Poziom | Stan | Dowód w projekcie |
|---|---|---|---|---|
| SLSA-0 | najlepsze praktyki bezpieczeństwa | L1 | ◐ | pośrednio, przez listę kontrolną M7 ([`compliance.md`](../experiment/results/compliance.md)): B spełnia 6 z 7 pozycji MUST. Dostęp, sekrety i aktualizacje są objęte kontrolami, ale nie w pełni. Zastrzeżenie Z5 |
| SLSA-P1 | platforma zdolna do docelowego poziomu | L1 | ✓ | GitHub Actions, runnery hostowane (ADR-0001, ADR-0042) |
| SLSA-P2 | spójny proces buildu | L1 | ✓ | jeden workflow `devsecops-ci.yml` wyzwalany pushem na `main` i `exp/variant-*`; w provenance `externalParameters.workflow` |
| SLSA-P3 | dystrybucja provenance | L1 | ✓ | atestacje w API atestacji repozytorium, w GHCR obok obrazu (`push-to-registry`, tag `sha256-<hex>`) i w publicznym Rekorze |
| SLSA-B1 | provenance istnieje i wskazuje artefakt digestem | L1 | ✓ | `subject` = digest obrazu z wyjścia joba `build`; `gh` wymaga predykatu SLSA v1 |
| SLSA-B2 | provenance autentyczne (podpis, dane z platformy) | L2 | ✓ | podpis Sigstore, certyfikat Fulcio z tożsamością workflow z tokenu OIDC GitHuba, predykat z claimów OIDC (`actions/attest`, `docs/notes/slsa.md` 3.1); `gh` sprawdza podpis i wpis w logu |
| SLSA-B3 | provenance niepodrabialne | L3 | ◐ | `id-token: write` ma tylko job `attest` (reusable `attest.yml`); `build` i pozostałe joby go nie mają. Workflow bez `workflow_dispatch`, `inputs` i `vars`. `builder.id` i podpisujący = `attest.yml`, weryfikacja z `--signer-workflow`. Zastrzeżenia Z1–Z3 i Z6 |
| SLSA-B4 | platforma hostowana | L2 | ✓ | `runner_environment: github-hosted`; `--deny-self-hosted-runners` w weryfikacji |
| SLSA-B5a | build bez dostępu do sekretu podpisu | L3 | ◐ | jak SLSA-B3: sekret OIDC dostępny tylko w jobie `attest`, który ma jedynie kroki `download-artifact`, logowanie do GHCR i `actions/attest`. Zastrzeżenie Z1 |
| SLSA-B5b | buildy równoległe nie wpływają na siebie | L3 | ✓ | wszystkie joby na `ubuntu-24.04` (osobna VM), bez etykiet jednoprocesorowych |
| SLSA-B5c | efemeryczne środowisko | L3 | ✓ | nowa VM na każdy job (runnery hostowane GitHuba) |
| SLSA-B5d | brak zatrucia cache | L3 | ✓ | bez `actions/cache` i cache BuildKit; `setup-uv` z `enable-cache: false` (ADR-0038); w Dockerfile `uv sync --no-cache`; obraz budowany na świeżej VM |
| SLSA-B5e | brak zdalnego wpływu na build | L3 | ✓ | brak akcji zdalnego dostępu do runnera; actionlint i zizmor bez uwag (ADR-0043) |
| SLSA-K1 | konsument sprawdza autentyczność | L2 | ✓ | agent wdrożenia (egzekwowanie) i job `verify` (`verify-attestation.sh`, `gh attestation verify --bundle`); test negatywny na instancji i w CI |
| SLSA-K2 | konsument sprawdza oczekiwania | L1 (SHOULD) | ◐ | sprawdzane: repozytorium (`--repo`), podpisujący (`--signer-workflow`), ref źródłowy (`--source-ref`), runner hostowany, typ predykatu. Nie sprawdza się wprost `buildType` ani nierozpoznanych parametrów zewnętrznych (`gh` tego nie robi). Pozycja ma stopień SHOULD |

## Zastrzeżenia do L3

- **Z1. Podział na najemcę i platformę jest umowny.** L3 zakłada, że płaszczyzna sterowania jest poza kontrolą najemcy (`terminology#build-model`). Tutaj autor pisze zarówno `devsecops-ci.yml`, jak i `attest.yml`, w tym samym repozytorium. Zmianę `attest.yml` na `main` ogranicza ruleset: wymagany PR, 0 zatwierdzeń, bez obejść. Na `exp/variant-b`, skąd pochodzi oceniany obraz, ruleset ma stałe obejście dla właściciela (ADR-0062), więc ograniczenie jest słabsze. W projekcie jednoosobowym nie ma drugiej osoby, która recenzuje zmianę. Uzasadnienie GitHuba (reusable workflow jako sprawdzone instrukcje buildu) ma tu słabsze oparcie (`docs/notes/slsa.md`, 3.3).
- **Z2. Digest przychodzi z joba `build`.** `attest` dostaje digest przez wyjście joba (`needs.build.outputs.digest`). To kanał kontrolowany przez platformę, jak w `slsa-github-generator`. Wartość ustala jednak krok użytkownika w `build`. Provenance poświadcza, że ten workflow wskazał ten digest, a nie że obraz zbudowano bit po bicie w opisany sposób. Specyfikacja dopuszcza ten model (`build-requirements`), ale to granica tego, co L3 gwarantuje.
- **Z3. Kompletność parametrów zewnętrznych.** Provenance z `actions/attest` zawiera tylko `workflow` (ścieżka, ref, repozytorium) i nie zapisuje `inputs` ani `vars` (`docs/notes/slsa.md`, 3.1). Wymaganie jest spełnione dlatego, że workflow nie ma `inputs` ani nie czyta `vars`. Dodanie ich później po cichu złamałoby SLSA-B3. Warto to sprawdzać przy zamrożeniu B.
- **Z4. Weryfikacja w CI nie jest egzekwowaniem.** Job `verify` może usunąć ktoś, kto zmienia definicję potoku (`docs/notes/slsa.md`, 3.4). Wdrożenie blokuje agent na instancji, którego konfigurację ustala Terraform, a nie potok (ADR-0050).
- **Z6. Układ inny niż w dokumentacji GitHuba.** GitHub deklaruje L3, gdy reusable workflow **buduje** artefakt i wystawia atestację (GitHub Docs, „Artifact attestations” i „Using artifact attestations and reusable workflows to achieve SLSA v1 Build Level 3”, dostęp 2026-12-20). Tutaj obraz powstaje w jobie `build` pliku `devsecops-ci.yml`, a `attest.yml` zawiera tylko atestację. Deklaracja GitHuba nie obejmuje więc tego układu wprost. Ocena L3 opiera się na wymaganiu, aby sekret podpisujący był niedostępny dla kroków budowania (SLSA-B3, SLSA-B5a), i na analizie w `docs/notes/slsa.md`, 3.3.

## Zastrzeżenie do SLSA-0

- **Z5. Wymagania „najlepszych praktyk” nie da się sprawdzić wprost** (`docs/notes/slsa.md`, sekcja 1). Lista M7 pokazuje luki: jeden administrator bez drugiego recenzenta, niepodpisane commity, brak procedury po wykryciu sekretu i statyczny klucz użytkownika `terraform`. Klucz nie jest dostępny dla potoku ani nie służy do podpisu provenance. SLSA-0 uznano za spełnione z zastrzeżeniem (decyzja autora z 2026-12-19 na podstawie opinii agenta). Gdyby ocenić je jako niespełnione, M8 wynosiłoby L0, bo SLSA-0 obowiązuje od L1.

## Niespełnione albo niepotwierdzone wymagania (do M8)

- SLSA-0: spełnione z zastrzeżeniem Z5.
- SLSA-K2 (SHOULD): brak sprawdzenia `buildType` i odrzucania nierozpoznanych parametrów zewnętrznych. Można to dodać jako kontrolę JSON wyniku `gh --format json`. Decyzja należy do autora: TODO: zweryfikować, czy warto.
- L3: zastrzeżenia Z1–Z3 i Z6. Wymagania uznano za spełnione tylko z zastrzeżeniami, według własnej oceny, a nie deklaracji GitHuba (materiał do 5.3).

## Źródła

- [@SLSA-1.2]: `build-track-basics`, `build-requirements`, `verifying-artifacts`, `terminology#build-model`; notatki `docs/notes/slsa.md`.
- [@NIST-SP800-204D]: BUILD-3*, ATT-1*, ATT-4*; notatki `docs/notes/nist-800-204d.md`.
- Dokumentacja GitHuba o artifact attestations i poziomie L3 z reusable workflow: odnośniki w `docs/notes/slsa.md`, „Źródła użyte w notatce”.
- Dane: przebiegi `devsecops-ci` 47345137697 i 50403329277; test AWS w ADR-0050 i logi wdrożeń z 2026-12-18. Wstępna ocena z E07-09 korzystała z przebiegów 45992258765, 45994110024, 45995528608 i 45999735380.
