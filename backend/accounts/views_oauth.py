import secrets

from django.conf import settings
from django.contrib.auth import login
from django.http import JsonResponse
from django.shortcuts import redirect
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from audit.models import AuditLog
from audit.utils import log_event

from .models import Role, User
from .services import (
    build_google_authorize_url,
    exchange_code_for_tokens,
    generate_pkce_pair,
    verify_google_id_token,
)
from .session_utils import track_session


def _configured() -> bool:
    return bool(settings.GOOGLE_CLIENT_ID) and "your-client-id" not in settings.GOOGLE_CLIENT_ID


class GoogleStartView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if not _configured():
            return JsonResponse(
                {"detail": "Google OAuth sozlanmagan (.env).", "code": "google_not_configured"},
                status=503,
            )
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)
        verifier, challenge = generate_pkce_pair()
        request.session["google_state"] = state
        request.session["google_nonce"] = nonce
        request.session["google_verifier"] = verifier
        request.session.save()
        return redirect(build_google_authorize_url(state, nonce, challenge))


class GoogleCallbackView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        sess_state = request.session.pop("google_state", None)
        sess_nonce = request.session.pop("google_nonce", None)
        verifier = request.session.pop("google_verifier", None)

        state = request.GET.get("state", "")
        # A6: state tekshiruvi (CSRF). T8: state yo'q yoki mos emas -> rad etiladi
        if not state or not sess_state or not secrets.compare_digest(state, sess_state):
            log_event(request, action="oauth.state_mismatch", resource="auth/google",
                      result=AuditLog.Result.DENIED)
            return JsonResponse(
                {"detail": "Noto'g'ri yoki yo'q state parametri.", "code": "invalid_state"},
                status=400,
            )

        if request.GET.get("error"):
            return JsonResponse(
                {"detail": "Google rad etdi.", "error": request.GET.get("error"), "code": "oauth_denied"},
                status=400,
            )

        code = request.GET.get("code", "")
        if not code or not verifier:
            return JsonResponse({"detail": "code yo'q.", "code": "missing_code"}, status=400)

        try:
            tokens = exchange_code_for_tokens(code, verifier)
            id_token = tokens.get("id_token", "")
            claims = verify_google_id_token(id_token, sess_nonce)
        except Exception as exc:  # noqa: BLE001
            log_event(request, action="oauth.token_invalid", resource="auth/google",
                      result=AuditLog.Result.DENIED, metadata={"error": str(exc)[:200]})
            return JsonResponse(
                {"detail": "id_token tekshiruvdan o'tmadi.", "code": "invalid_id_token"},
                status=400,
            )

        sub = claims.get("sub")
        email = (claims.get("email") or "").strip().lower()
        name = claims.get("name", "")
        if not sub or not email:
            return JsonResponse({"detail": "Token'da email/sub yo'q.", "code": "invalid_claims"}, status=400)

        user = User.objects.filter(google_sub=sub).first()
        if user is None:
            existing = User.objects.filter(email__iexact=email).first()
            if existing is not None:
                # A7: faqat tasdiqlangan email bilan bog'lash (verify bosqichida email_verified tekshirilgan)
                if existing.google_sub and existing.google_sub != sub:
                    log_event(request, action="oauth.link_conflict", resource="auth/google",
                              result=AuditLog.Result.DENIED, user=existing)
                    return JsonResponse(
                        {"detail": "Bu email boshqa Google akkauntga bog'langan.",
                         "code": "account_linked_elsewhere"},
                        status=409,
                    )
                existing.google_sub = sub
                existing.email_verified = True
                existing.save(update_fields=["google_sub", "email_verified", "updated_at"])
                user = existing
            else:
                viewer = Role.objects.filter(slug="viewer").first()
                user = User.objects.create_user(
                    email=email,
                    password=secrets.token_urlsafe(32),
                    full_name=name,
                    role=viewer,
                    email_verified=True,
                    google_sub=sub,
                )

        if not user.is_active:
            return JsonResponse({"detail": "Akkaunt bloklangan.", "code": "account_disabled"}, status=403)

        request.session.cycle_key()  # B2
        login(request, user)
        request.session["login_ts"] = timezone.now().timestamp()
        request.session["last_activity_ts"] = timezone.now().timestamp()
        track_session(request, user)
        log_event(request, action="auth.login.google", resource="auth/google", user=user)

        return redirect(f"{settings.FRONTEND_URL}/?login=google")
