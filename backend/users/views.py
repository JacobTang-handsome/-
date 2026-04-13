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
    permission_classes = [AllowAny]

    def post(self, request):
        code = request.data.get('code')
        role = request.data.get('role')
        if not code:
            return Response({'detail': 'missing code'}, status=status.HTTP_400_BAD_REQUEST)
        if role not in {CustomUser.Role.TEACHER, CustomUser.Role.EMPLOYER}:
            return Response({'detail': 'missing or invalid role'}, status=status.HTTP_400_BAD_REQUEST)

        if settings.WECHAT_MOCK_LOGIN or not (settings.WECHAT_MINI_APPID and settings.WECHAT_MINI_SECRET):
            openid = f'mock_{code[:48]}'
            logger.warning('Using mock WeChat openid because the real Mini Program config is missing.')
        else:
            openid = self._code_to_session(code)
            if not openid:
                return Response({'detail': 'wechat login failed'}, status=status.HTTP_400_BAD_REQUEST)

        user, created = CustomUser.objects.get_or_create(
            wechat_openid=openid,
            defaults={'is_active': True, 'role': role},
        )
        if created:
            user.nickname = '新用户'
            user.save(update_fields=['nickname'])

        if not user.role:
            user.role = role
            user.save(update_fields=['role'])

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
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
        except requests.RequestException as exc:
            logger.exception('jscode2session request failed: %s', exc)
            return None
        if data.get('errcode'):
            logger.warning('WeChat returned an error: %s', data)
            return None
        return data.get('openid')


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        wallet, _ = Wallet.objects.get_or_create(user=user)
        data = {**UserSerializer(user).data, 'wallet_balance': str(wallet.balance)}
        return Response(data)
