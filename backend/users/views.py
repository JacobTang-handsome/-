import logging

import requests
from django.conf import settings
from django.db.models import Sum
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from wallet.models import Wallet

from .auth_services import (
    build_wechat_bind_token,
    ensure_wechat_binding,
    get_or_create_user_by_phone,
    get_user_by_phone,
    get_user_by_wechat_openid,
    issue_phone_verification_code,
    parse_wechat_bind_token,
    verify_phone_code,
)
from .models import CustomUser, PhoneVerificationCode
from .platform import get_platform_settings, get_public_platform_settings_summary
from .referrals import get_or_create_referral_qr_url
from .serializers import UserSerializer

logger = logging.getLogger(__name__)


def _validate_role(role):
    if role not in {CustomUser.Role.TEACHER, CustomUser.Role.EMPLOYER}:
        raise ValueError('missing or invalid role')
    return role


def _auth_response(user):
    refresh = RefreshToken.for_user(user)
    return Response(
        {
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserSerializer(user).data,
        }
    )


class PlatformSettingsPublicView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response(get_public_platform_settings_summary())


class PhoneRequestCodeView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        phone = request.data.get('phone')
        purpose = (request.data.get('purpose') or PhoneVerificationCode.Purpose.LOGIN).strip()
        platform_settings = get_platform_settings()

        if purpose == PhoneVerificationCode.Purpose.LOGIN and not platform_settings.enable_phone_login:
            return Response(
                {'detail': 'Phone login is currently disabled.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if purpose == PhoneVerificationCode.Purpose.BIND:
            bind_token = request.data.get('bind_token')
            if not bind_token:
                return Response({'detail': 'missing bind_token'}, status=status.HTTP_400_BAD_REQUEST)
            if not platform_settings.enable_wechat_login:
                return Response(
                    {'detail': 'WeChat login is currently disabled.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
            try:
                parse_wechat_bind_token(bind_token)
            except ValueError as exc:
                return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        elif purpose != PhoneVerificationCode.Purpose.LOGIN:
            return Response({'detail': 'invalid purpose'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            _, payload = issue_phone_verification_code(phone=phone, purpose=purpose)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(payload, status=status.HTTP_201_CREATED)


class PhoneLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        platform_settings = get_platform_settings()
        if not platform_settings.enable_phone_login:
            return Response(
                {'detail': 'Phone login is currently disabled.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        phone = request.data.get('phone')
        code = request.data.get('code')
        role = request.data.get('role')
        referral_code = request.data.get('referral_code', '')
        if not phone:
            return Response({'detail': 'missing phone'}, status=status.HTTP_400_BAD_REQUEST)
        if not code:
            return Response({'detail': 'missing code'}, status=status.HTTP_400_BAD_REQUEST)

        existing_user = None
        try:
            existing_user = get_user_by_phone(phone)
            if existing_user is None:
                role = _validate_role(role)
            verify_phone_code(phone=phone, purpose=PhoneVerificationCode.Purpose.LOGIN, code=code)
            user, _ = get_or_create_user_by_phone(
                phone=phone,
                role=existing_user.role if existing_user else role,
                referral_code=referral_code if existing_user is None else '',
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return _auth_response(user)


class WeChatLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        platform_settings = get_platform_settings()
        if not platform_settings.enable_wechat_login:
            return Response(
                {'detail': 'WeChat login is currently disabled.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        code = request.data.get('code')
        role = request.data.get('role')
        referral_code = request.data.get('referral_code', '')
        if not code:
            return Response({'detail': 'missing code'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            role = _validate_role(role)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        if settings.WECHAT_MOCK_LOGIN:
            openid = f'mock_{str(code)[:48]}'
            unionid = ''
            logger.warning('Using mock WeChat openid because WECHAT_MOCK_LOGIN is enabled.')
        else:
            session_payload = self._code_to_session(code)
            if not session_payload or not session_payload.get('openid'):
                return Response({'detail': 'wechat login failed'}, status=status.HTTP_400_BAD_REQUEST)
            openid = session_payload['openid']
            unionid = session_payload.get('unionid', '')

        user = get_user_by_wechat_openid(openid)
        if user:
            if not user.role:
                user.role = role
                user.save(update_fields=['role'])
            return _auth_response(user)

        bind_token = build_wechat_bind_token(openid=openid, role=role, unionid=unionid, referral_code=referral_code)
        return Response(
            {
                'needs_phone_bind': True,
                'bind_token': bind_token,
                'wechat_profile_preview': {
                    'provider': 'wechat_mp',
                    'identifier_suffix': openid[-6:],
                },
            },
            status=status.HTTP_200_OK,
        )

    def _code_to_session(self, code):
        if not (settings.WECHAT_MINI_APPID and settings.WECHAT_MINI_SECRET):
            logger.warning('WeChat login rejected because Mini Program credentials are not configured.')
            return None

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
        return data


class WeChatBindView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        platform_settings = get_platform_settings()
        if not platform_settings.enable_wechat_login:
            return Response(
                {'detail': 'WeChat login is currently disabled.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        bind_token = request.data.get('bind_token')
        phone = request.data.get('phone')
        code = request.data.get('code')
        referral_code = request.data.get('referral_code', '')
        if not bind_token:
            return Response({'detail': 'missing bind_token'}, status=status.HTTP_400_BAD_REQUEST)
        if not phone:
            return Response({'detail': 'missing phone'}, status=status.HTTP_400_BAD_REQUEST)
        if not code:
            return Response({'detail': 'missing code'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            payload = parse_wechat_bind_token(bind_token)
            verify_phone_code(phone=phone, purpose=PhoneVerificationCode.Purpose.BIND, code=code)
            existing_user = get_user_by_phone(phone)
            role = existing_user.role if existing_user else _validate_role(payload.get('role'))
            user, _ = get_or_create_user_by_phone(
                phone=phone,
                role=role,
                referral_code='' if existing_user else (referral_code or payload.get('referral_code', '')),
            )
            ensure_wechat_binding(
                user=user,
                openid=payload['openid'],
                unionid=payload.get('unionid', ''),
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return _auth_response(user)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        wallet = Wallet.objects.filter(user=user).only('balance').first()
        wallet_balance = str(wallet.balance) if wallet else '0.00'
        data = {**UserSerializer(user).data, 'wallet_balance': wallet_balance}
        return Response(data)


class ReferralMeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from transactions.models import ReferralReward

        user = request.user
        if not user.invite_code:
            user.save(update_fields=['invite_code'])

        rewards = ReferralReward.objects.filter(inviter=user, status=ReferralReward.Status.ISSUED)
        total_reward = rewards.aggregate(total=Sum('reward_amount'))['total'] or 0
        recent_rewards = rewards.select_related('invitee', 'order').order_by('-issued_at', '-created_at')[:10]

        qr_code_url = get_or_create_referral_qr_url(user)
        if qr_code_url and qr_code_url.startswith('/'):
            qr_code_url = request.build_absolute_uri(qr_code_url)

        return Response(
            {
                'invite_code': user.invite_code,
                'qr_code_url': qr_code_url,
                'invited_count': user.referred_users.count(),
                'issued_reward_total': str(total_reward),
                'recent_rewards': [
                    {
                        'id': reward.id,
                        'invitee': reward.invitee_id,
                        'invitee_name': reward.invitee.nickname or reward.invitee.phone or '',
                        'order': reward.order_id,
                        'info_fee_amount': str(reward.info_fee_amount),
                        'reward_amount': str(reward.reward_amount),
                        'status': reward.status,
                        'issued_at': reward.issued_at,
                        'created_at': reward.created_at,
                    }
                    for reward in recent_rewards
                ],
            }
        )
