from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    """Consistent JSON error envelope: {"detail": ..., "code": ...}."""
    response = exception_handler(exc, context)
    if response is None:
        return response

    data = response.data
    detail = data
    code = getattr(exc, "default_code", "error")

    if isinstance(data, dict) and "detail" in data and len(data) == 1:
        detail = data["detail"]
        if hasattr(data["detail"], "code"):
            code = data["detail"].code

    response.data = {"detail": detail, "code": str(code)}
    return response
