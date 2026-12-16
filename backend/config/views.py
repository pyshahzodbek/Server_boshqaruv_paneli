from pathlib import Path

from django.conf import settings
from django.http import FileResponse, HttpResponse


def spa_index(request):
    """React (Vite) build'ni Django orqali xizmat qiladi.

    Frontend build qilingandan keyin `frontend/dist/index.html` mavjud bo'ladi.
    """
    index = Path(settings.BASE_DIR).parent / "frontend" / "dist" / "index.html"
    if index.exists():
        return FileResponse(open(index, "rb"), content_type="text/html; charset=utf-8")
    return HttpResponse(
        "Frontend build topilmadi. `cd frontend && npm install && npm run build` ni bajaring.",
        content_type="text/plain; charset=utf-8",
        status=200,
    )
