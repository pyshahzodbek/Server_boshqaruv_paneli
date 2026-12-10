from rest_framework import serializers

from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True, default="")

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "timestamp",
            "user_email",
            "email",
            "action",
            "resource",
            "result",
            "ip_address",
            "user_agent",
            "metadata",
        )
