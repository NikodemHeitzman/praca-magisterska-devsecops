# 0061. Framework aplikacji badawczej: FastAPI

- **Status:** przyjęty (autor, 2026-12-08)
- **Data:** 2026-12-08 (spisany po fakcie; sam wybór zapadł przed E04-01, dokładna data: TODO: zweryfikować)
- **Decydujący:** autor pracy
- **Powiązane:** [0005](0005-baza-danych-postgresql.md), [0007](0007-wersja-pythona-aplikacji.md), [0008](0008-menedzer-zaleznosci-uv.md), [0045](0045-sast-semgrep-i-bandit.md), [0046](0046-sca-pip-audit-i-dependabot.md), [0051](0051-dast-zap-baseline.md), zadania E04-01, E04-02, E04-06, [`docs/app-spec.md`](../app-spec.md), [`docs/metodyka.md`](../metodyka.md) (zakres), [`docs/notes/ksiazki.md`](../notes/ksiazki.md) (p. 2.5), [`docs/notes/app-4.1.md`](../notes/app-4.1.md)

## Kontekst

Praca bada potok DevSecOps, a nie aplikację, ale potok potrzebuje celu: małej, realistycznej aplikacji webowej, w którą da się wprowadzić katalog 20 podatności referencyjnych (`experiment/ground-truth.yaml`). Zakres pracy od początku zakładał jedną aplikację webową w kontenerze, wdrażaną do AWS (`docs/metodyka.md`, p. 1). Wybór frameworka wpływa na to, jakie skanery da się użyć w potoku, jakie pozycje katalogu mają w aplikacji naturalne miejsce i ile pracy kosztuje sama aplikacja. Decyzja zapadła wcześnie i była zapisana tylko jako zakres. Mapa książek (E02-09) przewidywała osobny ADR, który ten dokument uzupełnia.

## Czynniki decyzyjne

- dostępność darmowych skanerów SAST i SCA dla języka (warianty potoku, `docs/narzedzia.md`),
- koszt napisania i opisania aplikacji w projekcie jednoosobowym,
- czy framework domyślnie chroni przed pozycjami katalogu (wtedy łatka musiałaby wyłączać mechanizm frameworka, a nie wprowadzać typowy błąd programisty),
- dokumentacja API dostępna bez dodatkowej pracy.

## Rozważane opcje

1. FastAPI (Python)
2. Flask (Python)
3. Django (Python)

Inne języki nie były rozważane osobno: wybór Pythona wynika z pierwszego czynnika.

## Decyzja

Wybrano **FastAPI**. Powody autora:

- **Python i skanery.** Dla Pythona są dojrzałe, darmowe skanery, które potok wykorzystuje: Bandit i Semgrep (SAST, [ADR-0045](0045-sast-semgrep-i-bandit.md)) oraz pip-audit z bazą OSV (SCA, [ADR-0046](0046-sca-pip-audit-i-dependabot.md)). Stos aplikacji pasuje więc do potoku bez narzędzi komercyjnych.
- **Automatyczna dokumentacja OpenAPI.** FastAPI generuje specyfikację `/openapi.json` i strony `/docs` (Swagger UI) z samego kodu tras. Dokumentacja API powstaje bez dodatkowej pracy i zawsze zgadza się z kodem.
- **Lekkość wobec Django.** FastAPI to mały framework bez wbudowanego ORM, panelu administracyjnego i ochrony CSRF. Aplikację składa się z wybranych bibliotek (SQLAlchemy, Alembic, argon2-cffi, PyJWT). Django domyślnie chroniłoby przed częścią pozycji katalogu (np. ORM zamiast surowego SQL, gotowe hashowanie haseł), więc łatki musiałyby wyłączać mechanizmy frameworka, co jest mniej typowe niż błąd w kodzie pisanym samodzielnie. Flask jest równie lekki, ale według autora mniej nowoczesny (bez typowanych modeli wejścia i bez wbudowanego OpenAPI). Porównanie frameworków: [@Lubanovic2023], rozdz. 7, s. 83–92 (TODO: zweryfikować po lekturze; źródło ma `zweryfikowane: nie`).

| Czynnik | FastAPI | Flask | Django |
|---|---|---|---|
| Skanery SAST/SCA dla Pythona | tak | tak | tak |
| Dokumentacja OpenAPI z kodu | wbudowana | rozszerzenie | rozszerzenie (np. DRF) |
| Domyślna ochrona przed pozycjami katalogu | brak (biblioteki dobiera autor) | brak | ORM, hashowanie haseł, CSRF |
| Rozmiar frameworka do opisania w pracy | mały | mały | duży |

Opcje w tabeli opisano według wiedzy autora i agenta na dzień zapisu; porównanie w tekście pracy oprzeć na [@Lubanovic2023] (TODO: zweryfikować).

## Konsekwencje

- (+) Wszystkie pozycje katalogu w grupie „kod” mają w aplikacji naturalną postać błędu programisty: zapytanie składane f-stringiem (GT-01), `hashlib.md5` (GT-03), `eval()` (GT-04), ścieżka bez normalizacji (GT-05), brak zależności `require_admin` (GT-19), pole `role` w modelu Pydantic (GT-20).
- (+) Wstrzykiwanie zależności (`Depends`) skupia kontrolę dostępu w funkcjach `get_current_user` i `require_admin`, więc łatki autoryzacji (GT-18, GT-19) są małe i czytelne.
- (−) Strona `/docs` jest publiczna i dała w czystej wersji trzy alerty ZAP o ryzyku `Medium` (`10055-5`, `10055-13`, `90003`: CSP i zasoby Swagger UI z CDN). Wymagały wyjątków bramki DAST, bo zmiana czystej wersji przed serią nie była dopuszczalna ([ADR-0051](0051-dast-zap-baseline.md), DA1).
- (−) Reguły z rejestru Semgrep i Bandita nie obejmują trybu debug FastAPI (GT-14) ani log injection (GT-06), dlatego wariant B ma reguły własne Semgrep (`docs/metodyka.md`, H1 z regułami własnymi i bez nich; `docs/narzedzia.md`, p. 4).
- (−) Część mechanizmów, które Django daje od razu (CSRF, ograniczanie prób logowania), jest poza zakresem aplikacji. Zgłoszenia narzędzi z tego tytułu liczymy jako spoza katalogu (`docs/app-spec.md`, p. 9).
- Specyfikacja OpenAPI pozwoliłaby na skan API w ZAP, ale ADR-0051 (DA3) go odrzucił: potok używa trybu baseline zamrożonego w `PROTOCOL.md`.
- Wynik eksperymentu dotyczy jednego stosu (FastAPI, Docker, AWS, GitHub Actions). Jest to zagrożenie trafności zewnętrznej TZ1 (`docs/metodyka.md`).

## Źródła

- [@Lubanovic2023], rozdz. 3 i 7 (TODO: zweryfikować po lekturze).
- Materiał wewnętrzny: `docs/app-spec.md`, ADR-0045, ADR-0046, ADR-0051, `docs/metodyka.md`.
