# Podrozdział 4.4: lista cytowań do sprawdzenia w źródle

Lista do zadania E12-04. Agent (Claude Code) napisał tekst 2026-12-28 na podstawie notatek w rejestrze źródeł, notatek zadań E07 i plików w tagu `pipeline-b-v2`. W tej sesji nie otwierał oryginałów cytowanych dokumentów.

Znaczenie pola: `[ ]` autor nie potwierdził lektury tego fragmentu, `[x]` fragment potwierdzono wcześniej (podano gdzie).

## Cytowania

- [ ] **4.4.1, [@GitHub-SARIF]** GitHub wczytuje pliki SARIF innych narzędzi i pokazuje je jako alerty. Źródło ma stan `opracowanie`.
- [ ] **4.4.3, [@actionlint-README]** kontrola składni i typów wyrażeń oraz wstrzyknięć skryptu przez niezaufane dane. Źródło ma stan `opracowanie`.
- [ ] **4.4.4, [@Trivy-Docs, „Severity Selection”]** ważność najpierw od dostawcy, potem z NVD. Źródło ma stan `opracowanie`.
- [ ] **4.4.4, [@NIST-SP800-204D, pkt 1.2]** dokument nie określa formatu SBOM (`nist-800-204d.md`).

Twierdzenia o działaniu narzędzi bez cytowania pochodzą z testów i pomocy narzędzi opisanych w ADR-ach i notatkach E07, a nie z rejestru źródeł. Dotyczy to m.in. opcji `--severity` Semgrepa, wyciszeń w Trivy i Checkovie, podwójnych wpisów pip-audit oraz aktualizacji dodatków ZAP.

## Liczby i fakty z repozytorium

| W tekście | Skąd |
|---|---|
| wersje i sposób przypięcia (tabela 4.6) | `docs/wersje.md`, `experiment/versions/variant-b.yaml` |
| progi (tabela 4.6) | skrypty bramek w `.github/scripts/` i zadania `secrets`, `workflow-lint` w `devsecops-ci.yml` |
| 61 wyjątków: 25 Checkov, 13 Trivy config, 16 Trivy obraz, 4 ZAP, 2 Semgrep, 1 Bandit | `.github/gate-exceptions.yaml` w `pipeline-b-v2` |
| wyjątek zizmora | `.github/zizmor.yml` |
| listingi 4.1–4.3 | `devsecops-ci.yml` w `pipeline-b-v2`; 4.3 to pierwsze polecenie kroku, bez konwersji do SARIF |
| 7 skanów z SARIF, raporty przez 90 dni | kroki `upload-sarif` i `retention-days` w `devsecops-ci.yml` |
| 3 zgłoszenia z poprawką w skanie z 2026-11-08 | notatka E05-01, ADR-0048 |
| 16 podatności ponad progiem, baza z 2026-11-25 | ADR-0048 |
| 303 rekordy, 11 skanów, 0 blokujących | przebieg 47345137697, `variant-b.yaml` |
| CWE w 4 z 11 raportów, brak ważności w 4 narzędziach | ADR-0053 |
| kody wyjścia przy braku celu | `kontrola_zamrozenia` w `variant-b.yaml` |
| zmiana samego `uv.lock` przechodzi przez pip-audit | notatka E07-05 |
