# Aplikacja badawcza: materiał do podrozdziału 4.1

Zadanie E04-06. Notatka zbiera w jednym miejscu opis aplikacji badawczej dla podrozdziału 4.1 pracy. Szczegóły są w [`docs/app-spec.md`](../app-spec.md) (specyfikacja), [`experiment/ground-truth.yaml`](../../experiment/ground-truth.yaml) (katalog) i w ADR-ach podanych przy punktach. Stan: tag `exp-clean-v1` (2026-12-08).

## 1. Cel i domena

Aplikacja nie jest celem pracy. Jest obiektem, na którym potok DevSecOps jest testowany: ma być mała, ale realistyczna, i mieścić w naturalny sposób wszystkie 20 pozycji katalogu podatności referencyjnych.

Domena to **system zgłoszeń (ticketów) zespołu** z rolami `user` i `admin`. Użytkownik zakłada zgłoszenia, widzi i zmienia tylko własne oraz dodaje do nich załączniki. Administrator widzi wszystkie zgłoszenia i zarządza rolami. Domena daje miejsca na typowe błędy aplikacji webowych: wyszukiwanie (wstrzyknięcie SQL), pobieranie załącznika (path traversal), zasób z właścicielem (IDOR), funkcję administracyjną (brak autoryzacji) i edycję profilu (mass assignment). Odrzucone domeny: notatki zespołu i biblioteka dokumentów (`docs/app-spec.md`, p. 1).

## 2. Komponenty

```mermaid
flowchart LR
  subgraph klient[Klient]
    B[Przeglądarka / klient API / ZAP]
  end

  subgraph app[Kontener app: FastAPI + Uvicorn]
    MW[Middleware: CORS, nagłówki bezpieczeństwa]
    R[Routery: auth, users, tickets, attachments, admin, pages, health]
    SEC[security.py: Argon2id, JWT HS256, get_current_user, require_admin]
    ORM[SQLAlchemy 2: modele users, tickets, attachments]
    ST[storage.py: boto3]
    TPL[Szablony Jinja2: /, /login]
    CACHE[(Katalog podręczny załączników)]
  end

  DB[(PostgreSQL 18: kontener db)]
  S3[(S3: kubełek załączników)]
  MOTO[(moto: atrapa S3, tylko lokalnie i w CI)]
  MIG[migrate: Alembic]
  SEED[seed: konta alice, bob, admin]

  B -->|HTTP, Bearer JWT| MW --> R
  R --> SEC
  R --> ORM --> DB
  R --> TPL
  R --> ST
  ST --> CACHE
  ST -->|AWS: rola IAM instancji| S3
  ST -.->|lokalnie i w CI: S3_ENDPOINT_URL| MOTO
  MIG --> DB
  SEED --> DB
  SEED --> ST
```

Uruchomienie. Ten sam Docker Compose działa lokalnie, w CI (skan DAST) i w AWS ([ADR-0023](../adr/0023-uruchamianie-stosu-docker-compose.md), [ADR-0024](../adr/0024-architektura-aws-ec2-docker-compose.md)):

| Usługa | Lokalnie i w CI (`compose.yaml`) | AWS (`compose.yaml` + `compose.aws.yaml`) |
|---|---|---|
| `app` | obraz budowany z `app/Dockerfile`, port `127.0.0.1:8000` | obraz z GHCR przypięty digestem, port 80 hosta |
| `migrate`, `seed` | jednorazowe kontenery z tego samego obrazu | jak lokalnie |
| `db` | `postgres:18-alpine` po digeście, port tylko na `127.0.0.1` | ten sam obraz, port niepublikowany |
| S3 | atrapa `moto` ([ADR-0009](../adr/0009-lokalna-usluga-s3-moto.md)) | prawdziwy kubełek przez rolę IAM, bez kluczy ([ADR-0006](../adr/0006-przechowywanie-zalacznikow-s3.md)) |

