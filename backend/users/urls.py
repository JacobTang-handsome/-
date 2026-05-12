from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    MeView,
    PhoneLoginView,
    PhoneRequestCodeView,
    PlatformSettingsPublicView,
    ReferralMeView,
    WeChatBindView,
    WeChatLoginView,
    WeChatPhoneLoginView,
)

urlpatterns = [
    path('public/platform-settings/', PlatformSettingsPublicView.as_view(), name='public-platform-settings'),
    path('auth/phone/request-code/', PhoneRequestCodeView.as_view(), name='auth-phone-request-code'),
    path('auth/phone/login/', PhoneLoginView.as_view(), name='auth-phone-login'),
    path('auth/wechat/', WeChatLoginView.as_view(), name='auth-wechat'),
    path('auth/wechat-login/', WeChatLoginView.as_view(), name='auth-wechat-login'),
    path('auth/wechat/bind/', WeChatBindView.as_view(), name='auth-wechat-bind'),
    path('auth/wechat/phone-login/', WeChatPhoneLoginView.as_view(), name='auth-wechat-phone-login'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('users/me/', MeView.as_view(), name='users-me'),
    path('referrals/me/', ReferralMeView.as_view(), name='referrals-me'),
]
