from rest_framework import serializers

from .models import AccessRequest


class AccessRequestSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", read_only=True)
    approved_by_email = serializers.CharField(source="approved_by.email", read_only=True, default="")
    is_currently_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = AccessRequest
        fields = (
            "id",
            "user",
            "user_email",
            "reason",
            "status",
            "requested_at",
            "approved_by",
            "approved_by_email",
            "approved_at",
            "expires_at",
            "duration_minutes",
            "is_currently_active",
        )
        read_only_fields = (
            "user",
            "status",
            "requested_at",
            "approved_by",
            "approved_at",
            "expires_at",
            "duration_minutes",
        )
