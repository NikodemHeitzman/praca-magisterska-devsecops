# Podrozdział 4.1: lista cytowań do sprawdzenia w źródle

Lista do zadania E12-01. Agent (Claude Code) 2026-12-28 porównał cytowania z tekstem PDF książki [@Lubanovic2023] (egzemplarz autora, `pypdf`) i z tekstem [@OWASP-ASVS-5.0] w oficjalnym repozytorium (`OWASP/ASVS`, tag `v5.0.0_release`, commit `5cf9b03`).

Strony książki: PDF = dok. + 18.

Stan listy: tekst 4.1 po skróceniu (Claude Docs, rewizja 854, 2026-12-28).

Znaczenie pola: `[ ]` agent porównał z tekstem źródła, ale autor nie potwierdził lektury tego fragmentu.

## 4.1.3. Wybór frameworka

- [ ] **[@Lubanovic2023, s. 44]** PDF s. 62: FastAPI generuje specyfikację OpenAPI z kodu.
- [ ] **[@Lubanovic2023, s. 86, 88]** PDF s. 104 i 106: Django jest większe i bardziej złożone niż Flask i FastAPI, ma wbudowany ORM. Wniosek o obchodzeniu mechanizmów frameworka pochodzi z ADR-0061, nie z książki.
- [ ] **[@Lubanovic2023, s. 88]** PDF s. 106: Flask i FastAPI nie mają obsługi bazy danych w podstawowych pakietach.
- [ ] **[@Lubanovic2023, s. 83]** PDF s. 101: Flask daje podstawy, resztę uzupełniają pakiety zewnętrzne.

Usunięto z tekstu, bo rozdział 7 tego nie podaje: hashowanie haseł i ochronę przed CSRF w Django oraz brak OpenAPI i typowanych modeli we Flasku. Oba mechanizmy Django potwierdza jego dokumentacja (gałąź `stable/6.0.x`, `docs/topics/auth/passwords.txt` i `docs/howto/csrf.txt`), ale nie ma jej w rejestrze źródeł.

## 4.1.5. Wersja czysta i celowe podatności

- [ ] **[@OWASP-ASVS-5.0, v5.0.0-3.4.1]** L1: nagłówek `Strict-Transport-Security` we wszystkich odpowiedziach, okres co najmniej roku (od L2 także subdomeny). Aplikacja go nie ustawia.
- [ ] **[@OWASP-ASVS-5.0, v5.0.0-6.3.1]** L1: zabezpieczenia przed *credential stuffing* i *brute force* wdrożone zgodnie z dokumentacją bezpieczeństwa aplikacji. Aplikacja nie ogranicza prób logowania.
