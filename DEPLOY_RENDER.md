# Deploy (Render Blueprint)

1. GitHub'ga push qiling (repo public yoki Render'ga ulangan bo'lsin).
2. Render -> New -> Blueprint -> shu reponi tanlang (`render.yaml`).
3. Deploydan keyin env'larni to'g'rilang:
   - Backend: `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `CORS_ALLOWED_ORIGINS`, `FRONTEND_URL` ni frontend URL ga moslang.
   - Frontend: `VITE_API_BASE_URL` ni backend URL ga moslang (`https://<backend>.onrender.com/api`).
4. Backend shell: `python manage.py createsuperuser` (yoki `seed_demo`).
5. Gmail uchun `EMAIL_*` va Google OAuth uchun `GOOGLE_*` env'larni Render dashboardda kiriting.

Eslatma: Render free web service uxlaydi (cold start). Tekin doimiy hosting uchun Railway/Fly.io variantlari ham bor, lekin bu repo uchun eng tez yo'l Render Blueprint.
