from django.conf import settings
from django.contrib.auth import logout
from django.http import JsonResponse
from django.utils import timezone
from django.utils.deprecation import MiddlewareMixin

from .session_utils import touch_session


class SessionTimeoutMiddleware(MiddlewareMixin):
    """B3: harakatsizlik (idle) va absolyut muddat bo'yicha sessiyani tugatish."""

    def process_request(self, request):
        if not hasattr(request, "session") or not hasattr(request, "user"):
            return None
        if not request.user.is_authenticated:
            return None

        now = timezone.now().timestamp()
        login_ts = request.session.get("login_ts")
        last_activity = request.session.get("last_activity_ts")
        idle_limit = settings.SESSION_IDLE_TIMEOUT
        absolute_limit = settings.SESSION_COOKIE_AGE

        expired = False
        if last_activity and (now - last_activity) > idle_limit:
            expired = True
        if login_ts and (now - login_ts) > absolute_limit:
            expired = True

        if expired:
            logout(request)
            request.session.flush()
            return JsonResponse(
                {"detail": "Sessiya muddati tugadi. Qaytadan kiring.", "code": "session_expired"},
                status=401,
            )

        request.session["last_activity_ts"] = now
        touch_session(request)
        return None
