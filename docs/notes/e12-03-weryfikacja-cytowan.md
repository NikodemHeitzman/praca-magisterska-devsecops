# Podrozdział 4.3: lista cytowań do sprawdzenia w źródle

Lista do zadania E12-03. Agent (Claude Code) napisał tekst 2026-12-28 na podstawie notatek w rejestrze źródeł i plików w tagach. W tej sesji nie otwierał oryginałów cytowanych dokumentów.

Stan listy: tekst 4.3 w Claude Docs, rewizja 878, 2026-12-28.

Znaczenie pola: `[ ]` autor nie potwierdził lektury tego fragmentu, `[x]` fragment potwierdzono wcześniej (podano gdzie).

## 4.3.2. Rozmieszczenie kontroli w wariancie B

- [x] **[@Rajapakse2022, pkt 4.6.5]** brak zgody co do tego, które kontrole przesunąć w lewo i dokąd. Sprawdzone w `e10-01-weryfikacja-cytowan.md`.
- [ ] **[@NIST-SP800-204D, pkt 5.2, s. 21]** skan obrazu po zbudowaniu, a przed wypchnięciem do rejestru (DEPLOY-REQ-5, `nist-800-204d.md`). Źródło ma stan `tak`.

## 4.3.3. Mapowanie (tabela 4.5)

- [ ] **[@NIST-SP800-204D], [@NIST-SP800-218], [@OWASP-Top10-CICD]** wiersze tabeli pochodzą z tabeli w `docs/projekt-potoku.md`, sekcja 3. Agent scalił kroki B01–B24 w 16 wierszy i nie porównywał ich ponownie z dokumentami.
- [ ] **Znak †** (PS.1.1 dla skanu sekretów, PS.2.1 i PS.3.1 dla atestacji) to interpretacja autora (ADR-0042, D10).

## 4.3.4. Polityka bramek

- [ ] **[@OWASP-DevSecOps-Guideline, rozdz. 2-3-5]** tryb fail closed: brak raportu to błąd, a nie wynik bez zgłoszeń. To samo miejsce cytuje wcześniejszy fragment o progach (typowy punkt wyjścia, omijanie zbyt surowych bramek).

## 4.3.5. Tożsamość, sekrety i utwardzenie workflowów

- [ ] **[@GitHub-OIDC, „How OIDC integrates with GitHub Actions”]** o token może poprosić krok zadania z uprawnieniem `id-token: write`. To samo miejsce cytuje 3.4.4.

## Liczby i fakty z repozytorium

| W tekście | Skąd |
|---|---|
| 3 zadania wariantu A | `baseline-ci.yml` w `pipeline-a-v1` |
| zadania, kolejność i uprawnienia wariantu B | `devsecops-ci.yml` i `attest.yml` w `pipeline-b-v2` |
| 10 wymaganych zadań | `infra/github/rulesets/variant-b.json` |
| reguły gałęzi różnią się listą zadań | porównanie `variant-a.json` i `variant-b.json` (`diff`) |
| 61 wyjątków: 38 dla infrastruktury i konfiguracji (25 Checkov, 13 Trivy config), 16 dla obrazu; pozostałe 7: 4 ZAP, 2 Semgrep, 1 Bandit | `.github/gate-exceptions.yaml` w `pipeline-b-v2` |
| 7 dni karencji Dependabota | `.github/dependabot.yml` w `pipeline-b-v2` |
| dozwolone akcje, wymóg pełnego SHA | `infra/github/settings.sh`, ADR-0043 |
| 1 przypadek poprawny i 3 niepoprawne w `verify` | `devsecops-ci.yml` w `pipeline-b-v2`, ADR-0050 |
