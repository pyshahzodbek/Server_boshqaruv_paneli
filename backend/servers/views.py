from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from audit.models import AuditLog
from audit.utils import log_event
from common.permissions import user_has_perm

from .models import Server, ServerGroup
from .serializers import ServerGroupSerializer, ServerSerializer


def _require(user, codename):
    if not user_has_perm(user, codename):
        raise PermissionDenied("Sizda bu amal uchun ruxsat yo'q.")


class ServerGroupViewSet(viewsets.ModelViewSet):
    queryset = ServerGroup.objects.all()
    serializer_class = ServerGroupSerializer
    permission_classes = [IsAuthenticated]

    def list(self, request, *args, **kwargs):
        _require(request.user, "group.read")
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        _require(request.user, "group.read")
        return super().retrieve(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        _require(request.user, "group.crud")
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        _require(request.user, "group.crud")
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        _require(request.user, "group.crud")
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        _require(request.user, "group.crud")
        return super().destroy(request, *args, **kwargs)


class ServerViewSet(viewsets.ModelViewSet):
    serializer_class = ServerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """C3: obyekt darajasidagi ko'rish doirasi (IDOR himoyasi)."""
        user = self.request.user
        qs = Server.objects.select_related("group").all()
        if user.is_superuser or user.effective_role == "admin":
            return qs
        if user.group_id:
            return qs.filter(group_id=user.group_id)
        return qs.none()

    # ---- CRUD ----
    def list(self, request, *args, **kwargs):
        _require(request.user, "server.read")
        return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        _require(request.user, "server.read")
        return super().retrieve(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        _require(request.user, "server.create")
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        _require(request.user, "server.update")
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        _require(request.user, "server.update")
        return super().partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        _require(request.user, "server.delete")
        return super().destroy(request, *args, **kwargs)

    # ---- ABAC: operator faqat o'z guruhidagi serverni restart qiladi (C4) ----
    @action(detail=True, methods=["post"], url_path="restart")
    def restart(self, request, pk=None):
        _require(request.user, "server.restart")
        server = self.get_object()  # scoped queryset (obyekt darajasi)

        user = request.user
        if user.effective_role != "admin":
            # ABAC qoidasi: rol == operator VA server.group == user.group
            if user.base_role != "operator" or server.group_id != user.group_id:
                log_event(
                    request,
                    action="server.restart.denied",
                    resource=f"server:{server.id}",
                    result=AuditLog.Result.DENIED,
                    metadata={"reason": "abac_group_mismatch"},
                )
                raise PermissionDenied("Faqat o'z guruhingizdagi serverni qayta ishga tushira olasiz.")

        server.status = Server.Status.RUNNING
        server.last_restarted_at = timezone.now()
        server.save(update_fields=["status", "last_restarted_at", "updated_at"])
        log_event(
            request,
            action="server.restart",
            resource=f"server:{server.id}",
            result=AuditLog.Result.SUCCESS,
            metadata={"server": server.name, "group": server.group.name},
        )
        return Response(ServerSerializer(server).data)
