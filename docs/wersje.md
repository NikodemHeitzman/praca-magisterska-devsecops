# Wersje wariantów A i B

> Plik generowany przez `experiment/scripts/versions_table.py` z `experiment/versions/variant-a.yaml` i `variant-b.yaml`. Nie edytuj go ręcznie: zmień manifest i uruchom skrypt ponownie (ADR-0054, P1). `—` oznacza, że wariant nie używa danej pozycji.

## Zamrożenie

| | Wariant A | Wariant B |
|---|---|---|
| Tag | `pipeline-a-v1` | `pipeline-b-v1` |
| Data zamrożenia | 2026-11-20 | 2026-12-01 |
| Przebieg kontrolny | [44747792543](https://github.com/NikodemHeitzman/praca-magisterska-devsecops/actions/runs/44747792543) (`b5769b0`) | [46600121078](https://github.com/NikodemHeitzman/praca-magisterska-devsecops/actions/runs/46600121078) (`87af2ff`) |
| Runner | ubuntu-24.04 (obserwacja: ubuntu24/20261116.133) | ubuntu-24.04 (obserwacja: ubuntu24/20261122.23) |
| Workflow | baseline-ci.yml, rollback.yml | devsecops-ci.yml, attest.yml, rollback.yml |

## Akcje GitHub

Wszystkie akcje są przypięte do pełnego SHA commita.

| Akcja | A | B | SHA (B) | Joby B |
|---|---|---|---|---|
| `actions/attest` | — | v4.2.2 | `1e69f48acb82…` | attest |
| `actions/checkout` | v7.0.1 | v7.0.1 | `3d3c42e5aac5…` | lint, test, workflow-lint, secrets, sast, sca, iac, build, sbom, dast, report, verify, attest |
| `actions/download-artifact` | — | v8.0.2 | `9000827ccba6…` | sbom, dast, report, attest |
| `actions/upload-artifact` | — | v7.0.2 | `cf430e030ddb…` | secrets, sast, sca, iac, build, sbom, dast, report, workflow-lint |
| `astral-sh/setup-uv` | v10.3.3 | v10.3.3 | `68559e99cc80…` | lint, test |
| `github/codeql-action/upload-sarif` | — | v4.39.3 | `33d7b85da1a0…` | secrets, sast, iac, build |

## Narzędzia

| Narzędzie | A | B | Przypięcie | Job (B) |
|---|---|---|---|---|
| uv | 0.13.6 | 0.13.6 | archiwum, SHA-256 `f29c3e94ffab…` | lint, test |
| python_ci | 3.14 | 3.14 | nieprzypięte (obserwacja: CPython 3.14.10) | lint, test |
| docker | nieznana | nieznana | nieprzypięte (obserwacja: TODO: zweryfikować w spisie oprogramowania obrazu runnera ubuntu24/20261122.23) | test, build, dast |
| gitleaks | — | 8.30.1 | obraz `ghcr.io/gitleaks/gitleaks@sha256:c00b6bd0aeb3…` | secrets |
| semgrep | — | 1.185.0 | PyPI, .github/tools/semgrep.txt | sast |
| bandit | — | 1.9.4 | PyPI, .github/tools/bandit.txt | sast |
| pip_audit | — | 2.10.1 | PyPI, .github/tools/sca.txt | sca |
| uv_sca | — | 0.13.6 | PyPI, .github/tools/sca.txt | sca |
| python_sca | — | 3.14.10 | obraz `python:3.14-slim@sha256:22eafb370920…` | sca, build, sbom |
| python_runnera | — | 3.12 | nieprzypięte (obserwacja: 3.12) | sast, iac |
| checkov | — | 3.4.5 | PyPI, .github/tools/iac.txt | iac |
| trivy_config | — | 0.76.2 | obraz `ghcr.io/aquasecurity/trivy@sha256:8f6bb947dbc5…` | iac |
| trivy_image | — | 0.76.2 | obraz `ghcr.io/aquasecurity/trivy@sha256:8f6bb947dbc5…` | build |
| pyyaml_image_gate | — | 6.0.3 | PyPI, .github/tools/image.txt | build |
| syft | — | 1.57.2 | obraz `anchore/syft:v1.57.2@sha256:e97e20b6e6d1…` | sbom |
| zap | — | 2.17.0 | obraz `ghcr.io/zaproxy/zaproxy@sha256:9624669db72f…` | dast |
| pyyaml_dast_gate | — | 6.0.3 | PyPI, .github/tools/dast.txt | dast |
| aggregate_findings | — | findings/1 | `experiment/scripts/aggregate_findings.py` w repozytorium | report |
| pyyaml_report | — | 6.0.3 | PyPI, .github/tools/report.txt | report |
| hadolint | — | 2.15.1 | obraz `ghcr.io/hadolint/hadolint@sha256:32dac94127fd…` | iac |
| gh | — | 2.105.0 | tarball gh_2.105.0_linux_amd64.tar.gz z wydania cli/cli | verify |
| actionlint | — | 1.7.12 | obraz `rhysd/actionlint@sha256:b1934ee5f1c5…` | workflow-lint |
| zizmor | — | 1.32.0 | obraz `ghcr.io/zizmorcore/zizmor@sha256:3014cc8f68f6…` | workflow-lint |

## Obrazy aplikacji

Należą do aplikacji, którą zamraża tag czystej wersji (P1), a nie tag potoku.

| Obraz | Plik | A | B |
|---|---|---|---|
| `ghcr.io/astral-sh/uv:0.13.6` | `app/Dockerfile` | `sha256:af22a52f5eaf…` | `sha256:af22a52f5eaf…` |
| `motoserver/moto:5.2.5` | `app/compose.yaml` | — | `sha256:59a1965d8452…` |
| `postgres:18-alpine` | `app/compose.yaml` | `sha256:10a5c69a8303…` | `sha256:10a5c69a8303…` |
| `python:3.14-slim` | `app/Dockerfile` | `sha256:9aaa474097d0…` | `sha256:9aaa474097d0…` |

## Zależności aplikacji

| | A | B |
|---|---|---|
| `app/uv.lock`, SHA-256 | `dc745aad4e5b…` | `a7eb20eb1b90…` |
| Liczba pakietów | 63 | 63 |
