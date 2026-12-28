# Podrozdział 3.1: lista cytowań do sprawdzenia w źródłach

Lista do zadania E11-01. Agent (Claude Code) 2026-12-19 porównał cytowania SSDF z tekstem `NIST.SP.800-218.pdf` (pdftotext). Źródło ma stan `zweryfikowane: opracowanie`, więc zdania ze stroną autor sprawdza w oryginale (zasada 3 w `Zrodla/_Rdzen.md`). Opracowanie: [`nist-ssdf-pytania.md`](nist-ssdf-pytania.md).

Stan listy: tekst 3.1 po skróceniu (Claude Docs, rewizja 540, 2026-12-19). Strony: PDF = dok. + 9.

Znaczenie pola: `[x]` sprawdzone na zrzucie strony od autora (2026-12-19). Uwagi `TODO` o stronach usunięto z tekstu. Została tylko uwaga o statusie SSDF 1.2, do sprawdzenia przed złożeniem pracy.

**Skrócenie 2026-12-19:** autor przyjął 13 sugestii skracających 3.1. Cytowania usuniętych fragmentów skreślono z listy, a materiał jest w [`e11-01-mapowanie-ssdf.md`](e11-01-mapowanie-ssdf.md).

## 3.1.1. Geneza i cel

- [x] **[@NIST-SP800-218, dod. A, s. 24]** PDF s. 33: data EO 14028, polecenie dla NIST z sekcji 4, tabela 2 dla sekcji 4e.
- [x] **[@NIST-SP800-218, s. 27]** PDF s. 36: PO.5 i PS.3.2 dodano w projekcie z września 2021 r., czyli po EO 14028.
- [x] **[@NIST-SP800-218, rozdz. 1, s. 1]** PDF s. 10: brak nowych praktyk, trzy cele, pojęcie podatności, *shift left* i koszt.
- Status SSDF 1.2 sprawdzony 2026-12-19 na csrc.nist.gov: SP 800-218 Rev. 1 to nadal Initial Public Draft z 2025-12-17, a strony wersji ostatecznej nie ma (404).

## 3.1.2. Struktura

- [x] **[@NIST-SP800-218, rozdz. 2, s. 4]** PDF s. 13: nazwy i cele grup, budowa praktyki, kolejność bez znaczenia, przykłady nieobowiązkowe.
- [x] **[@NIST-SP800-218, s. 7, przypis 6]** PDF s. 16: definicja artefaktu. Przykład raportu skanera nie pochodzi ze źródła.
- Liczby 19 praktyk i 42 zadania: tabela 1 zawiera 20 identyfikatorów praktyk i 47 zadań. Wycofane to PW.3 oraz PW.3.1, PW.3.2, PW.4.3, PW.4.5 i PW.5.2.

## 3.1.3. Zadania istotne dla potoku

- [x] **[@NIST-SP800-218, tab. 1, s. 7–16]** PDF s. 16, 18–19 i 22–25: treść zadań z tabeli 3.1 (po skróceniu 8 wierszy).
- Wybór 20 zadań: kolumna SSDF w [`projekt-potoku.md`](../projekt-potoku.md), sekcja 3. To te same zadania, których oceny autor przejrzał 2026-11-20 (sekcja 7.2).
- Gwiazdki w tabeli 3.1 odpowiadają decyzji D10.

## 3.1.4. Relacja do SP 800-204D i wnioski dla pracy

- [x] **[@NIST-SP800-218, rozdz. 1, s. 2–3]** PDF s. 11–12: włączenie do istniejącego procesu i łańcucha narzędzi, automatyzacja jako czynnik wyboru.
- [x] **[@NIST-SP800-218, tab. 1, s. 13–14 i 16]** PDF s. 22–23 i 25: PW.4.4, PW.7.2, RV.1.2 (przykład 1).
- [x] **[@NIST-SP800-204D, dod. B, s. 32]** PDF s. 41: pominięcie PW.1–PW.4, PW.7 i RV.1–RV.3. Zrzut z wersji ostatecznej (luty 2024). Po porównaniu dopisano w tekście „i ponownym użyciem oprogramowania”, bo NIST podaje też ten powód.
- **[@NIST-SP800-204D, dod. A]**: SAST, DAST i SCA przy PO.4 i PW.8. Także według notatek; autor czytał dodatek A (potwierdzenie z 2026-11-16).
- [x] **[@NIST-SP800-218, rozdz. 1, s. 1–3]** PDF s. 10–12: brak listy kontrolnej, czynniki wyboru, podział odpowiedzialności w chmurze. Po porównaniu złagodzono w tekście „dzieli się” do „może być podzielona” (NIST: „may be distributed”).
- [x] **[@NIST-SP800-218, tab. 1, s. 9]** PDF s. 18: PS.1.1, przykład 4.
- Rola SSDF jako kolumny mapowania: [`metodyka.md`](../metodyka.md), p. 1.5.
