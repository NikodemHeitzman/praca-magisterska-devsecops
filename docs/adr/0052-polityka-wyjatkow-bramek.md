# 0052. Polityka wyjątków bramek: właściciel i data wygaśnięcia, wspólny moduł walidacji

- **Status:** przyjęty
- **Data:** 2026-11-30
- **Decydujący:** autor pracy, po rekomendacjach agenta
- **Powiązane:** [0042](0042-projekt-potoku-wariantu-b.md) (D6, D13), [0043](0043-utwardzenie-workflowow.md) (zizmor, `CODEOWNERS`), [0044](0044-skanowanie-sekretow.md) (`.gitleaks.toml`), [0045](0045-sast-semgrep-i-bandit.md) (T8: wspólny plik wyjątków), [0046](0046-sca-pip-audit-i-dependabot.md) (Z7), [0047](0047-skanowanie-iac-checkov-trivy-hadolint.md), [0048](0048-skanowanie-obrazu-trivy.md), [0050](0050-atestacje-i-weryfikacja-przed-wdrozeniem.md) (B6: wyjątek zizmora), [0051](0051-dast-zap-baseline.md), [`docs/polityka-wyjatkow.md`](../polityka-wyjatkow.md), [`docs/projekt-potoku.md`](../projekt-potoku.md), zadanie E07-11, [dziennik 2026-11-30](../log/2026-11-30.md)

## Kontekst

D6 (ADR-0042) ustalił, że zgłoszenia czystej wersji obsługuje lista wyjątków w repozytorium, a ADR-0045 (T8) zrobił z niej jeden plik `.github/gate-exceptions.yaml` dla wszystkich bramek. Do 2026-11-30 trafiło na nią 45 wpisów z sześciu narzędzi (Checkov 15, Trivy image 16, Trivy config 7, ZAP 4, Semgrep 2, Bandit 1). Każdy wpis ma narzędzie, regułę, zakres, uzasadnienie i datę dodania.

Brakowało dwóch rzeczy, które OWASP DevSecOps Guideline wymienia przy bramkach: właściciela i daty wygaśnięcia (`docs/notes/owasp-devsecops.md`, p. 1.5). ADR-0046, 0047 i 0051 odesłały je do E07-11. Zadanie E07-11 wymaga polityki wyjątków w repozytorium i daty wygaśnięcia w każdym wyjątku. Katalog zadań podaje jako rezultat plik `security/exceptions.yaml`.

Stan kodu przed decyzją: pięć skryptów bramek (`sast_gate.py`, `sca_gate.py`, `iac_gate.py`, `image_gate.py`, `dast_gate.py`) miało po własnej kopii funkcji `load_exceptions` i listy pól. Poza wspólnym plikiem jest wyjątek zizmora w `.github/zizmor.yml` (z właścicielem i terminem przeglądu, B6) i przewidziany, ale pusty mechanizm `.gitleaks.toml` (ADR-0044).

## Czynniki decyzyjne

- zgodność z OWASP DevSecOps Guideline (uzasadnienie, właściciel, data) i SAMM `I-SB-3-A` (wyjątki zatwierdzane i logowane),
- stałość bramek w czasie serii (K5, TW2): wyjątek nie może wygasnąć ani pojawić się w trakcie pomiaru,
- fail closed: błędny albo przeterminowany wyjątek nie może po cichu przepuścić zgłoszenia,
- koszt zmiany w pięciu bramkach, rulesetach i dokumentacji,
- czytelność dla recenzenta: wszystkie sposoby wyciszenia narzędzia w jednym opisie.

## Rozważane opcje

| Pytanie | Rozważane opcje |
|---|---|
| W1. Ścieżka pliku | zostaje `.github/gate-exceptions.yaml`; przeniesienie do `security/exceptions.yaml` (jak w katalogu zadań) |
| W2. Wygasły wpis | przestaje działać (zgłoszenie wraca do bramki); bramka kończy się kodem 2; tylko ostrzeżenie |
| W3. Daty wygaśnięcia | jedna wspólna data po serii; daty według kategorii; data dla każdego wpisu osobno |
| W4. Właściciel | pole `owner` wymagane; bez pola, właściciel opisany w polityce |
| W5. Wspólna data | 2027-05-31; 2027-06-30; 2027-03-31 |
| W6. Zakres polityki | wszystkie mechanizmy wyjątków (także zizmor i Gitleaks); tylko `gate-exceptions.yaml` |
| W7. Opis procesu | osobny `docs/polityka-wyjatkow.md`; rozszerzenie D6 w `projekt-potoku.md`; nagłówek pliku YAML |
| W8. Walidacja | wspólny moduł bramek; poprawka w pięciu skryptach; osobny job walidacji |
| W9. Data wyjątku zizmora | zostaje 2027-01-31; wyrównanie do wspólnej daty |
| W10. Biswas2025 | odroczenie do 5.3; opracowanie agenta teraz; lektura autora |

