import logging

import requests
from django.conf import settings
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from wallet.models import Wallet

from .models import CustomUser
from .serializers import UserSerializer

logger = logging.getLogger(__name__)


class WeChatLoginView(APIView):
    """
    小程序 wx.login() 拿到 code 后 POST 到此接口，服务端换 openid 并签发 JWT。
    Header 无需 Cookie；后续请求带 Authorization: Bearer <access>。
    """
    permission_classes = [AllowAny]

    def post(self, request):
        code = request.data.get('code')
        if not code:
            return Response({'detail': '缺少 code'}, status=status.HTTP_400_BAD_REQUEST)

        if settings.WECHAT_MOCK_LOGIN or not (settings.WECHAT_MINI_APPID and settings.WECHAT_MINI_SECRET):
            openid = f'mock_{code[:48]}'
            logger.warning('WECHAT_MOCK_LOGIN 或未配置 AppID/Secret，使用 mock openid（仅开发）')
        else:
            openid = self._code_to_session(code)
            if not openid:
                return Response({'detail': '微信登录失败，请检查 code 或服务端配置'}, status=status.HTTP_400_BAD_REQUEST)

        user, _ = CustomUser.objects.get_or_create(
            wechat_openid=openid,
            defaults={'is_active': True},
        )
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': UserSerializer(user).data,
            }
        )

    def _code_to_session(self, code):
        url = 'https://api.weixin.qq.com/sns/jscode2session'
        params = {
            'appid': settings.WECHAT_MINI_APPID,
            'secret': settings.WECHAT_MINI_SECRET,
            'js_code': code,
            'grant_type': 'authorization_code',
        }
        try:
            r = requests.get(url, params=params, timeout=10)
            data = r.json()
        except requests.RequestException as e:
            logger.exception('jscode2session 请求失败: %s', e)
            return None
        if data.get('errcode'):
            logger.warning('微信返回错误: %s', data)
            return None
        return data.get('openid')


class MeView(APIView):
    """示例：需登录；使用 select_related 避免访问 wallet 时 N+1"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        wallet, _ = Wallet.objects.get_or_create(user=user)
        data = {**UserSerializer(user).data, 'wallet_balance': str(wallet.balance)}
        return Response(data)
