# Hisobot — Server boshqaruv paneli (28-variant)

**Fan:** Foydalanishlarni boshqarish
**Talaba:** RAVSHANOV SHAHZOD MURODULLOYEVICH — AMIT-KUN-AX-UZ-2402
**Mavzu:** Autentifikatsiya va avtorizatsiya (Google OAuth 2.0 + PKCE, RBAC, ABAC, JIT kirish)

---

## 1. Variant tavsifi

### Subyektlar (foydalanuvchilar)
- **viewer (ko'ruvchi)** — faqat o'z guruhidagi serverlarni ko'radi.
- **operator** — o'z guruhi serverlarini ko'radi va **faqat o'z guruhidagilarni** qayta ishga tushiradi; JIT admin huquqini so'ray oladi.
- **admin** — to'liq boshqaruv: serverlar/guruhlar/foydalanuvchilar, JIT tasdiqlash, audit.

### Obyektlar (resurslar)
`Server`, `ServerGroup`, `User`, `Role`, `Permission`, `AccessRequest` (JIT), `AuditLog`, `UserSession`.

### Farqlar
- **Identifikatsiya** — foydalanuvchini tanishtirish (email/Google `sub`).
- **Autentifikatsiya** — kim ekanini isbotlash (parol, Google id_token, TOTP).
- **Avtorizatsiya** — ruxsatni tekshirish (RBAC + ABAC + JIT).

---

## 2. Ruxsatlar matritsasi va ABAC

### Matritsa (rol × amal × resurs)

| Resurs \\ Amal | viewer | operator | admin |
|---|---|---|---|
| server:read | ✅ | ✅ | ✅ |
| server:restart | ❌ | ✅ faqat o'z guruhi | ✅ |
| server:create/update/delete | ❌ | ❌ | ✅ |
| group:read | ✅ | ✅ | ✅ |
| group:crud | ❌ | ❌ | ✅ |
| user:read / user:role / user:block | ❌ | ❌ | ✅ |
| access_request:create | ❌ | ✅ | — |
| access_request:approve | ❌ | ❌ | ✅ |
| audit:read | ❌ | ❌ | ✅ |

### ABAC qoidasi (formal)

```
restart_ruxsat = (user.role == "operator") AND (server.group_id == user.group_id)
jit_admin      = exists(AccessRequest r:
                        r.user == user AND r.status == "approved"
                        AND now < r.expires_at)
admin_effective = (user.role == "admin") OR jit_admin OR user.is_superuser

allow(request)  = admin_effective OR (role_permission(role, action) AND abac_ok)
deny_by_default = NOT allow(request) -> 403
```

ABAC vaqt atributi (JIT) — `expires_at` o'tishi bilan admin huquqi avtomatik yo'qoladi, chunki
har bir so'rovda `User.has_perm_code()` qayta hisoblanadi.

---

## 3. Autentifikatsiya oqimlari

### 3.1 Parol bilan kirish (+ TOTP)

```mermaid
sequenceDiagram
  participant U as Foydalanuvchi
  participant S as Server (DRF)
  participant DB as DB
  U->>S: POST /api/auth/login/ {email,password,totp?}
  S->>DB: user = get(email)
  alt akkaunt bloklangan
    S-->>U: 429 account_locked
  end
  S->>S: authenticate() (Argon2 verify)
  alt xato
    S->>DB: failed_attempts++, (>=5 -> locked_until)
    S-->>U: 401 invalid_credentials
  end
  alt TOTP yoqilgan
    S->>S: TOTP/backup kod tekshiruvi
    S-->>U: 401 totp_required (agar yo'q)
  end
  S->>S: session.cycle_key() (fixation himoya)
  S->>DB: UserSession yaratish
  S-->>U: 200 {user} + Set-Cookie HttpOnly
```

### 3.2 Google OAuth 2.0 + PKCE

```mermaid
sequenceDiagram
  participant B as Brauzer
  participant S as Server
  participant G as Google
  B->>S: GET /api/auth/google/start/
  S->>S: state, nonce, code_verifier (sessiya)
  S-->>B: 302 Google (state, nonce, code_challenge=S256)
  B->>G: login + consent
  G-->>B: 302 callback?code&state
  B->>S: GET /api/auth/google/callback/?code&state
  S->>S: state == session.state ?  (A6) aks holda 400
  S->>G: token endpoint (code + code_verifier)
  G-->>S: id_token + access_token
  S->>G: JWKS (imzo kaliti)
  S->>S: id_token tekshiruv: imzo, iss, aud, exp, nonce, email_verified (A5)
  S->>S: akkaunt bog'lash (faqat tasdiqlangan email) (A7) + session.cycle_key()
  S-->>B: 302 frontend (sessiya ochilgan)
```

### 3.3 Parolni tiklash
`/password-reset/request/` → har doim bir xil javob (email enumeration yo'q) → bir martalik,
15 daqiqalik token (faqat hash saqlanadi) → `/password-reset/confirm/` → barcha eski sessiyalar
va JWT'lar (`token_version++`) bekor qilinadi.

Token **audit jurnalga yozilmaydi** (D2). Dev rejimida Django'ning **console email backend**'i
xatni to'g'ridan-to'g'ri terminalga chiqaradi — token faqat xat matnida ko'rinadi (o'qituvchi
tekshirishi uchun qulay). Productionda `EMAIL_BACKEND` SMTP'ga almashtiriladi va token faqat
foydalanuvchi emailiga boradi.

### 3.4 JWT (B5)
`/api/auth/token/` email/parol (+TOTP) tekshiruvidan keyin **access** (15 daqiqa) va **refresh**
(7 kun) tokenlarini beradi. Tokenlar HS256 bilan imzolanadi va `iss`, `exp`, `iat`, `jti`,
`ver` (token versiyasi) claimlarini saqlaydi. `Authorization: Bearer <access>` orqali himoyalangan
endpointlarga kiriladi (`common/authentication.py`). `/api/auth/token/refresh/` refresh token bilan
yangi juftlik beradi (rotation), `access` tokenni refresh sifatida ishlatib bo'lmaydi (tur tekshiruvi).
`logout-all` yoki parol tiklanganda `User.token_version` oshiriladi — barcha eski JWT'lar bekor
bo'ladi. Session cookie va JWT bir vaqtda qo'llab-quvvatlanadi.

---

## 4. Ma'lumotlar bazasi sxemasi (ER)

```mermaid
erDiagram
  ROLE ||--o{ USER : has
  ROLE }o--o{ PERMISSION : grants
  SERVERGROUP ||--o{ USER : members
  SERVERGROUP ||--o{ SERVER : contains
  USER ||--o{ USERSESSION : owns
  USER ||--o{ ACCESSREQUEST : requests
  USER ||--o{ BACKUPCODE : has
  USER ||--o{ PASSWORDRESETTOKEN : has
  USER ||--o{ AUDITLOG : acts

  USER {
    int id
    string email UK
    string password_hash
    string google_sub UK
    bool totp_enabled
    int failed_login_attempts
    datetime locked_until
  }
  ROLE {
    string slug UK
  }
  PERMISSION {
    string codename UK
  }
  SERVER {
    string name
    string ip_address
    string status
  }
  ACCESSREQUEST {
    string status
    datetime expires_at
    int duration_minutes
  }
  AUDITLOG {
    datetime timestamp
    string action
    string result
    string ip_address
  }
```

---

## 5. Asosiy kod fragmentlari

### 5.1 Parol xeshlash (Argon2id) — A2
`config/settings.py`
```python
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
]
```
Test: `user.password.startswith("argon2")` — `accounts/tests.py::test_a1_a2_register_hashes_with_argon2`.

### 5.2 id_token tekshiruvi — A5
`accounts/services.py`
```python
signing_key = _jwks_client.get_signing_key_from_jwt(id_token)
claims = jwt.decode(id_token, signing_key.key, algorithms=["RS256"],
                    audience=settings.GOOGLE_CLIENT_ID,
                    options={"require": ["exp", "iss", "aud", "sub"]})
if claims.get("iss") not in GOOGLE_ISSUERS: raise ValueError("Invalid issuer")
if claims.get("nonce") != expected_nonce: raise ValueError("Invalid nonce")
if not claims.get("email_verified", False): raise ValueError("Email not verified")
```

### 5.3 Avtorizatsiya — deny by default + JIT
`common/permissions.py`
```python
def user_has_perm(user, codename):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return user.has_perm_code(codename)  # superuser / JIT / rol
```
`accounts/models.py`
```python
def has_perm_code(self, codename):
    if self.is_superuser: return True
    if self.has_active_jit(): return True          # 1 soatlik admin
    return self.role.permissions.filter(codename=codename).exists()
```

### 5.4 Obyekt darajasidagi tekshiruv (IDOR) — C3
`servers/views.py`
```python
def get_queryset(self):
    qs = Server.objects.select_related("group")
    if self.request.user.is_superuser or self.request.user.effective_role == "admin":
        return qs
    if self.request.user.group_id:
        return qs.filter(group_id=self.request.user.group_id)
    return qs.none()   # boshqa guruh -> 404
```

### 5.5 ABAC restart — C4
`servers/views.py`
```python
if user.effective_role != "admin":
    if user.base_role != "operator" or server.group_id != user.group_id:
        log_event(..., result=AuditLog.Result.DENIED)
        raise PermissionDenied("Faqat o'z guruhingizdagi serverni ...")
```

### 5.6 Cookie xavfsizligi — B1
`config/settings.py`
```python
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", not DEBUG)   # prod: True
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", not DEBUG)
```
Productionda (`DEBUG=False`) `Secure` standart `True` — cookie faqat HTTPS orqali yuboriladi.
Localhost HTTP uchun `.env` da `SESSION_COOKIE_SECURE=False` qilinadi, aks holda brauzer
cookie'ni qaytarmaydi.

---

## 6. Xavfsizlik testlari (T1–T12)

| № | Ssenariy | Kutilgan | Haqiqiy | Dalil |
|---|---|---|---|---|
| T1 | IDOR (boshqa guruh server id) | 403/404 | **404** | `test_c3_idor_server_scope` |
| T2 | Vertikal (viewer → admin endpoint) | 403 + audit | **403** | `test_c2_deny_by_default_vertical`, `test_t2_vertical_denied_is_audited` |
| T3 | Gorizontal (boshqa operator resursi) | 403/404 | **404** | `test_c4_abac_operator_restarts_only_own_group` |
| T4 | Mass assignment (`role=admin`) | maydon e'tiborsiz | **role o'zgarmadi** | `test_t4_mass_assignment_ignored` |
| T5 | Brute-force (5 xato) | blok/kechikish | **429 locked** | `test_a8_brute_force_locks_account` |
| T6 | Session fixation | ID o'zgaradi | **yangi sessionid** | `test_b2_session_fixation_cycles_id` |
| T7 | Logout'dan keyin eski cookie | 401 | **401** | `test_b4_logout_invalidates_session` |
| T8 | OAuth state yo'q/xato | rad | **400 invalid_state** | `test_t8_oauth_state_mismatch_rejected` |
| T9 | Soxta id_token | rad | **Exception/400** | `test_t9_forged_id_token_rejected` |
| T10 | Open redirect | whitelist | **redirect_uri qat'iy** | `test_t10_open_redirect_ignored` |
| T11 | CSRF (tokenisiz rol o'zgartirish) | rad | **403** | `test_t11_csrf_required_for_state_change` |
| T12 | Variant qoidasini chetlab o'tish (ABAC/JIT) | buzilmaydi | **404/403, JIT o'z-o'zini tasdiqlash blok** | `test_t12_variant_rule_bypass_blocked`, `test_c4`, `test_jit_*` |

To'liq qo'lda test qadamlari — `docs/TESTS.md`. Avtomatik: `python manage.py test` (26 test, OK).

---

## 7. Topilgan kamchiliklar va tuzatishlar (oldin/keyin)

1. **JIT markaziy tekshiruvda hisobga olinmagan.**
   - Oldin: `common.permissions.user_has_perm()` faqat `role.permissions` ni ko'rardi → JIT tasdiqlangach operator admin endpointiga kira olmasdi.
   - Tuzatish: `user_has_perm()` `User.has_perm_code()` ga delegatsiya qilindi (superuser + JIT + rol).
   - Natija: `test_jit_request_approve_grants_admin_1hour` o'tadi.

2. **Autentifikatsiyasiz so'rov 403 qaytarardi (401 emas).**
   - Oldin: DRF `SessionAuthentication` header bermaydi → 403.
   - Tuzatish: `common.authentication.SessionAuthentication401` (`authenticate_header = "Session"`).
   - Natija: T7 uchun to'g'ri **401**.

3. **Mass assignment xavfi (profil).**
   - Oldin: `role`/`is_active` kabi maydonlar qabul qilinishi mumkin edi.
   - Tuzatish: `ProfileUpdateSerializer` faqat `full_name` (oq ro'yxat).
   - Natija: `test_t4_mass_assignment_ignored` — rol o'zgarmaydi.

4. **B5 (JWT) talabi qo'shildi.**
   - Oldin: faqat cookie-session ishlatilgan, JWT yo'q edi.
   - Tuzatish: `common/jwt_utils.py`, `common/authentication.py`, `accounts/views_token.py`;
     access/refresh token, imzo/muddat/issuer tekshiruvi va `token_version` orqali bekor qilish.
   - Natija: 4 ta JWT testi (`test_b5_*`) o'tadi; `logout-all` va parol tiklash eski tokenlarni bekor qiladi.

5. **Demo parollar repozitoriyga tushib qolgan edi.**
   - Oldin: README va `seed_demo.py` da ochiq yozilgan.
   - Tuzatish: `seed_demo` endi `.env` dagi `SEED_ADMIN_PASSWORD`, `SEED_OPERATOR_PASSWORD`,
     `SEED_VIEWER_PASSWORD` dan o'qiydi; README faqat manbani ko'rsatadi; git tarixi tozalandi.
   - Natija: repo va git tarixida real demo parollar yo'q.

6. **Parol tiklash tokeni logga chiqardi.**
   - Oldin: `logger.warning` orqali token yozilardi.
   - Tuzatish: token audit/logdan olib tashlandi, console email backend orqali "xat" sifatida
     yuboriladi (dev); prod'da SMTP.
   - Natija: D2 bajariladi — jurnalda token saqlanmaydi.

---

## 8. Xulosa

- Parol Argon2id bilan, sessiya HttpOnly/SameSite cookie va JWT (access+refresh) bilan, JIT esa
  vaqtga bog'liq ABAC atributi sifatida amalga oshirildi.
- Google OAuth Authorization Code + PKCE, `state`/`nonce` va `id_token` to'liq server tekshiruvi
  bilan yozildi (tayyor auth-servissiz).
- RBAC bazada saqlanadi, har bir endpoint server tomonida `deny by default` bilan tekshiriladi;
  obyekt darajasi (IDOR) va ABAC restart alohida himoyalangan.
- **Cheklovlar:** demo maqsadida `runserver` ishlatiladi; dev rejimida console email backend
  xatni terminalga chiqaradi (token audit jurnalga yozilmaydi), productionda SMTP ishlatiladi;
  JIT muddati sozlamadan olinadi.
- **Yaxshilash:** Redis bilan rate-limit, refresh-token blacklist/rotatsiya kuzatuvi, TOTP secretni
  KMS bilan shifrlash, audit jurnalini append-only saqlash.