## Decyzja

Opcje i rekomendacje przygotował agent. Autor wybrał opcje i wskazał powody z listy w wywiadzie z 2026-11-30. Poniżej są tylko powody autora. We wszystkich pytaniach autor wybrał rekomendację agenta.

| # | Decyzja | Powody autora |
|---|---|---|
| W1 | Plik zostaje w `.github/gate-exceptions.yaml`; rezultat katalogu (`security/exceptions.yaml`) jest odchyleniem zapisanym w notatce zadania | bez zmian w pięciu bramkach, ten sam przegląd co zmiana workflow (CICD-SEC-4), spójność z ADR-0045–0051 |
| W2 | Wygasły wpis przestaje działać: jeśli zgłoszenie nadal występuje, bramka je blokuje; wygasłe wpisy są wypisane jako ostrzeżenia i w Job Summary | fail closed, prosta semantyka („wyjątek do dnia X”), brak blokad bez związku ze zgłoszeniem, widoczne w Job Summary |
| W3 | Jedna wspólna data wygaśnięcia dla wszystkich wpisów czystej wersji, po końcu serii | seria bez zmian bramek (TW2, K5), przegląd po serii (nowy obraz bazowy i baza Trivy), prostota, wszystkie wpisy pochodzą z czystej wersji |
| W4 | Pole `owner` wymagane w każdym wpisie, wartość `author` | zgodne z Guideline, format przenośny do zespołu, mały koszt |
| W5 | `expires: 2027-05-31` | po każdej możliwej serii (seria wymaga AWS, konto wygasa 2027-05-10, ADR-0020), najkrótsze okno akceptacji ryzyka |
| W6 | Polityka obejmuje wszystkie mechanizmy wyjątków; w `zizmor.yml` i `.gitleaks.toml` te same informacje w komentarzu | jedno pełne miejsce opisu, te same pola wszędzie |
| W7 | Proces w osobnym [`docs/polityka-wyjatkow.md`](../polityka-wyjatkow.md); D6 odsyła do niego | spełnia kryterium zadania wprost, łatwo cytować w 4.3 i 5.3 |
| W8 | Wspólny moduł `.github/scripts/gate_exceptions.py` zamiast pięciu kopii, bez nowego joba | jedna logika, bez zmian rulesetów i wymaganych checków |
| W9 | Wyjątek zizmora zostaje z terminem przeglądu 2027-01-31 (decyzja B6 z E07-09 bez zmian) | rekomendacja agenta przyjęta: wpis obchodzi błąd narzędzia, a nie jest zgłoszeniem czystej wersji; `workflow-lint` nie zamarza z bramkami pomiaru |
| W10 | Biswas2025 odroczony do pisania 5.3; w polityce tylko `TODO` | rekomendacja agenta przyjęta |

**Decyzje agenta (implementacja):**

- moduł sprawdza cały plik, nie tylko wpisy danej bramki, więc błąd w dowolnym wpisie zatrzymuje każdą bramkę (kod 2),
- poza brakującymi polami moduł odrzuca nieznaną nazwę narzędzia, niepoprawną datę (także datę z godziną) i duplikat narzędzie + reguła + zakres,
- wpis obowiązuje do końca dnia `expires` włącznie, według daty UTC przebiegu,
- pola są normalizowane do tekstu, więc `rule: 10202` (ZAP) jest porównywane jak `"10202"`; `dast_gate.py` nie potrzebuje już własnej konwersji,
- data w cudzysłowie (`"2027-05-31"`) też jest przyjmowana,
- format pola `added` bez zmian (data i zadanie, tekst).

## Konsekwencje

