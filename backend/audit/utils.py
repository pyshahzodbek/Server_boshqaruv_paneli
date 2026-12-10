from common.utils import get_client_ip

from .models import AuditLog

_SENSITIVE_KEYS = {"password", "token", "secret", "id_token", "access_token", "refresh_token", "code"}


def _sanitize(metadata: dict) -> dict:
    clean = {}
    for k, v in (metadata or {}).items():
        if k.lower() in _SENSITIVE_KEYS:
            continue
        clean[k] = v
    return clean


def log_event(request, action, resource="", result=AuditLog.Result.SUCCESS,
              user=None, email="", metadata=None):
    """Markaziy audit yozuvchi. Maxfiy maydonlar filtrdan o'tadi (D2)."""
    if user is None and request is not None and getattr(request, "user", None) is not None:
        if request.user.is_authenticated:
            user = request.user
    if not email and user is not None:
        email = getattr(user, "email", "")
    AuditLog.objects.create(
        user=user if (user and getattr(user, "pk", None)) else None,
        email=email or "",
        action=action,
        resource=str(resource),
        result=result,
        ip_address=get_client_ip(request) or None if request is not None else None,
        user_agent=(request.META.get("HTTP_USER_AGENT", "")[:300] if request is not None else ""),
        metadata=_sanitize(metadata or {}),
    )
