from django.utils.deprecation import MiddlewareMixin

from .models import AuditLog
from .utils import log_event


class AuditMiddleware(MiddlewareMixin):
    """403 (ruxsat rad etildi) javoblarini avtomatik jurnalga yozadi (D1)."""

    def process_response(self, request, response):
        try:
            if (
                request.path.startswith("/api/")
                and response.status_code == 403
                and not getattr(request, "_access_denied_logged", False)
            ):
                log_event(
                    request,
                    action="access.denied",
                    resource=request.path,
                    result=AuditLog.Result.DENIED,
                    metadata={"method": request.method, "status": response.status_code},
                )
                request._access_denied_logged = True
        except Exception:
            pass
        return response
