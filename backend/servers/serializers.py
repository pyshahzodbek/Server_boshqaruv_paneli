from rest_framework import serializers

from .models import Server, ServerGroup


class ServerGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServerGroup
        fields = ("id", "name", "description")


class ServerSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)

    class Meta:
        model = Server
        fields = (
            "id",
            "name",
            "ip_address",
            "group",
            "group_name",
            "status",
            "description",
            "last_restarted_at",
            "created_at",
        )
        read_only_fields = ("status", "last_restarted_at", "created_at")
