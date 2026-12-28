# Podrozdział 4.5: lista cytowań do sprawdzenia w źródle

Lista do zadania E12-05. Agent (Claude Code) napisał tekst 2026-12-28 (Claude Docs, rewizja 895). Strony dokumentacji AWS, GitHuba i Sigstore sprawdzono tego dnia w oryginale. Cytowania SSDF i SP 800-204D oparto na `docs/audyt.md`, gdzie brzmienie porównano z PDF 2026-12-06.

Znaczenie pola: `[ ]` autor nie potwierdził lektury tego fragmentu.

## Cytowania

- [ ] **4.5.2, [@AWS-CloudTrail-Validation]** plik skrótów co godzinę, SHA-256, wykrywanie zmiany i usunięcia; włączenie funkcji nie sprawdza plików.
- [ ] **4.5.2, [@AWS-CloudTrail-SignIn]** pola o MFA są prawdziwe tylko dla użytkownika IAM i roota. Strona nie wymienia AWS Builder ID. Zastosowanie do niego jest wnioskiem: zdarzenie właściciela ma typ `AssumedRole`, tak jak w przykładzie logowania federacyjnego.
- [ ] **4.5.3, [@GitHub-Actions-Settings]** limit 90 dni w repozytorium publicznym; rekordy przebiegów i kontrole objęte od 2026-10-01.
- [ ] **4.5.4, [@NIST-SP800-218, s. 7–8]** ślad audytowy i retencja (PO.3.3), ochrona informacji przed zmianą (PO.4.2). Źródło ma stan `opracowanie`.
- [ ] **4.5.4, [@NIST-SP800-204D, s. 11]** „Audit and monitoring” na liście ogólnych środków. Rozdział 3 jest poza częścią przeczytaną przez autora (rozdz. 4–6 i dodatek A).
- [ ] **4.5.4, [@NIST-SP800-204D, s. 17]** magazyn atestacji odporny na manipulację.
- [ ] **4.5.5, [@Sigstore-Rekor]** dziennik tylko do dopisywania.
- [ ] **4.5.5, [@AWS-CloudTrail-EventHistory]** zapis niezmienny, 90 dni.
- [ ] **4.5.5, [@GitHub-Security-Log]** zdarzenia `repository_ruleset.*`.

## Liczby i fakty z repozytorium

| W tekście | Skąd |
|---|---|
| walidacja 1 grudnia: 2 pliki skrótów, 4 pliki logów | ADR-0057, notatka E08-01 |
| cztery grupy logów instancji, 30 dni | `infra/terraform/work/cloudwatch.tf`, ADR-0058 |
| cztery alarmy, trzy przetestowane, reakcja po 1–3 min | ADR-0058, „Wyniki testów” (4 grudnia) |
| próg 5 odmów w 5 min, 3 odmowy przy `terraform apply` | ADR-0058, C6 |
| logowanie właściciela jako przyjęcie roli, `MFAUsed = No` | `experiment/data/pilot-e09-01/README.md` |
| droga od digestu do raportów | `docs/audyt.md`, sekcja 2 (przebieg 47345137697) |
| zakres archiwum przebiegu | ADR-0059, `experiment/scripts/archive_run.py` |
| tabela 4.7 | `docs/audyt.md`, sekcja 4; rulesety w `infra/github/rulesets/` |
| wartość sekretu w raporcie Bandita | `experiment/data/pilot-e09-01/README.md`, obserwacja 5 |
