from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import MeView, WeChatLoginView

urlpatterns = [
    path('auth/wechat/', WeChatLoginView.as_view(), name='auth-wechat'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('users/me/', MeView.as_view(), name='users-me'),
]
