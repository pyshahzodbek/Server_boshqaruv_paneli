"""External service helpers: Google OAuth 2.0 (PKCE + OIDC) and TOTP."""
import base64
import hashlib
import secrets
from urllib.parse import urlencode

import jwt
import pyotp
import requests
from django.conf import settings

GOOGLE_AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = {"https://accounts.google.com", "accounts.google.com"}

_jwks_client = jwt.PyJWKClient(GOOGLE_JWKS_URL, cache_keys=True)


# ---------------- PKCE ----------------
def generate_pkce_pair():
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(48)).rstrip(b"=").decode()
    digest = hashlib.sha256(verifier.encode()).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
    return verifier, challenge


def build_google_authorize_url(state: str, nonce: str, code_challenge: str) -> str:
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "nonce": nonce,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "access_type": "online",
        "prompt": "select_account",
    }
    return f"{GOOGLE_AUTH_ENDPOINT}?{urlencode(params)}"


def exchange_code_for_tokens(code: str, code_verifier: str) -> dict:
    resp = requests.post(
        GOOGLE_TOKEN_ENDPOINT,
        data={
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "code": code,
            "code_verifier": code_verifier,
            "grant_type": "authorization_code",
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        },
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


def verify_google_id_token(id_token: str, expected_nonce: str) -> dict:
    """A5: imzo (JWKS), iss, aud, exp, nonce, email_verified tekshiruvi."""
    signing_key = _jwks_client.get_signing_key_from_jwt(id_token)
    claims = jwt.decode(
        id_token,
        signing_key.key,
        algorithms=["RS256"],
        audience=settings.GOOGLE_CLIENT_ID,
        options={"require": ["exp", "iss", "aud", "sub"]},
    )
    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise ValueError("Invalid issuer")
    if not expected_nonce or claims.get("nonce") != expected_nonce:
        raise ValueError("Invalid nonce")
    if not claims.get("email_verified", False):
        raise ValueError("Google email is not verified")
    return claims


# ---------------- TOTP / 2FA ----------------
def new_totp_secret() -> str:
    return pyotp.random_base32()


def totp_provisioning_uri(secret: str, email: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(
        name=email, issuer_name=settings.SECURITY["TOTP_ISSUER"]
    )


def verify_totp_code(secret: str, code: str) -> bool:
    if not secret or not code:
        return False
    return pyotp.TOTP(secret).verify(code, valid_window=1)


def generate_backup_codes(count: int = 8):
    return [f"{secrets.token_hex(2)}-{secrets.token_hex(2)}" for _ in range(count)]
