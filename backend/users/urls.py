from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    MeView,
    PhoneLoginView,
    PhoneRequestCodeView,
    PlatformSettingsPublicView,
    ReferralBindView,
    ReferralMeView,
    WeChatBindView,
    WeChatLinkView,
    WeChatLoginView,
    WeChatMediaAuditCallbackView,
)

urlpatterns = [
    path('public/platform-settings/', PlatformSettingsPublicView.as_view(), name='public-platform-settings'),
    path('send-code/', PhoneRequestCodeView.as_view(), name='send-code'),
    path('auth/phone/request-code/', PhoneRequestCodeView.as_view(), name='auth-phone-request-code'),
    path('auth/phone/login/', PhoneLoginView.as_view(), name='auth-phone-login'),
    path('auth/wechat/', WeChatLoginView.as_view(), name='auth-wechat'),
    path('auth/wechat-login/', WeChatLoginView.as_view(), name='auth-wechat-login'),
    path('auth/wechat/bind/', WeChatBindView.as_view(), name='auth-wechat-bind'),
    path('auth/wechat/link/', WeChatLinkView.as_view(), name='auth-wechat-link'),
    path('webhooks/wechat/media-audit/', WeChatMediaAuditCallbackView.as_view(), name='wechat-media-audit-webhook'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('users/me/', MeView.as_view(), name='users-me'),
    path('referrals/me/', ReferralMeView.as_view(), name='referrals-me'),
    path('referrals/bind/', ReferralBindView.as_view(), name='referrals-bind'),
]
