# Polityka wyjątków bramek wariantu B

Dokument opisuje, jak w wariancie B potoku (`devsecops-ci.yml`) akceptuje się znalezisko skanera bez poprawiania kodu: kto o tym decyduje, gdzie jest to zapisane, jak długo obowiązuje i co sprawdza potok. Zasady wynikają z D6 i D13 w [`projekt-potoku.md`](projekt-potoku.md) oraz z [ADR-0052](adr/0052-polityka-wyjatkow-bramek.md) (zadanie E07-11).

## 1. Zakres

Wyjątek to każde miejsce, w którym zgłoszenie narzędzia nie zatrzymuje potoku, choć przekracza próg. W repozytorium są trzy takie mechanizmy:

| Mechanizm | Narzędzia | Sprawdzanie formatu i daty | Stan (2026-12-01) |
|---|---|---|---|
| [`.github/gate-exceptions.yaml`](../.github/gate-exceptions.yaml) | Semgrep, Bandit, pip-audit, Checkov, Trivy config, hadolint, Trivy image, ZAP (bramki `sast`, `sca`, `iac`, skan obrazu w `build`, `dast`) | automatyczne, w każdej bramce (`gate_exceptions.py`) | 61 wpisów (45 w `pipeline-b-v1`; 12 dla CloudTrail z E08-01, ADR-0057; E08-02: 8 nowych dla CloudWatch i 4 usunięte, ADR-0058) |
| [`.github/zizmor.yml`](../.github/zizmor.yml) | zizmor (job `workflow-lint`, ADR-0043) | ręczne, przegląd | 1 wpis |
| `.gitleaks.toml` | Gitleaks (job `secrets`, ADR-0044) | ręczne, przegląd | brak pliku, brak wpisów |

Wyciszenia w kodzie nie są wyjątkami, bo potok je ignoruje albo blokuje (D13): Bandit działa z `--ignore-nosec`, Semgrep z `--disable-nosem`, hadolint z `--disable-ignore-pragma`, a `#checkov:skip`, komentarz `trivy:ignore` i plik konfiguracyjny skanera (`.trivyignore`, `.checkov.yaml` i podobne) blokują bramkę `iac` (ADR-0047, I3 i I4). Jedyną drogą do wyjątku jest więc wpis w jednym z plików z tabeli.

## 2. Wpis

Każdy wyjątek, niezależnie od mechanizmu, ma te same informacje (ADR-0052, W6):

| Pole | Znaczenie |
|---|---|
| `tool` | narzędzie, nazwa używana przez bramkę |
| `rule` | identyfikator reguły z raportu narzędzia (dla pip-audit także alias CVE/GHSA/PYSEC; dla ZAP `alertRef`) |
| `path` | zakres: plik w repozytorium, pakiet źródłowy obrazu (`debian/glibc`) albo ścieżka URL (`/docs`) |
| `reason` | dlaczego ryzyko jest akceptowane, z datą zatwierdzenia przez właściciela („Approved by the author RRRR-MM-DD”) |
| `added` | data dodania i zadanie (np. `2026-11-24 E07-04`) |
| `owner` | kto zaakceptował ryzyko i przegląda wpis; w tym projekcie `author`, autor pracy (W4) |
| `expires` | ostatni dzień obowiązywania (UTC, `RRRR-MM-DD`) |

Wyjątek dopasowuje narzędzie, regułę i zakres, a nie numer linii, więc przetrwa niezwiązane zmiany pliku. Ukrywa przy tym także nowe zgłoszenie tej samej reguły w tym samym pliku. Żadna pozycja katalogu nie oczekuje tych reguł w tych plikach (`experiment/ground-truth.yaml`).

W `zizmor.yml` i `.gitleaks.toml` format jest natywny dla narzędzia, więc uzasadnienie, właściciel i data są w komentarzu przy wpisie.

## 3. Proces

