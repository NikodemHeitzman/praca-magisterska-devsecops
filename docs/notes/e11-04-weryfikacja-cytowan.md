# Podrozdział 3.4: lista cytowań do sprawdzenia w źródle

Lista do zadania E11-04. Agent (Claude Code) 2026-12-20 porównał cytowania z tekstem źródeł. Plików źródłowych nie zapisano w repozytorium.

Stan listy: 3.4 po przyjęciu dziewięciu skrótów (Claude Docs, rewizja 736, 2026-12-20). Autor potwierdził lekturę miejsc oznaczonych w tekście jako TODO, a oznaczenia usunięto. Pozycje z `[ ]` to tezy ogólne, które autor zna z opracowania (`docs/notes/slsa-pytania.md`), albo miejsca sprawdzone tylko przez agenta.

Znaczenie pola: `[ ]` agent porównał cytowanie ze źródłem, a autor jeszcze nie potwierdził lektury. `[x]` autor potwierdził lekturę.

## Wersje źródeł

| Klucz | Wersja | Uwagi |
|---|---|---|
| `SLSA-1.2` | gałąź `releases/v1.2`, commit `ae7fc76` (2026-04-14) | ten sam commit co przy E02-05; 2026-12-20 slsa.dev/spec/ nadal prowadzi do v1.2 ze statusem „Approved” |
| `GitHub-Artifact-Attestations` | `github/docs`, gałąź `main`, 2026-12-20 | strona bez daty wydania |
| `GitHub-OIDC` | `github/docs`, gałąź `main`, 2026-12-20 | strona bez daty wydania |

Specyfikacja SLSA nie ma numerów stron. Miejsca to nazwa strony pod https://slsa.dev/spec/v1.2/ i nazwa sekcji.

## 3.4.1. Cel i zakres specyfikacji

- [ ] **[about]** „What is SLSA?”: wytyczne wdrażane stopniowo. „Why SLSA is needed”: analiza kodu konieczna, ale niewystarczająca.
- [ ] **[faq]** „Is SLSA the same as TACOS?”: SLSA jest częścią OpenSSF.
- [ ] **[tracks, build-track-basics, source-requirements]** dwie ścieżki, Build L0–L3 i Source L1–L4.
- „Poziom SLSA nie mierzy dojrzałości organizacji”: ocena agenta, nie cytat.

## 3.4.2. Poziomy ścieżki Build

- [x] **[build-track-basics]** tabela na początku i pola „Summary”, „Requirements” poziomów L1–L3: zagrożenia, koszt fałszerstwa, sprawdzenie autentyczności przez odbiorcę od L2.
- [x] **[build-requirements]** tabele „Provenance generation” i „Isolation strength”: wymagania w tabeli 3.4.
- [ ] **[build-requirements]** tabela „Build levels”: podział wymagań na producenta i platformę.
- [ ] **[build-requirements, „Security Best Practices”]** wymaganie ogólne, dokładna definicja bezpiecznej platformy poza zakresem specyfikacji.
- Uproszczenie w tabeli 3.4: na L2 podpis ma moc SHOULD, a przypis w `build-track-basics` dopuszcza inne sposoby potwierdzenia autentyczności. Tabela pisze „podpisuje”, tak jak tabela specyfikacji.
- Tabela 3.4 pomija zakaz usług zdalnego wpływu na budowanie (L3).

## 3.4.3. Dane o pochodzeniu i ich weryfikacja

- [x] **[build-requirements, „Provenance generation”]** zalecany format SLSA Provenance, inny format z równoważnymi informacjami.
- [ ] **[build-provenance, „Model”]** pola predykatu; parametry zewnętrzne niezaufane i sprawdzane dalej.
- [x] **[verifying-artifacts]** „How to verify”, kroki 1 i 2. Krok 3 (zależności) jest opcjonalny i tekst go pomija.
- [ ] **[verifying-artifacts, „Architecture options”]** rejestr pakietów, odbiorca albo monitor.
- [ ] **[faq]** „How does SLSA and SLSA Provenance relate to SBOM?”.

## 3.4.4. Poziomy SLSA w GitHub Actions

- [x] **[build-requirements, „Isolation strength”]** GitHub Actions jako przykład platformy hostowanej.
- [x] **[GitHub-Artifact-Attestations, „SLSA levels for artifact attestations”]** same atestacje dają L2, budowanie w reusable workflow może dać L3.
- [ ] **[GitHub-OIDC, „How OIDC integrates with GitHub Actions”]** token może pobrać krok albo akcja w zadaniu.
- [ ] **[terminology, „Build model”]** płaszczyzna sterowania poza kontrolą najemcy.
- „Wymagania wobec platformy w 1.0 i 1.2 są takie same”: porównanie powtórzone 2026-12-20 na sekcji „Build Platform” (`spec/requirements.md` z `releases/v1.0` i `spec/build-requirements.md` z `releases/v1.2`). 32 fragmenty z MUST, SHOULD, MAY lub RECOMMENDED, bez różnic.
- „Budowanie i podpis trzeba rozdzielić na osobne zadania”: analiza agenta (`docs/notes/slsa.md`, 3.3), nie cytat.

### Poprawiony opis L3 w dokumentach projektu

GitHub opisuje L3 dla układu, w którym reusable workflow **buduje** artefakt i wystawia atestację („have your build take place in a reusable workflow”; tak samo strona „Using artifact attestations and reusable workflows to achieve SLSA v1 Build Level 3”). W wariancie B obraz powstaje w jobie `build` pliku `devsecops-ci.yml`, a `attest.yml` zawiera tylko atestację. Sformułowanie „L3 spełniony według interpretacji GitHuba” było więc za mocne.

Na polecenie autora (2026-12-20) poprawiono:

- `docs/ocena-slsa.md`: podstawa L3 i nowe zastrzeżenie Z6,
- `docs/notes/slsa.md`: sekcje 3.3 i 4,
- `experiment/scripts/analyze_compliance.py` i wygenerowany z niego `experiment/analysis/compliance/compliance.md`: jedno zdanie,
- ADR-0050: datowane sprostowanie, treść decyzji bez zmian.

Wpisy w dzienniku z wcześniejszych dni zostają bez zmian. Wynik się nie zmienił: M8(B) = L2 z zastrzeżeniem, H3b potwierdzona. Tekst 3.4.4 opisuje różnicę tak samo.

## 3.4.5. Rola w pracy i ograniczenia

- [x] **[about, „What SLSA doesn't cover”]** jakość kodu, zaufanie do producenta, zależności przechodnie.
- [x] **[verifying-artifacts, „Step 1: Check SLSA Build level”]** akapit „IMPORTANT”: L3 nie obejmuje przejęcia samej platformy.
- [ ] **[about]** SolarWinds jako uzasadnienie.
- [x] **[Incydent-SolarWinds]** przejęcie systemu budowania: formularz 8-K, „Item 8.01”, akapit 2 (autor przeczytał 2026-12-21). Ten sam akapit potwierdza wiersz SolarWinds w tabeli incydentów w 2.2.

## Odesłania do podrozdziałów, których jeszcze nie ma

- 3.5: model odniesienia łączący cztery ramy (E11-05).
- Rozdział 5: ocena poziomu L3 z zastrzeżeniami i wymaganie ogólnych dobrych praktyk (E13).
