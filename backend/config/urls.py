from django.contrib import admin
from django.urls import include, path, re_path

from .views import spa_index

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls_auth")),
    path("api/", include("accounts.urls_users")),
    path("api/", include("servers.urls")),
    path("api/", include("access_requests.urls")),
    path("api/", include("audit.urls")),
    # Frontend SPA (admin/api/static/media dan tashqari hamma yo'l)
    re_path(r"^(?!admin/|api/|static/|media/).*$", spa_index),
]
