from django.urls import path

from .student_verification_views import (
    StudentEmailSendCodeView,
    StudentEmailVerifyCodeView,
    StudentVerificationStatusView,
)


urlpatterns = [
    path("send-code/", StudentEmailSendCodeView.as_view(), name="student-verification-send-code"),
    path("verify-code/", StudentEmailVerifyCodeView.as_view(), name="student-verification-verify-code"),
    path("status/", StudentVerificationStatusView.as_view(), name="student-verification-status"),
]
