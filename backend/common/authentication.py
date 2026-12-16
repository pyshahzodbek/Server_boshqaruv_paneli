import jwt
from django.contrib.auth import get_user_model
from rest_framework.authentication import BaseAuthentication, SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .jwt_utils import decode_token


class TokenExpired(AuthenticationFailed):
    default_detail = "Token muddati tugagan."
    default_code = "token_expired"


class TokenInvalid(AuthenticationFailed):
    default_detail = "Token yaroqsiz."
    default_code = "invalid_token"


class TokenRevoked(AuthenticationFailed):
    default_detail = "Token bekor qilingan."
    default_code = "token_revoked"


class EmailNotVerified(AuthenticationFailed):
    default_detail = "Email tasdiqlanmagan."
    default_code = "email_not_verified"


class SessionAuthentication401(SessionAuthentication):
    """SessionAuthentication, lekin autentifikatsiya bo'lmasa 401 qaytaradi (403 emas).

    Bu 'logout'dan keyin eski cookie bilan so'rov' (T7) uchun 401 beradi.
    """

    def authenticate_header(self, request):
        return "Session"


class JWTAuthentication(BaseAuthentication):
    """B5: `Authorization: Bearer <access_token>` orqali autentifikatsiya."""

    keyword = "Bearer"

    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if not header:
            return None
        parts = header.split()
        if len(parts) != 2 or parts[0].lower() != self.keyword.lower():
            return None

        try:
            payload = decode_token(parts[1], expected_type="access")
        except jwt.ExpiredSignatureError:
            raise TokenExpired()
        except jwt.InvalidTokenError:
            raise TokenInvalid()

        User = get_user_model()
        user = User.objects.filter(pk=payload.get("sub")).first()
        if user is None or not user.is_active:
            raise TokenInvalid()
        if payload.get("ver") != user.token_version:
            raise TokenRevoked()
        if not user.email_verified:
            raise EmailNotVerified()
        return (user, payload)

    def authenticate_header(self, request):
        return self.keyword
