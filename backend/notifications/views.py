from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import AdminSendSubscribeMessageSerializer, SubscribeConsentReportSerializer
from .services import record_subscribe_consent, send_subscribe_message


class SubscribeConsentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = SubscribeConsentReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rows = record_subscribe_consent(
            user=request.user,
            scene=serializer.validated_data["scene"],
            template_ids=serializer.validated_data["template_ids"],
            result=serializer.validated_data["result"],
        )
        return Response({"count": len(rows)}, status=status.HTTP_201_CREATED)


class AdminSendSubscribeMessageView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        serializer = AdminSendSubscribeMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        log_entry = send_subscribe_message(
            user=payload["user"],
            template_key=payload.get("template_key", ""),
            template_id=payload.get("template_id", ""),
            scene=payload["scene"],
            page=payload.get("page", ""),
            miniprogram_state=payload.get("miniprogram_state", ""),
            raw_data=payload.get("data", {}) or {},
        )
        return Response(
            {
                "id": log_entry.id,
                "template_id": log_entry.template_id,
                "scene": log_entry.scene,
                "errcode": log_entry.errcode,
                "errmsg": log_entry.errmsg,
            }
        )