W AWS stos działa na jednej instancji EC2 `t3.small` w podsieci publicznej własnego VPC, z dostępem przez SSM, bez SSH i bez HTTPS (ADR-0024). Aplikacja i baza to osobne kontenery, czyli rozdzielenie komponentów uruchomieniowych, a nie architektura mikroserwisowa ([ADR-0002](../adr/0002-konteneryzacja-docker.md)).

Stos (szczegóły: [ADR-0007](../adr/0007-wersja-pythona-aplikacji.md), [ADR-0008](../adr/0008-menedzer-zaleznosci-uv.md), [ADR-0010](../adr/0010-biblioteka-argon2.md), [ADR-0014](../adr/0014-linting-i-formatowanie-ruff.md)):

- Python 3.14, obraz `python:3.14-slim` przypięty digestem, kontener jako użytkownik nieuprzywilejowany ([ADR-0022](../adr/0022-obraz-kontenera-aplikacji.md)),
- FastAPI, SQLAlchemy 2, Alembic, psycopg 3, Jinja2, PyJWT, argon2-cffi, boto3, pydantic-settings,
- zależności zablokowane w `uv.lock` i eksportowane do `requirements.txt` dla pip-audit; wpisane jawnie, bez `fastapi[standard]`, które wymaga `jinja2>=3.1.5` i zablokowałoby łatkę GT-07,
- konfiguracja tylko ze zmiennych środowiskowych (`docs/app-spec.md`, p. 7), sekrety lokalnie w `.env`, w AWS generowane na instancji,
- testy: pytest z `TestClient` na PostgreSQL budowanym migracjami, S3 przez moto w procesie ([ADR-0011](../adr/0011-baza-danych-testow-postgresql.md), [ADR-0012](../adr/0012-s3-w-testach-moto-w-procesie.md)); 61 testów w `exp-clean-v1`, pokrycie 97,85% zmierzone w E04-03 (przy 59 testach),
- lint i format: ruff bez reguł bezpieczeństwa (ADR-0014).

## 3. Endpointy

Pełna lista z opisami: `docs/app-spec.md`, p. 4. API zwraca JSON pod `/api`, uwierzytelnia tokenem JWT w nagłówku `Authorization: Bearer`, bez ciasteczek sesyjnych.

| Grupa | Trasy | Dostęp | Pozycje katalogu |
|---|---|---|---|
| Uwierzytelnianie i profil | `POST /api/auth/register`, `POST /api/auth/login`, `GET` i `PATCH /api/users/me` | publiczny / zalogowany | GT-02, GT-03, GT-06, GT-20 |
| Zgłoszenia | `POST`, `GET /api/tickets`, `GET /api/tickets/search`, `GET`, `PATCH`, `DELETE /api/tickets/{id}`, `POST /api/tickets/{id}/status` | właściciel albo `admin` | GT-01, GT-04, GT-14, GT-18 |
| Załączniki | `POST`, `GET /api/tickets/{id}/attachments`, `GET …/attachments/{filename:path}` | właściciel albo `admin` | GT-05 |
| Administracja | `GET /api/admin/users`, `PATCH /api/admin/users/{id}/role` | `admin` | GT-19 |
| Strony HTML i systemowe | `GET /`, `GET /login` (Jinja2), `/health`, `/version`, `/docs`, `/openapi.json` | publiczny | GT-07, GT-13 |

Razem 22 trasy w pięciu grupach (bez generowanego przez FastAPI `/redoc` i plików `/static`). Dwie strony HTML istnieją dla skanera DAST: reguła ZAP `10020` (ochrona przed osadzaniem w ramkach) przy domyślnym progu sprawdza tylko odpowiedzi HTML. Na zgłoszenie innego użytkownika wersja czysta odpowiada 404, a nie 403, żeby nie ujawniać istnienia zasobu.