1. **Dodanie.** Wyjątek trafia do repozytorium tylko przez pull request, tym samym przeglądem co zmiana workflow (`.github/` w `CODEOWNERS`; CICD-SEC-4). Wynika z decyzji zapisanej wcześniej (ADR albo dziennik), a nie z chęci przejścia bramki (D6). Właściciel zatwierdza uzasadnienie, a data zatwierdzenia trafia do `reason`. Ślad audytowy to historia gita i PR.
2. **Wyjątki czystej wersji.** Przed serią eksperymentu wszystkie bramki działają na czystej wersji aplikacji, a każde zgłoszenie ponad progiem jest poprawiane albo trafia na listę z uzasadnieniem (D6). Wszystkie te wpisy mają wspólną datę wygaśnięcia **2027-05-31** (W3, W5). Seria na `main` wymaga konta AWS, które wygasa 2027-05-10 (ADR-0020), więc data wypada po każdej możliwej serii i żaden wpis nie wygasa w jej trakcie.
3. **Zamrożenie.** Lista zamarza razem z progami i wersjami narzędzi (K5, `experiment/versions/variant-b.yaml`). W czasie serii nowych wyjątków nie ma, bo wyjątek dodany po obejrzeniu wyników byłby zmianą bramki (TW2).
4. **Odchylenie w serii (Z7, ADR-0046).** Bazy OSV, z której korzysta pip-audit, nie da się zamrozić. Jeśli w czasie serii pojawi się nowa podatność w zależności czystej wersji, dostaje wpis z datą i uzasadnieniem, a w dzienniku badawczym zapisuje się odchylenie; seria trwa. Taki wpis dostaje tę samą datę wygaśnięcia co wpisy czystej wersji, **2027-05-31** (decyzja autora z 2026-12-01, E07-13, P9): nie wygaśnie w trakcie serii, cała lista ma jeden przegląd po serii, zasada jest ta sama co w W3 i W5, a przy odchyleniu nie trzeba wyliczać daty. Baza Trivy jest przypięta po digeście (ADR-0048, M3), więc ten przypadek nie dotyczy skanu obrazu.
5. **Wygaśnięcie.** Wpis obowiązuje do końca dnia `expires` włącznie. Od następnego dnia bramka go nie stosuje: jeśli zgłoszenie nadal występuje, blokuje jak każde inne (W2). Bramka wypisuje wygasłe wpisy jako ostrzeżenia i w podsumowaniu joba (Job Summary), także wtedy, gdy zgłoszenia już nie ma.
6. **Przegląd.** Po serii przegląd obejmuje całą listę naraz, razem z nowym digestem obrazu bazowego i bazy Trivy (E07-07): wpis jest usuwany, gdy zgłoszenie zniknęło albo zostało poprawione, albo przedłużany z nowym uzasadnieniem i nową datą. Wpisy, które w danym przebiegu niczego nie ukryły, bramki zgłaszają jako `unused exception`.

## 4. Co sprawdza potok

Moduł [`.github/scripts/gate_exceptions.py`](../.github/scripts/gate_exceptions.py) czyta `gate-exceptions.yaml` dla wszystkich pięciu bramek (W8). Sprawdza cały plik, nie tylko wpisy danej bramki, więc każda bramka kończy się kodem 2 (dane wejściowe nie nadają się do użycia, fail closed), gdy:

- brakuje któregoś pola albo jest puste,
- `tool` nie jest jedną z ośmiu nazw (literówka zrobiłaby wpis martwym bez śladu),
- `expires` nie jest datą kalendarzową (np. `2027-13-01` albo data z godziną),
- dwa wpisy mają to samo narzędzie, regułę i zakres.

Datę porównuje z bieżącą datą UTC przebiegu. Pełne raporty narzędzi zostają w artefaktach bez zmian, a wyjątek działa tylko w kroku bramki (M1).

## 5. Ograniczenia

- **Jedna osoba zatwierdza i jest właścicielem.** Projekt ma jednego autora, więc zatwierdzenie nie przechodzi przez drugą osobę (`docs/metodyka.md`, p. 1.5). `CODEOWNERS` zostawia tylko ślad odpowiedzialności (ADR-0043, H5).
- **Plik jest w repozytorium, które bramki chronią.** PR może zmienić listę wyjątków razem z kodem. Zmiana jest widoczna w diffie, ale nie wymaga osobnej zgody (ryzyko resztkowe, `docs/projekt-potoku.md`, 4.6).
- **Daty w `zizmor.yml` i `.gitleaks.toml` nie są sprawdzane automatycznie.** Wyjątek zizmora ma własny termin przeglądu (najpóźniej 2027-01-31, E07-09, B6), wcześniejszy niż wspólna data, bo jest obejściem błędu narzędzia, a nie zgłoszeniem czystej wersji. `workflow-lint` nie zamarza z bramkami pomiaru (W9).
- **Wygaśnięcie nie ma ostrzeżenia z wyprzedzeniem.** Bramka mówi o wpisie dopiero po terminie.

## 6. Podstawa

- OWASP DevSecOps Guideline, `2-3-5 Security Gates`: wyjątek ma uzasadnienie, właściciela i datę wygaśnięcia [@OWASP-DevSecOps-Guideline] (`docs/notes/owasp-devsecops.md`, p. 1.5).
- OWASP SAMM 2.2, `I-SB-3-A`: wyjątki od kryteriów bramki zatwierdzane i logowane z uzasadnieniem [@OWASP-SAMM-2.2].
- Automatyzacja zarządzania wyjątkami podatności w potoku [@Biswas2025]: TODO: zweryfikować po lekturze (W10, do 5.3).
