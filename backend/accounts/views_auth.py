from django.conf import settings
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils.decorators import method_decorator
from django.contrib.auth import authenticate, login, logout
from django.utils import timezone
from datetime import timedelta
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditLog
from audit.utils import log_event
from common.jwt_utils import create_token_pair

from .models import User, UserSession
from .serializers import LoginSerializer, RegisterSerializer, UserSerializer
from .services import verify_totp_code
from .models import BackupCode
from .session_utils import track_session
from .views_email import send_verification_email


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfTokenView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        email_sent = send_verification_email(request, user)
        log_event(
            request,
            action="user.register",
            resource=f"user:{user.id}",
            user=user,
            email=user.email,
            metadata={"email_verification_required": True},
        )
        return Response(
            {
                "detail": "Ro'yxatdan o'tdingiz. Emailingizga tasdiqlash havolasi yuborildi."
                if email_sent
                else "Ro'yxatdan o'tdingiz, lekin email yuborilmadi. Tasdiqlash havolasini qayta yuboring.",
                "code": "email_verification_required",
                "email_sent": email_sent,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


def _totp_or_backup_valid(user, code: str) -> bool:
    if not code:
        return False
    if verify_totp_code(user.totp_secret, code):
        return True
    hashed = BackupCode.hash_code(code)
    bc = user.backup_codes.filter(code_hash=hashed, used=False).first()
    if bc:
        bc.used = True
        bc.save(update_fields=["used"])
        return True
    return False


def perform_login_checks(request, serializer):
    """Login/parol (+TOTP) tekshiruvi. Muvaffaqiyatda (user, None), xatoda (None, Response)."""
    email = serializer.validated_data["email"].strip().lower()
    password = serializer.validated_data["password"]
    totp_code = serializer.validated_data.get("totp_code", "")

    max_attempts = settings.SECURITY["MAX_FAILED_ATTEMPTS"]
    lock_minutes = settings.SECURITY["LOCKOUT_MINUTES"]

    user = User.objects.filter(email__iexact=email).first()

    # A8: bloklangan akkaunt
    if user and user.is_locked:
        log_event(request, action="auth.login.locked", resource="auth",
                  result=AuditLog.Result.DENIED, email=email)
        return None, Response(
            {"detail": "Akkaunt vaqtincha bloklangan. Keyinroq urinib ko'ring.",
             "code": "account_locked"},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    authenticated = authenticate(request, username=email, password=password)
    if user is None or authenticated is None:
        if user is not None:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= max_attempts:
                user.locked_until = timezone.now() + timedelta(minutes=lock_minutes)
                user.failed_login_attempts = 0
            user.save(update_fields=["failed_login_attempts", "locked_until"])
        log_event(request, action="auth.login.failed", resource="auth",
                  result=AuditLog.Result.FAILURE, email=email)
        return None, Response(
            {"detail": "Email yoki parol xato.", "code": "invalid_credentials"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not authenticated.is_active:
        log_event(request, action="auth.login.inactive", resource="auth",
                  result=AuditLog.Result.DENIED, user=authenticated)
        return None, Response(
            {"detail": "Email yoki parol xato.", "code": "invalid_credentials"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not authenticated.email_verified:
        log_event(request, action="auth.login.email_unverified", resource="auth",
                  result=AuditLog.Result.DENIED, user=authenticated)
        return None, Response(
            {"detail": "Emailingiz hali tasdiqlanmagan. Tasdiqlash havolasini qayta yuboring.",
             "code": "email_not_verified"},
            status=status.HTTP_403_FORBIDDEN,
        )

    # A9: 2FA
    if authenticated.totp_enabled:
        if not _totp_or_backup_valid(authenticated, totp_code):
            log_event(request, action="auth.login.totp_required", resource="auth",
                      result=AuditLog.Result.FAILURE, user=authenticated)
            return None, Response(
                {"detail": "Ikki faktorli kod talab qilinadi.", "code": "totp_required"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

    # Muvaffaqiyat: hisoblagichni tozalash
    authenticated.failed_login_attempts = 0
    authenticated.locked_until = None
    authenticated.save(update_fields=["failed_login_attempts", "locked_until"])
    return authenticated, None


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        authenticated, error = perform_login_checks(request, serializer)
        if error is not None:
            return error

        # B2: session fixation oldini olish
        request.session.cycle_key()
        login(request, authenticated)
        request.session["login_ts"] = timezone.now().timestamp()
        request.session["last_activity_ts"] = timezone.now().timestamp()
        track_session(request, authenticated)

        # B5: xohishga ko'ra JWT ham beriladi (session bilan parallel ishlaydi)
        tokens = create_token_pair(authenticated)

        log_event(request, action="auth.login", resource="auth", user=authenticated)
        return Response({"user": UserSerializer(authenticated).data, **tokens})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        key = request.session.session_key
        log_event(request, action="auth.logout", resource="auth", user=request.user)
        if key:
            UserSession.objects.filter(session_key=key).update(is_active=False)
        logout(request)  # server-side sessiyani bekor qiladi (B4)
        return Response({"detail": "Chiqildi."})


class LogoutAllView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from django.contrib.sessions.models import Session

        user = request.user
        active = UserSession.objects.filter(user=user, is_active=True)
        keys = list(active.values_list("session_key", flat=True))
        Session.objects.filter(session_key__in=keys).delete()
        active.update(is_active=False)

        # B5: mavjud barcha JWT'larni ham bekor qilish
        user.token_version = (user.token_version or 0) + 1
        user.save(update_fields=["token_version"])

        log_event(request, action="auth.logout_all", resource="auth", user=user,
                  metadata={"sessions": len(keys)})
        logout(request)
        return Response({"detail": "Barcha qurilmalardan chiqildi."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"user": UserSerializer(request.user).data})

    def patch(self, request):
        from .serializers import ProfileUpdateSerializer

        serializer = ProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"user": UserSerializer(request.user).data})
