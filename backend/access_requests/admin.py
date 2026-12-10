from django.contrib import admin

from .models import AccessRequest


@admin.register(AccessRequest)
class AccessRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "status", "requested_at", "expires_at", "approved_by")
    list_filter = ("status",)
    search_fields = ("user__email",)