Celowo pozostawiony błąd logiki: tabela przejść statusu nie ma klucza `closed`, więc zmiana statusu zamkniętego zgłoszenia kończy się nieobsłużonym `KeyError` i odpowiedzią 500. W wersji czystej klient widzi tylko `Internal Server Error`, a po łatce GT-14 (`debug=True`) ten sam ciąg żądań ujawnia stack trace. Daje to powtarzalny scenariusz audytu (`docs/app-spec.md`, p. 5).

## 4. Dlaczego FastAPI

Decyzja: [ADR-0061](../adr/0061-framework-aplikacji-fastapi.md). Powody autora w skrócie:

1. **Python ma dojrzałe, darmowe skanery** używane w potoku: Bandit i Semgrep (SAST), pip-audit z OSV (SCA).
2. **Dokumentacja OpenAPI z kodu** (`/openapi.json`, `/docs`) bez dodatkowej pracy.
3. **Lekkość wobec Django:** bez wbudowanego ORM, panelu administracyjnego i ochrony CSRF. Django domyślnie chroniłoby przed częścią pozycji katalogu, więc łatki wyłączałyby mechanizmy frameworka zamiast wprowadzać typowy błąd programisty. Flask jest równie lekki, ale bez typowanych modeli wejścia i wbudowanego OpenAPI.

Koszt wyboru widać w potoku: publiczna strona `/docs` (Swagger UI) dała w czystej wersji trzy alerty ZAP `Medium`, które wymagały wyjątków bramki ([ADR-0051](../adr/0051-dast-zap-baseline.md)), a reguły z rejestru Semgrep nie obejmują trybu debug FastAPI, stąd reguły własne dla GT-06 i GT-14.

Do tekstu pracy: porównanie frameworków według [@Lubanovic2023], rozdz. 7 (TODO: zweryfikować po lekturze; źródło ma `zweryfikowane: nie`).

## 5. Celowe podatności i OWASP Top 10

Aplikacja ma dwie postacie: **wersję czystą** (`main`, zamrożona tagiem `exp-clean-v1`) i **20 pozycji katalogu**, z których każda jest osobną łatką (gałęzie `seed/*` i pliki `experiment/seed/*.patch`, [ADR-0055](../adr/0055-format-latek-katalogu.md); GT-02 generuje skrypt, [ADR-0056](../adr/0056-latka-gt02-generowana-skryptem.md)). Podatności są celowe, bo bez znanej z góry listy nie da się policzyć wykrywalności potoku: nie wiadomo, ile podatności narzędzia powinny znaleźć.

| ID | Podatność | Grupa | CWE | Top 10:2025 |
|---|---|---|---|---|
| GT-01 | SQL injection w wyszukiwaniu | kod | 89 | A05 Injection |
| GT-02 | Zakodowany klucz JWT | kod | 798 | A07 Authentication Failures |
| GT-03 | Hashowanie haseł MD5 | kod | 916 | A04 Cryptographic Failures |
| GT-04 | `eval()` na parametrze sortowania | kod | 95 | A05 Injection |
| GT-05 | Path traversal przy pobieraniu załącznika | kod | 22 | A01 Broken Access Control |
| GT-06 | Log injection przy nieudanym logowaniu | kod | 117 | A09 Security Logging & Alerting Failures |
| GT-07 | Jinja2 3.1.2 ze znanymi CVE | zależności | 1395 | A03 Software Supply Chain Failures |
| GT-08 | Nieaktualny obraz bazowy | kontener | 1104 | A03 Software Supply Chain Failures |
| GT-09 | Kontener jako root | kontener | 250 | brak |
| GT-10 | Port 22 otwarty dla `0.0.0.0/0` | IaC | 923 | brak |
| GT-11 | Nieszyfrowany wolumen EBS | IaC | 312 | A06 Insecure Design |
| GT-12 | CORS `*` | konfiguracja web | 942 | A02 Security Misconfiguration |
| GT-13 | Brak ochrony przed clickjackingiem | konfiguracja web | 1021 | A06 Insecure Design |
| GT-14 | Tryb debug ze stack trace | konfiguracja web | 209 | A10 Mishandling of Exceptional Conditions |
| GT-15 | `permissions: write-all` w workflow | workflow | 732 | A01 Broken Access Control |
| GT-16 | Akcja niepinowana do SHA | workflow | 829 | A08 Software or Data Integrity Failures |
| GT-17 | Wstrzyknięcie skryptu przez tytuł PR | workflow | 78 | A05 Injection |
| GT-18 | IDOR | kod | 639 | A01 Broken Access Control |
| GT-19 | Brak autoryzacji funkcji administracyjnej | kod | 862 | A01 Broken Access Control |
| GT-20 | Mass assignment roli | kod | 915 | A08 Software or Data Integrity Failures |

