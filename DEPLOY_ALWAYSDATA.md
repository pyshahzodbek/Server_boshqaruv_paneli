# Deploy (Alwaysdata)

Alwaysdata'da bitta Python WSGI site ichida Django + React (build) ishlaydi.

## 1) Kodni yuklash
```bash
cd ~
git clone https://github.com/pyshahzodbek/Server_boshqaruv_paneli.git
cd Server_boshqaruv_paneli
python -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
```

## 2) .env
`.env.example` dan `.env` yarating (repo root). Minimal:
- `DJANGO_DEBUG=False`
- `DJANGO_SECRET_KEY=<uzun random>`
- `DJANGO_ALLOWED_HOSTS=<account>.alwaysdata.net`
- `CSRF_TRUSTED_ORIGINS=https://<account>.alwaysdata.net`
- `CORS_ALLOWED_ORIGINS=https://<account>.alwaysdata.net`
- `FRONTEND_URL=https://<account>.alwaysdata.net`
- `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`

DB (Alwaysdata PostgreSQL tavsiya):
- `DB_ENGINE=postgres`
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `DB_HOST` (postgresql-<account>.alwaysdata.net), `DB_PORT=5432`
- yoki `DATABASE_URL=postgresql://...`

Email (Gmail):
- `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`
- `EMAIL_HOST=smtp.gmail.com`, `EMAIL_PORT=587`, `EMAIL_USE_TLS=True`
- `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` (app password) / `DEFAULT_FROM_EMAIL`

## 3) Frontend build + Django
```bash
cd ~/Server_boshqaruv_paneli/frontend
npm install
npm run build
cd ~/Server_boshqaruv_paneli/backend
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

## 4) Alwaysdata panel (Web -> Sites -> Add a site)
- Type: **Python WSGI**
- Application path: `/home/<account>/Server_boshqaruv_paneli/backend/config/wsgi_alwaysdata.py`
- Working directory: `/home/<account>/Server_boshqaruv_paneli/backend`
- Python version: 3.12+ (venv bilan mos)
- Virtualenv directory: `/home/<account>/Server_boshqaruv_paneli/.venv`
- Static files (ixtiyoriy, lekin tavsiya): URL `/static/` -> `/home/<account>/Server_boshqaruv_paneli/backend/staticfiles/`
- Force HTTPS yoqing.

Saqlang va restart qiling. Sayt: `https://<account>.alwaysdata.net`.

Eslatma: Google OAuth ishlatmoqchi bo'lsangiz `GOOGLE_REDIRECT_URI=https://<account>.alwaysdata.net/api/auth/google/callback` va Google Console'da ham shu URI ni qo'shing.
