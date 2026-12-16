# Server boshqaruv paneli

**Fan:** Foydalanishlarni boshqarish (autentifikatsiya va avtorizatsiya)
**Variant:** 28 — Server boshqaruv paneli
**Talaba:** RAVSHANOV SHAHZOD MURODULLOYEVICH — AMIT-KUN-AX-UZ-2402

Serverlarni guruhlar bo'yicha boshqarish uchun veb-panel. Asosiy urg'u biznes-funksiyalarga
emas, balki **autentifikatsiya** (kim kirmoqda?) va **avtorizatsiya** (nimaga ruxsat bor?)
mexanizmlariga qaratilgan. Tayyor auth-servislar (Firebase/Auth0/Clerk) **ishlatilmagan** —
barcha mexanizm loyiha kodida.

## Variant xususiyatlari

| Element | Qiymat |
|---|---|
| Rollar | `viewer` (ko'ruvchi), `operator`, `admin` |
| ABAC qoidasi | Operator **faqat o'z guruhidagi** serverlarni qayta ishga tushiradi |
| O'ziga xos vazifa | **Just-in-time kirish**: admin huquqi so'rov asosida **1 soatga** beriladi |

## Texnologiyalar

- **Backend:** Django 5 + Django REST Framework, PostgreSQL 16 (asosiy), SQLite (fallback)
- **Frontend:** React 18 + Vite + TypeScript + Tailwind CSS + TanStack Query + React Router
- **Autentifikatsiya:** Django cookie-session (HttpOnly/SameSite), JWT (access + refresh), Google OAuth 2.0 (PKCE), TOTP 2FA
- **Parol:** Argon2id (Django `Argon2PasswordHasher`)
- **CI:** GitHub Actions — testlar SQLite va PostgreSQL uchun alohida ishlaydi

## Ma'lumotlar bazasi: PostgreSQL + SQLite fallback

Loyiha **ikkala bazani ham qo'llab-quvvatlaydi**. PostgreSQL — asosiy baza; u mavjud bo'lmasa
loyiha avtomatik SQLite'ga o'tadi (himoyada kompyuterda PostgreSQL bo'lmasa ham ishlaydi).

`DB_ENGINE` qiymatlari (`backend/config/settings.py`):

| Qiymat | Xatti-harakat |
|---|---|
| `postgres` | PostgreSQL majburiy |
| `sqlite` | SQLite majburiy |
| `auto` (default) | PostgreSQL manzili ochiq bo'lsa — PostgreSQL, aks holda SQLite |

Ulanish manzili `DB_HOST`/`DB_PORT` orqali tekshiriladi (standart `localhost:5432`).

## Ishga tushirish — 1-usul: PostgreSQL (asosiy)

PostgreSQL o'rnatilgan va ishlab turgan bo'lsa, `DB_ENGINE=auto` avtomatik shu bazani tanlaydi.

```sql
-- psql ichida bir marta (parolni o'zingiz tanlang, repo'ga yozmang):
CREATE USER server_panel WITH PASSWORD '<kuchli-parol>';
CREATE DATABASE server_panel OWNER server_panel;
```

```powershell
# 1) Muhit fayli
Copy-Item .env.example .env      # Linux/macOS: cp .env.example .env
# .env ichida: DB_ENGINE=auto, DB_HOST=localhost, DB_PORT=5432,
# POSTGRES_PASSWORD=<kuchli-parol> (yuqoridagi bilan bir xil)
# va demo seed parollari: SEED_ADMIN_PASSWORD, SEED_OPERATOR_PASSWORD, SEED_VIEWER_PASSWORD

# 2) Backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1     # Linux/macOS: source .venv/bin/activate
pip install -r backend\requirements.txt
cd backend
python manage.py migrate
python manage.py seed_demo
python manage.py runserver

# 3) Frontend (boshqa terminal)
cd frontend
npm install
npm run dev
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000/api/
- Django admin: http://localhost:8000/admin/

## Ishga tushirish — 2-usul: SQLite (fallback, PostgreSQL shart emas)

PostgreSQL mavjud bo'lmasa hech narsa o'zgartirmasdan ishlaydi (default `auto`). Majburan
SQLite tanlash uchun:

```powershell
$env:DB_ENGINE="sqlite"          # Linux/macOS: export DB_ENGINE=sqlite
cd backend
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Frontend qismi 1-usuldagi bilan bir xil (`cd frontend; npm install; npm run dev`).
SQLite fayli `backend/db.sqlite3` da yaratiladi va repozitoriyga qo'shilmaydi.

### Demo loginlar (seed)

Parollar repozitoriyga **yozilmaydi**. `seed_demo` ularni `.env` dagi `SEED_*` o'zgaruvchilardan
oladi; qiymat bo'sh bo'lsa buyruq xato beradi.

| Email | Rol | Guruh | Parol manbasi |
|---|---|---|---|
| `admin@panel.local` | admin | — | `SEED_ADMIN_PASSWORD` |
| `operator@panel.local` | operator | Alpha | `SEED_OPERATOR_PASSWORD` |
| `operator2@panel.local` | operator | Beta | `SEED_OPERATOR_PASSWORD` |
| `viewer@panel.local` | viewer | Alpha | `SEED_VIEWER_PASSWORD` |

`.env.example` dagi qiymatlar — shablon. Haqiqiy demo parollarni faqat lokal `.env` ga yozing
(`.env` `.gitignore` da).

## Email tasdiqlash (ro'yxatdan o'tish)

Email bilan ro'yxatdan o'tgan foydalanuvchi `email_verified=False` holatida yaratiladi va
emailiga bir martalik tasdiqlash havolasi yuboriladi. Havola tasdiqlanmaguncha login bloklanadi
(`403 email_not_verified`). Google OAuth'dan kelgan email tasdiqlangan hisoblanadi.

Asosiy endpointlar:
- `POST /api/auth/email/verify/` — `{"token": "..."}`.
- `POST /api/auth/email/resend/` — `{"email": "..."}`; 60 soniyalik cheklov.

Dev rejimida `EMAIL_BACKEND=console` bo'lsa, havola backend terminalida ko'rinadi. Haqiqiy
inboxga yuborish uchun `.env` da SMTP sozlang (masalan, Gmail app password) — `EMAIL_BACKEND`,
`EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`.

## Google OAuth sozlash (A4–A7)

1. Google Cloud Console → **APIs & Services → Credentials → Create OAuth client ID** (Web application).
2. **Authorized redirect URI:** `http://localhost:8000/api/auth/google/callback`
3. `.env` ga yozing:
   ```
   GOOGLE_CLIENT_ID=...
   GOOGLE_CLIENT_SECRET=...
   GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback
   ```
4. "Google bilan kirish" tugmasi `/api/auth/google/start/` ga olib boradi.

Oqim: `state` + `nonce` + `code_verifier` sessiyada saqlanadi → Google → `/callback` da
`state` solishtiriladi → `code`+`verifier` bilan token olinadi → `id_token` **JWKS** orqali
tekshiriladi (`iss`, `aud`, `exp`, `nonce`, `email_verified`) → sessiya ochiladi.

## Ruxsatlar matritsasi (C1)

| Resurs \\ Amal | viewer | operator | admin |
|---|---|---|---|
| server:read | ✅ | ✅ | ✅ |
| server:restart | ❌ | ✅ (faqat o'z guruhi) | ✅ |
| server:create/update/delete | ❌ | ❌ | ✅ |
| group:read | ✅ | ✅ | ✅ |
| group:crud | ❌ | ❌ | ✅ |
| user:read / user:role / user:block | ❌ | ❌ | ✅ |
| access_request:create (JIT) | ❌ | ✅ | — |
| access_request:approve | ❌ | ❌ | ✅ |
| audit:read | ❌ | ❌ | ✅ |

**ABAC (C4):**
```
restart_ruxsat = (role == "operator") AND (server.group_id == user.group_id)
jit_admin      = faol AccessRequest (status=approved) AND (now < expires_at)
deny_by_default: boshqa barcha holatlar -> 403
```

## Talablar → kod xaritasi

| Talab | Qayerda |
|---|---|
| A1–A3 parol/register/politika | `accounts/views_auth.py`, `accounts/serializers.py`, `accounts/validators.py`, `settings.PASSWORD_HASHERS` |
| A4–A7 Google OAuth + PKCE + id_token | `accounts/views_oauth.py`, `accounts/services.py` |
| A8 brute-force | `accounts/views_auth.py` (`LoginView`, `locked_until`) |
| A9 TOTP + backup kodlar | `accounts/views_2fa.py`, `accounts/services.py`, `accounts/models.py` |
| A10 parol tiklash | `accounts/views_password.py`, `accounts/models.py` |
| B1–B5 sessiya/cookie/logout + JWT | `config/settings.py`, `accounts/views_auth.py`, `accounts/session_utils.py`, `accounts/middleware.py`, `common/jwt_utils.py`, `common/authentication.py`, `accounts/views_token.py` |
| C1–C3, C5 RBAC + IDOR + admin | `common/permissions.py`, `accounts/models.py`, `servers/views.py`, `accounts/views_users.py` |
| C4 ABAC restart | `servers/views.py` (`ServerViewSet.restart`) |
| JIT (1 soat) | `access_requests/`, `accounts/models.py` (`has_active_jit`) |
| D1–D2 audit | `audit/models.py`, `audit/utils.py`, `audit/middleware.py` |

> **B5 (JWT):** access token (15 daqiqa) va refresh token (7 kun) HS256 bilan imzolanadi;
> `iss`, `exp`, `iat`, `jti` va `ver` tekshiriladi. Tokenlar `Authorization: Bearer <access>`
> orqali ishlatiladi. `logout-all` va parol tiklanganda `token_version` oshirilib, barcha eski
> JWT'lar bekor qilinadi. Session va JWT bir vaqtda qo'llab-quvvatlanadi (B1–B5 to'liq).

## API (asosiy)

| Metod | Yo'l | Izoh |
|---|---|---|
| GET | `/api/auth/csrf/` | CSRF token |
| POST | `/api/auth/register/` | Ro'yxatdan o'tish |
| POST | `/api/auth/login/` | Login (+ `totp_code` agar 2FA); session + JWT qaytaradi |
| POST | `/api/auth/token/` | JWT access + refresh olish |
| POST | `/api/auth/token/refresh/` | Refresh token bilan yangilash |
| POST | `/api/auth/token/verify/` | Access token tekshirish |
| POST | `/api/auth/logout/`, `/api/auth/logout-all/` | Chiqish (logout-all JWT'larni ham bekor qiladi) |
| GET/PATCH | `/api/auth/me/` | Profil (faqat `full_name` yangilanadi) |
| GET | `/api/auth/google/start/`, `/callback/` | OAuth |
| POST | `/api/auth/2fa/setup/`, `/verify/`, `/disable/` | TOTP |
| POST | `/api/auth/password-reset/request/`, `/confirm/` | Tiklash |
| GET | `/api/servers/`, `/api/servers/{id}/` | Serverlar (scoped) |
| POST | `/api/servers/{id}/restart/` | ABAC restart |
| GET/POST/PATCH/DELETE | `/api/groups/` | Guruhlar |
| GET | `/api/users/`, `PATCH /users/{id}/role/`, `POST /users/{id}/block/`, `GET /users/{id}/sessions/` | Admin |
| GET/POST | `/api/access-requests/`, `POST /{id}/approve|reject/` | JIT |
| GET | `/api/audit/` | Audit jurnali |

## Xavfsizlik testlari (T1–T12)

Avtomatik testlar: `backend/accounts/tests.py` (26 test). Ikkala baza uchun ham ishlaydi:

```powershell
cd backend

# SQLite bilan (PostgreSQL shart emas)
$env:DB_ENGINE="sqlite"; python manage.py test

# PostgreSQL bilan (PG ishlab turgan bo'lsa)
$env:DB_ENGINE="postgres"; python manage.py test
```

Qo'lda test va dalillar uchun `docs/TESTS.md` ga qarang.

## CI (ikkala baza)

`.github/workflows/ci.yml` push/pull request'da quyidagilarni tekshiradi:

- backend testlari **SQLite** bilan;
- backend testlari **PostgreSQL** service bilan;
- frontend `npm run build` (TypeScript + Vite).

## Repozitoriy tuzilishi

```
backend/
  config/            # settings (PostgreSQL + SQLite fallback), urls
  common/            # permissions, authentication, exceptions
  accounts/          # User, Role, Permission, auth, oauth, 2fa, reset
  servers/           # ServerGroup, Server, ABAC restart
  access_requests/   # JIT
  audit/             # AuditLog, middleware
frontend/
  src/
    lib/             # api (axios + CSRF), types
    context/         # AuthContext
    components/      # Layout, ui, ProtectedRoute, AuthShell
    pages/           # Login, Register, Dashboard, Servers, ...
docs/
  HISOBOT.md         # hisobot (10-15 bet)
  TESTS.md           # T1-T12 jadvali
.github/workflows/
  ci.yml             # SQLite + PostgreSQL testlari, frontend build
```

## Muhim eslatmalar

- `client_secret`, DB paroli, demo seed parollari va tokenlar repozitoriyga tushmaydi
  (`.gitignore`, `.env.example`), git tarixida ham yo'q.
- Parol Argon2id bilan xeshlanadi; MD5/SHA-1 ishlatilmaydi.
- Avtorizatsiya **faqat server tomonida** majburiy; frontendda tugma yashirish faqat UX.
- **B1 cookie:** productionda (`DEBUG=False`) `SESSION_COOKIE_SECURE` va `CSRF_COOKIE_SECURE`
  standart `True` (faqat HTTPS). Localhost HTTP uchun `.env` da `False` qilinadi.
- **A10 parol tiklash:** token API javobida ko'rsatilmaydi (enumeration himoyasi) va audit
  jurnalga yozilmaydi. Dev rejimida Django **console email backend** xatni terminalga chiqaradi
  (token faqat xat matnida ko'rinadi); productionda SMTP backend ishlatiladi.
- PostgreSQL mavjud bo'lsa asosiy muhit shu; bo'lmasa SQLite fallback avtomatik ishga tushadi.