Relacja do OWASP Top 10:2025 [@OWASP-Top10-2025]:

- Katalog obejmuje **wszystkie dziesięć kategorii**. Kategorię przypisano tylko wtedy, gdy CWE pozycji jest na liście CWE tej kategorii. Dlatego GT-09 (CWE-250) i GT-10 (CWE-923) nie mają kategorii.
- Pozycje dotyczą nie tylko kodu aplikacji, ale też zależności, kontenera, infrastruktury jako kodu i samego potoku (GT-15–17, także w OWASP Top 10 CI/CD). Łączy to katalog z tematyką łańcucha dostaw [@NIST-SP800-204D].
- Trzy pozycje (GT-18–20, 15%) są **celowo poza zasięgiem narzędzi**: to błędy logiki autoryzacji, których skaner nie wykryje bez znajomości reguł domeny. Wykrywa je tylko audyt ręczny. Pokazują granicę automatyzacji i chronią wynik przed zawyżeniem.

Zasady budowy wersji czystej:

- **Jedna pozycja = jedna minimalna zmiana.** Wersję czystą napisano tak, żeby łatka zmieniała jak najmniej kodu, np. zapytanie `text()` z parametrem wiązanym, które łatka GT-01 zamienia na f-string; dozwolone pola sortowania jako klucze słownika (GT-04); `resolve()` i `is_relative_to()` przy ścieżce pliku (GT-05); nagłówki bezpieczeństwa w jednym middleware (GT-13).
- **Testy i lint nie wykrywają podatności.** Testy sprawdzają działanie, a ruff nie ma reguł bezpieczeństwa (grupa `S`). Każda łatka przechodzi testy i lint (`PROTOCOL.md`, P3), więc wariant A nie zatrzymuje jej z powodów niezwiązanych z bezpieczeństwem, a różnica między wariantami wynika z narzędzi DevSecOps.
- **Postać trasy decyduje o wykorzystywalności.** Przy GT-05 trasa ma konwerter `{filename:path}`, bo przy zwykłym `{filename}` Starlette odrzuciłby zakodowany ukośnik przed handlerem i podatności nie dałoby się potwierdzić przez HTTP.

## 6. Ograniczenia (do 5.3)

- Jedna mała aplikacja i jeden stos: wyniki nie przenoszą się wprost na inne frameworki i języki (TZ1, `docs/metodyka.md`).
- 20 sztucznie wprowadzonych podatności, celowo dobranych, a nie losowych (TZ2).
- Aplikacja nie ma części funkcji produkcyjnych (ograniczanie prób logowania, tokeny CSRF w formularzu, HTTPS). Zgłoszenia narzędzi z tego tytułu liczymy jako spoza katalogu i nie dopasowujemy pod nie kodu (`docs/app-spec.md`, p. 9).
- Pierwotny wymóg zgodności z Pythonem 3.9 zniesiono, bo ostatnie zgodne wersje zależności miały znane CVE spoza katalogu (ADR-0007; daty końca wsparcia: TODO: zweryfikować w PEP).
