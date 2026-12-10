from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from audit.models import AuditLog
from audit.utils import log_event
from common.permissions import user_has_perm

from .models import AccessRequest
from .serializers import AccessRequestSerializer


class AccessRequestViewSet(viewsets.ModelViewSet):
    serializer_class = AccessRequestSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post"]

    def get_queryset(self):
        user = self.request.user
        qs = AccessRequest.objects.select_related("user", "approved_by")
        if user.is_superuser or user.effective_role == "admin":
            return qs
        return qs.filter(user=user)

    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        user = request.user
        if not user_has_perm(user, "access_request.create"):
            raise PermissionDenied("JIT so'rov yuborish uchun ruxsat yo'q.")
        if user.base_role == "admin":
            raise ValidationError("Admin uchun JIT so'rov kerak emas.")
        if user.has_active_jit():
            raise ValidationError("Sizda allaqachon faol JIT huquqi bor.")
        if AccessRequest.objects.filter(user=user, status=AccessRequest.Status.PENDING).exists():
            raise ValidationError("Sizda allaqachon kutilayotgan so'rov bor.")

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = serializer.save(user=user)
        log_event(request, action="jit.request", resource=f"access_request:{obj.id}")
        return Response(self.get_serializer(obj).data, status=201)

    def _require_approver(self, request):
        if not user_has_perm(request.user, "access_request.approve"):
            raise PermissionDenied("Faqat admin tasdiqlay oladi.")

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        self._require_approver(request)
        obj = self.get_object()
        if obj.user_id == request.user.id:
            # C5 / SoD: o'zini o'zi tasdiqlab, huquqini oshira olmaydi
            raise PermissionDenied("O'z JIT so'rovingizni o'zingiz tasdiqlay olmaysiz.")
        if obj.status != AccessRequest.Status.PENDING:
            raise ValidationError("Faqat kutilayotgan so'rovni tasdiqlash mumkin.")
        obj.approve(request.user)
        log_event(
            request,
            action="jit.approve",
            resource=f"access_request:{obj.id}",
            metadata={"target_user": obj.user.email, "expires_at": obj.expires_at.isoformat()},
        )
        return Response(self.get_serializer(obj).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        self._require_approver(request)
        obj = self.get_object()
        if obj.status != AccessRequest.Status.PENDING:
            raise ValidationError("Faqat kutilayotgan so'rovni rad etish mumkin.")
        obj.status = AccessRequest.Status.REJECTED
        obj.save(update_fields=["status"])
        log_event(
            request,
            action="jit.reject",
            resource=f"access_request:{obj.id}",
            result=AuditLog.Result.SUCCESS,
            metadata={"target_user": obj.user.email},
        )
        return Response(self.get_serializer(obj).data)