- (+) Oba kryteria E07-11 spełnione: polityka w repozytorium, 45 z 45 wpisów ma `owner` i `expires`. Wyjątek zizmora ma właściciela i termin przeglądu od E07-09.
- (+) Test lokalny (2026-11-30, `python:3.14-slim` po digeście z workflow, PyYAML 6.0.3 z `.github/tools/image.txt`), 21 przypadków PASS:
  - prawdziwy plik: 45 aktywnych wpisów 2026-11-30 i 2027-05-31, 45 wygasłych 2027-06-01; reguły ZAP jako tekst,
  - odrzucone (kod 2): brak `expires`, `2027-13-01`, data z godziną, brak `owner`, pusty `owner`, nieznane narzędzie `trivy_image`, duplikat; przyjęta data w cudzysłowie,
  - `sast_gate.py` ze zgłoszeniem B108: obecny plik PASS (0); B108 wygasły 2026-11-29 FAIL (1) z ostrzeżeniem i wierszem w podsumowaniu; brak `owner` w jednym wpisie: kod 2; wygasłe wpisy innych narzędzi nie zmieniają wyniku SAST,
  - `dast_gate.py` z alertem 10202 na `/login`: obecny plik PASS, wszystkie wpisy wygasłe FAIL; `sca_gate.py` PASS; `iac_gate.py` i `image_gate.py` importują moduł.
- (+) Test znalazł błąd modułu przed CI: PyYAML zgłasza niemożliwą datę bez cudzysłowu (`2027-13-01`) jako `ValueError`, a nie `yaml.YAMLError`, więc bramka kończyła się tracebackiem z kodem 1 zamiast kodu 2. Moduł łapie teraz także `ValueError`.
- (+) Test w CI (2026-11-30):
  - PR #44 (`devsecops-ci` 46507992186, `df10cb1`): wszystkie checki zielone, w tym `sast`, `sca`, `iac`, `build` (skan obrazu) i `dast` na pliku z 45 wpisami z `owner` i `expires`, bez wygasłych wpisów,
  - szkic PR #45 (46508028983), wpis `bandit B108` z `expires: 2026-11-29`: `sast` FAIL z ostrzeżeniem `expired exception bandit B108 app/ticketing/config.py (expires 2026-11-29, owner author): not applied`, błędem `bandit B108 (MEDIUM/MEDIUM)` i wierszem „Expired exceptions, not applied (ADR-0052): 1” w Job Summary; pozostałe bramki zielone.
- (+) Wygasły wpis nie może po cichu przepuścić zgłoszenia, a literówka w nazwie narzędzia nie robi z wpisu martwej linii.
- (−) **Datę porównuje zegar runnera.** Ten sam commit może przejść 2027-05-31 i nie przejść 2027-06-01. Dla serii to bez znaczenia (W5), ale ponowne uruchomienie starego przebiegu po terminie da inny wynik bramki. Materiał do 5.3 (odtwarzalność).
- (−) Wygaśnięcie nie ostrzega z wyprzedzeniem, bramka mówi o wpisie dopiero po terminie.
- (−) Daty w `zizmor.yml` i w przyszłym `.gitleaks.toml` są tylko w komentarzu i nie są sprawdzane automatycznie.
- (−) Jeden właściciel i jeden zatwierdzający (projekt jednoosobowy). Wartość `owner` jest wszędzie ta sama, więc pole nie różnicuje wpisów, tylko spełnia format.
- (−) Data wygaśnięcia wpisu dodanego w serii według Z7 nie była ustalona. Rozstrzygnięcie z 2026-12-01 (E07-13, P9): 2027-05-31, jak dla wpisów czystej wersji (`docs/polityka-wyjatkow.md`, pkt 4).
- Dalej:
  - E07-12 (zbiorczy raport) może raportować wyjątki z `owner` i `expires`,
  - przy zamrożeniu wariantu B moduł `gate_exceptions.py` wchodzi do manifestu wersji razem z bramkami,
  - po serii przegląd całej listy (`docs/polityka-wyjatkow.md`, p. 3.6).

## Źródła

- [@OWASP-DevSecOps-Guideline], `2-3-5 Security Gates` (przez `docs/notes/owasp-devsecops.md`, p. 1.5).
- [@OWASP-SAMM-2.2], `I-SB-3-A`.
- [@Biswas2025]: TODO: zweryfikować po lekturze (W10).
- Dokumentacja techniczna, dostęp 2026-11-30: zachowanie `yaml.safe_load` dla dat sprawdzone w teście lokalnym (PyYAML 6.0.3), bez źródła zewnętrznego.
