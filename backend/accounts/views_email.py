import logging

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.utils import log_event

from .models import EmailVerificationToken, User

logger = logging.getLogger("accounts.email_verification")

GENERIC_MSG = "Agar bu email ro'yxatdan o'tgan bo'lsa, tasdiqlash havolasi yuborildi."


def send_verification_email(request, user) -> bool:
    """Tasdiqlash tokenini yaratadi va emailga yuboradi.

    Token javobda, auditda va loglarda ko'rsatilmaydi; faqat email matnida bo'ladi.
    """
    token_obj, raw = EmailVerificationToken.issue(user)
    ttl = settings.SECURITY["EMAIL_VERIFICATION_TTL_MINUTES"]
    verify_url = f"{settings.FRONTEND_URL}/verify-email?token={raw}"
    message = (
        f"Salom, {user.full_name or user.email}!\n\n"
        f"Email manzilingizni tasdiqlash uchun havola ({ttl} daqiqa amal qiladi):\n"
        f"{verify_url}\n\n"
        "Agar siz ro'yxatdan o'tmagan bo'lsangiz, bu xatni e'tiborsiz qoldiring."
    )
    try:
        send_mail(
            "Emailni tasdiqlash - Server boshqaruv paneli",
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
        )
    except Exception:
        token_obj.used = True
        token_obj.save(update_fields=["used"])
        logger.exception("Email tasdiqlash xatini yuborishda xatolik")
        return False

    EmailVerificationToken.objects.filter(user=user, used=False).exclude(
        pk=token_obj.pk
    ).update(used=True)
    return True


class EmailVerifyView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = str(request.data.get("token", "")).strip()
        if not token:
            return Response(
                {"detail": "Tasdiqlash tokeni yuborilmadi.", "code": "missing_token"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        token_hash = EmailVerificationToken.hash_token(token)
        obj = (
            EmailVerificationToken.objects.select_related("user")
            .filter(token_hash=token_hash, used=False)
            .first()
        )
        if obj is None or not obj.is_valid():
            return Response(
                {"detail": "Token noto'g'ri yoki muddati o'tgan.", "code": "invalid_token"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = obj.user
        if not user.is_active:
            return Response(
                {"detail": "Akkaunt bloklangan.", "code": "account_disabled"},
                status=status.HTTP_403_FORBIDDEN,
            )

        user.email_verified = True
        user.save(update_fields=["email_verified", "updated_at"])
        EmailVerificationToken.objects.filter(user=user, used=False).update(used=True)

        log_event(request, action="email.verified", resource="auth/email", user=user)
        return Response({"detail": "Email tasdiqlandi. Endi tizimga kirishingiz mumkin."})


class EmailResendView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=True).first()

        if user is not None and not user.email_verified:
            latest = (
                EmailVerificationToken.objects.filter(user=user)
                .order_by("-created_at")
                .first()
            )
            cooldown = settings.SECURITY["EMAIL_VERIFICATION_RESEND_SECONDS"]
            can_send = (
                latest is None
                or (timezone.now() - latest.created_at).total_seconds() >= cooldown
            )
            if can_send:
                send_verification_email(request, user)
                log_event(
                    request,
                    action="email.verification.request",
                    resource="auth/email",
                    user=user,
                    email=user.email,
                )

        # Email mavjudligini oshkor qilmaydigan bir xil javob.
        return Response({"detail": GENERIC_MSG})
