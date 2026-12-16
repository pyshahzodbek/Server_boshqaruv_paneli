"""B5: JWT token olish, yangilash va tekshirish endpointlari."""
import jwt
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.utils import log_event
from common.jwt_utils import create_token_pair, decode_token

from .serializers import LoginSerializer, UserSerializer
from .views_auth import perform_login_checks


class TokenObtainView(APIView):
    """Email/parol (+TOTP) bilan JWT access/refresh juftligini olish."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, error = perform_login_checks(request, serializer)
        if error is not None:
            return error

        tokens = create_token_pair(user)
        log_event(request, action="auth.token.issue", resource="auth/token", user=user)
        return Response({"user": UserSerializer(user).data, **tokens})


class TokenRefreshView(APIView):
    """Refresh token bilan yangi access/refresh juftligini beradi (rotation)."""

    permission_classes = [AllowAny]

    def post(self, request):
        refresh = request.data.get("refresh", "")
        if not refresh:
            return Response(
                {"detail": "refresh token yuborilmadi.", "code": "missing_refresh_token"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            payload = decode_token(refresh, expected_type="refresh")
        except jwt.ExpiredSignatureError:
            return Response(
                {"detail": "Refresh token muddati tugagan.", "code": "token_expired"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        except jwt.InvalidTokenError:
            return Response(
                {"detail": "Refresh token yaroqsiz.", "code": "invalid_token"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        User = get_user_model()
        user = User.objects.filter(pk=payload.get("sub")).first()
        if user is None or not user.is_active or payload.get("ver") != user.token_version:
            return Response(
                {"detail": "Token bekor qilingan.", "code": "token_revoked"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if not user.email_verified:
            return Response(
                {"detail": "Email tasdiqlanmagan.", "code": "email_not_verified"},
                status=status.HTTP_403_FORBIDDEN,
            )

        return Response(create_token_pair(user))


class TokenVerifyView(APIView):
    """Access token haqiqiyligini tekshiradi."""

    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("token", "")
        try:
            payload = decode_token(token, expected_type="access")
        except jwt.InvalidTokenError:
            return Response(
                {"detail": "Token yaroqsiz.", "code": "invalid_token"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return Response(
            {"valid": True, "sub": payload.get("sub"), "exp": payload.get("exp")}
        )
