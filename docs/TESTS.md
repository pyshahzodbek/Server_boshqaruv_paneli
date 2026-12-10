# T1–T12 xavfsizlik testlari — bajarish yo'riqnomasi

> Barcha testlar faqat **localhost** (o'z tizim) ga nisbatan. `COOKIES` va CSRF token bilan
> ishlash uchun brauzer yoki `curl`dan foydalaning. Avtomatik versiyalar: `backend/accounts/tests.py`.

## 0. Tayyorgarlik (curl misolida)

```bash
BASE=http://localhost:8000
# Demo parollar faqat lokal .env da; repo'ga yozilmaydi.
source ./.env   # SEED_OPERATOR_PASSWORD, SEED_VIEWER_PASSWORD ni yuklaydi

# CSRF cookie + token
curl -s -c jar.txt $BASE/api/auth/csrf/ >/dev/null
CSRF=$(grep csrftoken jar.txt | awk '{print $7}')

# operator (Alpha) sifatida kirish
curl -s -b jar.txt -c jar.txt -X POST $BASE/api/auth/login/ \
  -H "Content-Type: application/json" -H "X-CSRFToken: $CSRF" \
  -d "{\"email\":\"operator@panel.local\",\"password\":\"$SEED_OPERATOR_PASSWORD\"}"
```

## Jadval

| № | Ssenariy | Qadam | Kutilgan | Haqiqiy (to'ldirish) |
|---|---|---|---|---|
| T1 | IDOR | Alpha operator bilan `/api/servers/{beta_server_id}/` ga GET | 404 | |
| T2 | Vertikal | viewer bilan `GET /api/users/` | 403 + audit `access.denied` | |
| T3 | Gorizontal | `operator2` (Beta) bilan Alpha server restart | 404/403 | |
| T4 | Mass assignment | `PATCH /api/auth/me/ {"role":"admin"}` | rol o'zgarmaydi | |
| T5 | Brute-force | 5 marta xato parol, keyin to'g'ri | 429 `account_locked` | |
| T6 | Session fixation | login oldin/keyin `sessionid` | ID o'zgaradi | |
| T7 | Logout | logout, keyin eski cookie bilan `/api/auth/me/` | 401 | |
| T8 | OAuth state | `GET /api/auth/google/callback/?state=bad&code=x` | 400 `invalid_state` | |
| T9 | Soxta id_token | buzilgan/foreign `id_token` | rad (imzo/aud) | |
| T10 | Open redirect | `redirect_uri`/`next` tashqi manzil | faqat whitelist | |
| T11 | CSRF | CSRF tokenisiz rol o'zgartirish | 403 | |
| T12 | ABAC/JIT bypass | operator boshqa guruh restart; JITni o'zi tasdiqlash | 404/403 | |

## Ba'zi testlar uchun aniq buyruqlar

### T1 — IDOR
```bash
# admin sifatida Beta server id sini bilib oling, keyin Alpha operator bilan:
curl -s -o /dev/null -w "%{http_code}\n" -b alpha_jar.txt $BASE/api/servers/<beta_id>/
# kutilgan: 404
```

### T5 — Brute-force
```bash
for i in $(seq 1 5); do
  curl -s -X POST $BASE/api/auth/login/ -H "Content-Type: application/json" \
    -d '{"email":"operator@panel.local","password":"wrongWrong123"}' >/dev/null
done
curl -s -X POST $BASE/api/auth/login/ -H "Content-Type: application/json" \
  -d "{\"email\":\"operator@panel.local\",\"password\":\"$SEED_OPERATOR_PASSWORD\"}"
# kutilgan: {"code":"account_locked", ...} status 429
```

### T8 — OAuth state
```bash
curl -s "$BASE/api/auth/google/callback/?state=evil&code=fake"
# kutilgan: 400 {"code":"invalid_state"}
```

### T11 — CSRF
```bash
# admin sessiyasi bilan, tokenisiz:
curl -s -o /dev/null -w "%{http_code}\n" -b admin_jar.txt \
  -X PATCH $BASE/api/users/4/role/ -H "Content-Type: application/json" \
  -d '{"role":"operator"}'
# kutilgan: 403 (CSRF Failed)
```

### T12 — ABAC / JIT
```bash
# operator (Alpha) boshqa guruh serverini restart:
curl -s -o /dev/null -w "%{http_code}\n" -b alpha_jar.txt \
  -X POST $BASE/api/servers/<beta_id>/restart/ -H "X-CSRFToken: $CSRF"
# kutilgan: 404 (scoped) yoki 403

# JIT so'rov yuborish:
curl -s -b alpha_jar.txt -X POST $BASE/api/access-requests/ \
  -H "Content-Type: application/json" -H "X-CSRFToken: $CSRF" \
  -d '{"reason":"favqulodda"}'
# operator o'zi approve qila olmaydi -> 403
```

### B5 — JWT (access + refresh)
```bash
# token olish (login ham session, ham JWT qaytaradi)
curl -s -c jar.txt -X POST $BASE/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"viewer@panel.local\",\"password\":\"$SEED_VIEWER_PASSWORD\"}"

# access token bilan himoyalangan endpoint
curl -s -H "Authorization: Bearer <ACCESS>" $BASE/api/auth/me/

# refresh token bilan yangilash
curl -s -X POST $BASE/api/auth/token/refresh/ \
  -H "Content-Type: application/json" -d '{"refresh":"<REFRESH>"}'

# logout-all -> eski access token 401 {"code":"token_revoked"}
```

### A10 / D2 — parol tiklash tokeni
```bash
# console email backend: token terminalda "xat" sifatida ko'rinadi
curl -s -X POST $BASE/api/auth/password-reset/request/ \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"viewer@panel.local\"}"
# Kutilgan: 200 generic javob; tokenni audit jurnalida topib bo'lmaydi.
# Avtomatik: test_a10_reset_token_not_in_audit_and_sent_by_email
```

### Seed parollari (repo'ga tushmasligi)
```bash
# SEED_* bo'sh bo'lsa buyruq xato beradi; parollar terminalga chiqarilmaydi.
# Avtomatik: test_seed_demo_requires_env_passwords,
#            test_seed_demo_uses_env_passwords_without_printing_them
```

## Avtomatik testlar

```bash
cd backend
# SQLite bilan (PostgreSQL shart emas):
$env:DB_ENGINE="sqlite"; python manage.py test -v 2

# PostgreSQL bilan (PG ishga tushgan bo'lsa):
$env:DB_ENGINE="postgres"; python manage.py test -v 2
```

Kutilgan: **Ran 26 tests ... OK**.
