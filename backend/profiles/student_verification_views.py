from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .student_verification import (
    get_student_verification_status,
    send_student_email_code,
    verify_student_email_code,
)


def _client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


class StudentEmailSendCodeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            payload = send_student_email_code(
                email=request.data.get("email"),
                request_ip=_client_ip(request),
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(payload, status=status.HTTP_201_CREATED)


class StudentEmailVerifyCodeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            payload = verify_student_email_code(
                user=request.user,
                email=request.data.get("email"),
                code=request.data.get("code"),
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(payload)


class StudentVerificationStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(get_student_verification_status(request.user))
