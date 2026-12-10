from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls_auth")),
    path("api/", include("accounts.urls_users")),
    path("api/", include("servers.urls")),
    path("api/", include("access_requests.urls")),
    path("api/", include("audit.urls")),
]
