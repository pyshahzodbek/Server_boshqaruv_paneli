from django.utils import timezone

from common.utils import get_client_ip

from .models import UserSession


def track_session(request, user):
    """Login paytida faol sessiyani qayd etish (B4)."""
    if not request.session.session_key:
        request.session.save()
    UserSession.objects.update_or_create(
        session_key=request.session.session_key,
        defaults={
            "user": user,
            "ip_address": get_client_ip(request) or None,
            "user_agent": request.META.get("HTTP_USER_AGENT", "")[:300],
            "is_active": True,
            "last_seen": timezone.now(),
        },
    )


def touch_session(request):
    key = getattr(request.session, "session_key", None)
    if key:
        UserSession.objects.filter(session_key=key).update(last_seen=timezone.now())
