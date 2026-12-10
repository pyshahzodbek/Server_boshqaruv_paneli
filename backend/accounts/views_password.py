import logging

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditLog
from audit.utils import log_event

from .models import PasswordResetToken, User

logger = logging.getLogger("accounts.password_reset")

GENERIC_MSG = "Agar email mavjud bo'lsa, tiklash havolasi yuborildi."


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user is not None:
            obj, raw = PasswordResetToken.issue(user)
            # A10: javobda token ko'rsatilmaydi. D2: token audit jurnaliga yozilmaydi.
            # Dev'da console email backend xatni terminalga chiqaradi; prod'da SMTP yuboradi.
            ttl = settings.SECURITY["PASSWORD_RESET_TTL_MINUTES"]
            reset_url = f"{settings.FRONTEND_URL}/reset-password?token={raw}"
            message = (
                f"Salom, {user.full_name or user.email}!\n\n"
                f"Parolni tiklash uchun havola ({ttl} daqiqa amal qiladi):\n"
                f"{reset_url}\n\n"
                "Agar siz so'ramagan bo'lsangiz, bu xatni e'tiborsiz qoldiring."
            )
            try:
                send_mail(
                    "Parolni tiklash - Server boshqaruv paneli",
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                )
            except Exception:
                # Xatolik matnida token yo'q; token hech qanday jurnalga yozilmaydi.
                logger.exception("Parol tiklash xatini yuborishda xatolik")
            log_event(request, action="password.reset.request", resource="auth/password",
                      user=user, email=user.email)
        # Email mavjudligini oshkor qilmaydigan bir xil javob
        return Response({"detail": GENERIC_MSG})


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = str(request.data.get("token", "")).strip()
        new_password = request.data.get("new_password", "")

        try:
            validate_password(new_password)
        except DjangoValidationError as exc:
            return Response(
                {"detail": list(exc.messages), "code": "weak_password"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        token_hash = PasswordResetToken.hash_token(token)
        obj = PasswordResetToken.objects.filter(token_hash=token_hash, used=False).first()
        if obj is None or not obj.is_valid():
            return Response(
                {"detail": "Token noto'g'ri yoki muddati o'tgan.", "code": "invalid_token"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = obj.user
        user.set_password(new_password)
        # B5: parol o'zgargach eski JWT'lar ham yaroqsiz bo'ladi
        user.token_version = (user.token_version or 0) + 1
        user.save(update_fields=["password", "token_version", "updated_at"])
        obj.used = True
        obj.save(update_fields=["used"])

        # Xavfsizlik: barcha eski sessiyalarni bekor qilish
        from django.contrib.sessions.models import Session
        from .models import UserSession

        active = UserSession.objects.filter(user=user, is_active=True)
        keys = list(active.values_list("session_key", flat=True))
        Session.objects.filter(session_key__in=keys).delete()
        active.update(is_active=False)

        log_event(request, action="password.reset.confirm", resource="auth/password", user=user)
        return Response({"detail": "Parol yangilandi."})
