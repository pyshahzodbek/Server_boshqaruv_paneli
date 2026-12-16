"""
Django settings for the Server Management Panel project.
"""
from pathlib import Path
import os

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Root .env (one level above backend/) is used for local runs.
load_dotenv(BASE_DIR.parent / ".env")
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "insecure-dev-key-change-me")
DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = [h.strip() for h in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # third party
    "rest_framework",
    "corsheaders",
    # local
    "accounts",
    "servers",
    "access_requests",
    "audit",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "audit.middleware.AuditMiddleware",
    "accounts.middleware.SessionTimeoutMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ===== Database: PostgreSQL (asosiy) + SQLite (fallback) =====
# DB_ENGINE=postgres  -> PostgreSQL majburiy
# DB_ENGINE=sqlite    -> SQLite majburiy
# DB_ENGINE=auto/unset-> PostgreSQL mavjud bo'lsa u, aks holda SQLite (avtomatik fallback)
DB_ENGINE = os.getenv("DB_ENGINE", "auto").strip().lower()
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()


def _postgres_reachable() -> bool:
    """PostgreSQL'ga haqiqiy ulanishni tekshiradi (port emas, baza+login ham)."""
    try:
        import psycopg

        conn = psycopg.connect(
            host=DB_HOST,
            port=int(DB_PORT),
            dbname=os.getenv("POSTGRES_DB", "server_panel"),
            user=os.getenv("POSTGRES_USER", "server_panel"),
            password=os.getenv("POSTGRES_PASSWORD", ""),
            connect_timeout=2,
        )
        conn.close()
        return True
    except Exception:
        return False


def _db_from_url(url: str) -> dict:
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    if scheme.startswith("postgres"):
        return {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": (parsed.path or "").lstrip("/"),
            "USER": parsed.username or "",
            "PASSWORD": parsed.password or "",
            "HOST": parsed.hostname or "",
            "PORT": str(parsed.port or 5432),
            "OPTIONS": {"sslmode": os.getenv("DB_SSLMODE", "prefer")},
        }
    if scheme.startswith("sqlite"):
        return {"ENGINE": "django.db.backends.sqlite3", "NAME": parsed.path or str(BASE_DIR / "db.sqlite3")}
    raise ValueError(f"Unsupported DATABASE_URL scheme: {parsed.scheme}")


if DATABASE_URL and DB_ENGINE in ("auto", "postgres"):
    DATABASES = {"default": _db_from_url(DATABASE_URL)}
elif DB_ENGINE == "sqlite":
    _use_sqlite = True
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
elif DB_ENGINE == "postgres":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("POSTGRES_DB", "server_panel"),
            "USER": os.getenv("POSTGRES_USER", "server_panel"),
            "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
            "HOST": DB_HOST,
            "PORT": DB_PORT,
        }
    }
else:  # auto
    if _postgres_reachable():
        DATABASES = {
            "default": {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": os.getenv("POSTGRES_DB", "server_panel"),
                "USER": os.getenv("POSTGRES_USER", "server_panel"),
                "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
                "HOST": DB_HOST,
                "PORT": DB_PORT,
            }
        }
    else:
        DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    {"NAME": "accounts.validators.ComplexityValidator"},
]

# Argon2id first (A2). cost/parallelism tunable via env.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
FRONTEND_DIST = BASE_DIR.parent / "frontend" / "dist"
STATICFILES_DIRS = [p for p in [FRONTEND_DIST / "assets"] if p.exists()]
WHITENOISE_ROOT = FRONTEND_DIST if FRONTEND_DIST.exists() else None
STORAGES = {
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# Reverse proxy (Render/Railway/Nginx) HTTPS terminatsiyasi uchun
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ===== Sessions & cookies (B1-B4) =====
SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
# B1: production (DEBUG=False) da standart Secure=True. Local HTTP (localhost) uchun
# .env da SESSION_COOKIE_SECURE=False qilib qo'yiladi, aks holda brauzer cookie yubormaydi.
SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", not DEBUG)
SESSION_COOKIE_AGE = env_int("SESSION_COOKIE_AGE", 3600)
SESSION_SAVE_EVERY_REQUEST = True
SESSION_IDLE_TIMEOUT = env_int("SESSION_IDLE_TIMEOUT", 900)  # sekund

# ===== CSRF =====
CSRF_COOKIE_HTTPONLY = False  # frontend X-CSRFToken o'qishi uchun
CSRF_COOKIE_SAMESITE = os.getenv("CSRF_COOKIE_SAMESITE", "Lax")
# B1: CSRF cookie ham production'da Secure bo'ladi (DEBUG=False default True).
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", not DEBUG)
_default_csrf_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()] or _default_csrf_origins

# ===== CORS =====
_default_cors_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
CORS_ALLOWED_ORIGINS = [o.strip() for o in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()] or _default_cors_origins
CORS_ALLOW_CREDENTIALS = True

# ===== Email (A10) =====
# Dev: console backend "xat"ni terminalga chiqaradi. Token audit jurnalga (AuditLog)
# yozilmaydi; faqat xat matnida bo'ladi. Prod: SMTP backend ishlatiladi.
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = env_int("EMAIL_PORT", 587)
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "no-reply@panel.local")

# ===== DRF: deny by default (C2) =====
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "common.authentication.JWTAuthentication",
        "common.authentication.SessionAuthentication401",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "EXCEPTION_HANDLER": "common.exceptions.api_exception_handler",
}

# ===== Project security settings =====
SECURITY = {
    "MAX_FAILED_ATTEMPTS": env_int("MAX_FAILED_ATTEMPTS", 5),
    "LOCKOUT_MINUTES": env_int("LOCKOUT_MINUTES", 15),
    "JIT_DURATION_MINUTES": env_int("JIT_DURATION_MINUTES", 60),
    "PASSWORD_RESET_TTL_MINUTES": env_int("PASSWORD_RESET_TTL_MINUTES", 15),
    "EMAIL_VERIFICATION_TTL_MINUTES": env_int("EMAIL_VERIFICATION_TTL_MINUTES", 1440),
    "EMAIL_VERIFICATION_RESEND_SECONDS": env_int("EMAIL_VERIFICATION_RESEND_SECONDS", 60),
    "TOTP_ISSUER": os.getenv("TOTP_ISSUER", "ServerPanel"),
}

# ===== JWT (B5) =====
# Access token qisqa muddatli, refresh token uzoqroq. Imzo HS256, issuer tekshiriladi.
JWT_SECRET = os.getenv("JWT_SECRET") or SECRET_KEY
JWT_ISSUER = os.getenv("JWT_ISSUER", "server-panel")
JWT_ALGORITHM = "HS256"
JWT_ACCESS_TTL_MINUTES = env_int("JWT_ACCESS_TTL_MINUTES", 15)
JWT_REFRESH_TTL_DAYS = env_int("JWT_REFRESH_TTL_DAYS", 7)

# ===== Google OAuth =====
GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/api/auth/google/callback")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

# ===== Logging =====
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {"format": "[{asctime}] {levelname} {name}: {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "verbose"},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
}
