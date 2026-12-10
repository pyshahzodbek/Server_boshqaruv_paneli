from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from common.permissions import user_has_perm

from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditLogListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not user_has_perm(request.user, "audit.read"):
            return Response({"detail": "Forbidden", "code": "permission_denied"}, status=403)
        qs = AuditLog.objects.select_related("user").all()
        action = request.query_params.get("action")
        result = request.query_params.get("result")
        if action:
            qs = qs.filter(action=action)
        if result:
            qs = qs.filter(result=result)
        paginator = PageNumberPagination()
        paginator.page_size = 50
        page = paginator.paginate_queryset(qs, request)
        return paginator.get_paginated_response(AuditLogSerializer(page, many=True).data)
