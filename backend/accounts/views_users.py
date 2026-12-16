from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import PermissionDenied
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.utils import log_event
from common.permissions import user_has_perm

from .models import Role, User, UserSession
from .serializers import RoleSerializer, UserSerializer


class UserListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not user_has_perm(request.user, "user.read"):
            raise PermissionDenied("Ruxsat yo'q.")
        qs = User.objects.select_related("role", "group").all()
        paginator = PageNumberPagination()
        paginator.page_size = 50
        page = paginator.paginate_queryset(qs, request)
        return paginator.get_paginated_response(UserSerializer(page, many=True).data)


class UserRoleUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        if not user_has_perm(request.user, "user.role"):
            raise PermissionDenied("Ruxsat yo'q.")
        target = get_object_or_404(User, pk=pk)
        # C5: o'z rolini o'zi oshira olmaydi
        if target.id == request.user.id:
            raise PermissionDenied("O'z rolingizni o'zgartira olmaysiz.")

        role_slug = request.data.get("role")
        role = Role.objects.filter(slug=role_slug).first()
        if role is None:
            return Response({"detail": "Noto'g'ri rol.", "code": "invalid_role"},
                            status=status.HTTP_400_BAD_REQUEST)

        old_role = target.base_role
        target.role = role
        target.save(update_fields=["role", "updated_at"])
        log_event(request, action="user.role_change", resource=f"user:{target.id}",
                  metadata={"target_user": target.email, "old": old_role, "new": role.slug})
        return Response(UserSerializer(target).data)


class UserBlockView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if not user_has_perm(request.user, "user.block"):
            raise PermissionDenied("Ruxsat yo'q.")
        target = get_object_or_404(User, pk=pk)
        if target.id == request.user.id:
            raise PermissionDenied("O'zingizni bloklay olmaysiz.")
        is_active = bool(request.data.get("is_active", False))
        target.is_active = is_active
        target.save(update_fields=["is_active", "updated_at"])
        log_event(request, action="user.block" if not is_active else "user.unblock",
                  resource=f"user:{target.id}", metadata={"target_user": target.email})
        return Response(UserSerializer(target).data)


class UserGroupUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        if not user_has_perm(request.user, "user.role"):
            raise PermissionDenied("Ruxsat yo'q.")
        target = get_object_or_404(User, pk=pk)
        group_id = request.data.get("group")
        if group_id in (None, "", 0, "0"):
            target.group = None
            target.save(update_fields=["group", "updated_at"])
        else:
            from servers.models import ServerGroup

            group = ServerGroup.objects.filter(pk=group_id).first()
            if group is None:
                return Response(
                    {"detail": "Noto'g'ri guruh.", "code": "invalid_group"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            target.group = group
            target.save(update_fields=["group", "updated_at"])
        log_event(
            request,
            action="user.group_change",
            resource=f"user:{target.id}",
            metadata={"target_user": target.email, "group": target.group.name if target.group_id else None},
        )
        return Response(UserSerializer(target).data)


class UserSessionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        is_self = request.user.id == int(pk)
        if not is_self and not user_has_perm(request.user, "user.read"):
            raise PermissionDenied("Ruxsat yo'q.")
        target = get_object_or_404(User, pk=pk)
        sessions = UserSession.objects.filter(user=target, is_active=True)
        data = [
            {
                "id": s.id,
                "session_key": s.session_key[:8] + "…",
                "ip_address": s.ip_address,
                "user_agent": s.user_agent,
                "created_at": s.created_at,
                "last_seen": s.last_seen,
            }
            for s in sessions
        ]
        return Response({"sessions": data})


class RoleListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not (user_has_perm(request.user, "role.read") or user_has_perm(request.user, "user.read")):
            raise PermissionDenied("Ruxsat yo'q.")
        return Response(RoleSerializer(Role.objects.prefetch_related("permissions"), many=True).data)
