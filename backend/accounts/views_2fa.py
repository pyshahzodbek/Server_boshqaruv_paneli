import base64
import io

import qrcode
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.utils import log_event

from .models import BackupCode
from .services import (
    generate_backup_codes,
    new_totp_secret,
    totp_provisioning_uri,
    verify_totp_code,
)


class TwoFASetupView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.totp_enabled:
            return Response(
                {"detail": "2FA allaqachon yoqilgan.", "code": "already_enabled"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        secret = new_totp_secret()
        request.session["totp_setup_secret"] = secret
        uri = totp_provisioning_uri(secret, user.email)

        img = qrcode.make(uri)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        qr_b64 = base64.b64encode(buf.getvalue()).decode()

        return Response(
            {
                "secret": secret,
                "otpauth_url": uri,
                "qr_image": f"data:image/png;base64,{qr_b64}",
            }
        )


class TwoFAVerifyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        secret = request.session.get("totp_setup_secret")
        code = str(request.data.get("code", "")).strip()
        if not secret:
            return Response(
                {"detail": "Avval 2FA sozlashni boshlang.", "code": "no_setup"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not verify_totp_code(secret, code):
            return Response(
                {"detail": "Kod noto'g'ri.", "code": "invalid_totp"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.totp_secret = secret
        user.totp_enabled = True
        user.save(update_fields=["totp_secret", "totp_enabled", "updated_at"])

        user.backup_codes.all().delete()
        raw_codes = generate_backup_codes()
        BackupCode.objects.bulk_create(
            [BackupCode(user=user, code_hash=BackupCode.hash_code(c)) for c in raw_codes]
        )
        request.session.pop("totp_setup_secret", None)
        log_event(request, action="2fa.enabled", resource="auth/2fa", user=user)

        return Response({"detail": "2FA yoqildi.", "backup_codes": raw_codes})


class TwoFADisableView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        password = request.data.get("password", "")
        if not user.check_password(password):
            return Response(
                {"detail": "Parol noto'g'ri.", "code": "invalid_password"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.totp_enabled = False
        user.totp_secret = ""
        user.save(update_fields=["totp_enabled", "totp_secret", "updated_at"])
        user.backup_codes.all().delete()
        log_event(request, action="2fa.disabled", resource="auth/2fa", user=user)
        return Response({"detail": "2FA o'chirildi."})
