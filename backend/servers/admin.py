from django.contrib import admin

from .models import Server, ServerGroup


@admin.register(ServerGroup)
class ServerGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name",)


@admin.register(Server)
class ServerAdmin(admin.ModelAdmin):
    list_display = ("name", "ip_address", "group", "status", "last_restarted_at")
    list_filter = ("status", "group")
    search_fields = ("name", "ip_address")
