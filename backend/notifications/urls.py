from django.urls import path

from .views import AdminSendSubscribeMessageView, SubscribeConsentView

urlpatterns = [
    path("subscribe-consent/", SubscribeConsentView.as_view(), name="subscribe-consent"),
    path("test-send/", AdminSendSubscribeMessageView.as_view(), name="subscribe-test-send"),
]

