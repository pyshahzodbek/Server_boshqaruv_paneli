"""B5: JWT access/refresh tokenlarini yaratish va tekshirish (HS256)."""
import uuid
from datetime import timedelta

import jwt
from django.conf import settings
from django.utils import timezone


def _base_payload(user, token_type: str, ttl: timedelta) -> dict:
    now = timezone.now()
    return {
        "typ": token_type,
        "sub": str(user.pk),
        "role": user.base_role,
        "ver": user.token_version,
        "iss": settings.JWT_ISSUER,
        "iat": now,
        "exp": now + ttl,
        "jti": uuid.uuid4().hex,
    }


def create_access_token(user) -> str:
    payload = _base_payload(
        user, "access", timedelta(minutes=settings.JWT_ACCESS_TTL_MINUTES)
    )
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user) -> str:
    payload = _base_payload(
        user, "refresh", timedelta(days=settings.JWT_REFRESH_TTL_DAYS)
    )
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_token_pair(user) -> dict:
    return {
        "access": create_access_token(user),
        "refresh": create_refresh_token(user),
        "token_type": "Bearer",
        "expires_in": int(settings.JWT_ACCESS_TTL_MINUTES * 60),
    }


def decode_token(token: str, expected_type: str = "access") -> dict:
    """Imzo, issuer, exp/iat va claimlar majburiyligini tekshiradi."""
    payload = jwt.decode(
        token,
        settings.JWT_SECRET,
        algorithms=[settings.JWT_ALGORITHM],
        issuer=settings.JWT_ISSUER,
        options={"require": ["exp", "iat", "sub", "typ", "jti", "ver"]},
    )
    if payload.get("typ") != expected_type:
        raise jwt.InvalidTokenError("Unexpected token type")
    return payload
