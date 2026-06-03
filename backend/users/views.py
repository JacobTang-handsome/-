import logging
import hashlib
import time

import requests
from django.conf import settings
from django.db.models import Sum
from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from wallet.models import Wallet
from transactions.models import RiskEvent
from transactions.services import record_risk_event

from .auth_services import (
    build_wechat_bind_token,
    ensure_wechat_binding,
    get_or_create_user_by_phone,
    get_wechat_phone_number,
    get_user_by_phone,
    get_user_by_wechat_openid,
    issue_phone_verification_code,
    parse_wechat_bind_token,
    set_user_phone_binding,
    verify_phone_code,
)
from .coupons import (
    coupon_kind_label,
    expire_due_coupons,
    grant_first_100_free_coupons,
    issue_coupon,
    recommend_coupon_for_order,
    serialize_coupon,
)
from .models import CustomUser, InvitationBinding, MediaAuditRecord, PhoneVerificationCode, UserCoupon
from .platform import get_platform_settings, get_public_platform_settings_summary
from .referrals import bind_referral_code, ensure_referral_profile, get_or_create_referral_qr_url
from .serializers import UserSerializer
from profiles.models import UserProfile
from .tasks import handle_media_audit_result_task

logger = logging.getLogger(__name__)


def _validate_role(role):
    if role not in {CustomUser.Role.TEACHER, CustomUser.Role.EMPLOYER}:
        raise ValueError('missing or invalid role')
    return role


def _role_label(role):
    return dict(CustomUser.Role.choices).get(role, role or '')


def _assert_role_compatible(user, selected_role):
    if not selected_role:
        return
    selected_role = _validate_role(selected_role)
    if user.role != selected_role:
        raise ValueError(
            f'该手机号已绑定为「{_role_label(user.role)}」身份，不能再绑定为「{_role_label(selected_role)}」。'
        )


def _apply_onboarding_profile(user, *, real_name='', employer_identity=''):
    real_name = str(real_name or '').strip()
    employer_identity = str(employer_identity or '').strip()
    if employer_identity and employer_identity not in {UserProfile.EmployerIdentity.PARENT, UserProfile.EmployerIdentity.STUDENT}:
        raise ValueError('invalid employer_identity')

    profile, _ = UserProfile.objects.get_or_create(user=user)
    update_fields = []
    if real_name and not profile.real_name:
        profile.real_name = real_name
        update_fields.append('real_name')
    if user.role == CustomUser.Role.EMPLOYER:
        if profile.employer_identity and employer_identity and profile.employer_identity != employer_identity:
            raise ValueError(
                f'该手机号已绑定为「{profile.get_employer_identity_display()}」身份，不能再绑定为「{dict(UserProfile.EmployerIdentity.choices).get(employer_identity, employer_identity)}」。'
            )
        if employer_identity and not profile.employer_identity:
            profile.employer_identity = employer_identity
            update_fields.append('employer_identity')
    if update_fields:
        profile.save(update_fields=[*update_fields, 'updated_at'])


def _auth_response(user):
    refresh = RefreshToken.for_user(user)
    return Response(
        {
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserSerializer(user).data,
        }
    )


def _sync_selected_role(user, role):
    role = _validate_role(role)
    if user.role == role:
        return False
    raise ValueError(
        f'该账号已绑定为「{_role_label(user.role)}」身份，不能再绑定为「{_role_label(role)}」。'
    )


def _code_to_wechat_session(code):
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
        response = requests.get(url, params=params, timeout=settings.WECHAT_API_TIMEOUT_SECONDS)
        data = response.json()
    except requests.RequestException as exc:
        logger.exception('jscode2session request failed: %s', exc)
        return None
    if data.get('errcode'):
        logger.warning('WeChat returned an error: %s', data)
        return None
    return data


class PlatformSettingsPublicView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        started_at = time.perf_counter()
        logger.info('platform_settings_view:get start path=%s', request.get_full_path())
        payload = get_public_platform_settings_summary()
        logger.info(
            'platform_settings_view:get done duration_ms=%.2f',
            (time.perf_counter() - started_at) * 1000,
        )
        return Response(payload)


class PhoneRequestCodeView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        phone = request.data.get('phone')
        purpose = (request.data.get('purpose') or PhoneVerificationCode.Purpose.LOGIN).strip()
        platform_settings = get_platform_settings()

        if purpose == PhoneVerificationCode.Purpose.LOGIN and not platform_settings.enable_phone_login:
            return Response(
                {'detail': '当前未开放手机号验证码登录'},
                status=status.HTTP_403_FORBIDDEN,
            )
        if purpose == PhoneVerificationCode.Purpose.BIND:
            bind_token = request.data.get('bind_token')
            if not bind_token:
                return Response({'detail': '缺少绑定凭证，请重新发起微信绑定'}, status=status.HTTP_400_BAD_REQUEST)
            if not platform_settings.enable_wechat_login:
                return Response(
                    {'detail': '当前未开放微信登录'},
                    status=status.HTTP_403_FORBIDDEN,
                )
            try:
                parse_wechat_bind_token(bind_token)
            except ValueError as exc:
                return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        elif purpose != PhoneVerificationCode.Purpose.LOGIN:
            return Response({'detail': '验证码用途不合法'}, status=status.HTTP_400_BAD_REQUEST)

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
                {'detail': '当前未开放手机号验证码登录'},
                status=status.HTTP_403_FORBIDDEN,
            )

        phone = request.data.get('phone')
        code = request.data.get('code')
        role = request.data.get('role')
        referral_code = request.data.get('referral_code', '')
        real_name = request.data.get('real_name', '')
        employer_identity = request.data.get('employer_identity', '')
        if not phone:
            return Response({'detail': '请输入手机号'}, status=status.HTTP_400_BAD_REQUEST)
        if not code:
            return Response({'detail': '请输入验证码'}, status=status.HTTP_400_BAD_REQUEST)

        existing_user = None
        try:
            existing_user = get_user_by_phone(phone)
            if existing_user is None:
                role = _validate_role(role)
            verify_phone_code(phone=phone, purpose=PhoneVerificationCode.Purpose.LOGIN, code=code)
            user, created = get_or_create_user_by_phone(
                phone=phone,
                role=existing_user.role if existing_user else role,
                referral_code=referral_code if existing_user is None else '',
            )
            if existing_user is not None:
                _assert_role_compatible(user, role)
            _apply_onboarding_profile(user, real_name=real_name, employer_identity=employer_identity)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        record_risk_event(
            user=user,
            event_type=RiskEvent.EventType.REGISTER if created else RiskEvent.EventType.LOGIN,
            request=request,
            metadata={'provider': 'phone'},
        )
        return _auth_response(user)


class WeChatLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        platform_settings = get_platform_settings()
        if not platform_settings.enable_wechat_login:
            return Response(
                {'detail': '当前未开放微信登录'},
                status=status.HTTP_403_FORBIDDEN,
            )

        code = request.data.get('code')
        role = request.data.get('role')
        referral_code = request.data.get('referral_code', '')
        if not code:
            return Response({'detail': '请输入验证码'}, status=status.HTTP_400_BAD_REQUEST)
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
                return Response({'detail': '微信登录失败，请重试'}, status=status.HTTP_400_BAD_REQUEST)
            openid = session_payload['openid']
            unionid = session_payload.get('unionid', '')

        user = get_user_by_wechat_openid(openid)
        if user:
            try:
                _assert_role_compatible(user, role)
            except ValueError as exc:
                return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
            record_risk_event(user=user, event_type=RiskEvent.EventType.LOGIN, request=request, metadata={'provider': 'wechat_mp'})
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
        return _code_to_wechat_session(code)


class WeChatPhoneLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        platform_settings = get_platform_settings()
        if not platform_settings.enable_wechat_login:
            return Response(
                {'detail': '当前未开放微信登录'},
                status=status.HTTP_403_FORBIDDEN,
            )

        phone_code = request.data.get('phone_code')
        login_code = request.data.get('login_code')
        bind_token = request.data.get('bind_token')
        role = request.data.get('role')
        referral_code = request.data.get('referral_code', '')
        if not phone_code:
            return Response({'detail': '缺少微信手机号授权，请重新获取'}, status=status.HTTP_400_BAD_REQUEST)

        openid = ''
        unionid = ''
        try:
            phone = get_wechat_phone_number(phone_code)
            if bind_token:
                payload = parse_wechat_bind_token(bind_token)
                openid = payload['openid']
                unionid = payload.get('unionid', '')
                role = payload.get('role')
                referral_code = referral_code or payload.get('referral_code', '')
            elif login_code:
                if settings.WECHAT_MOCK_LOGIN:
                    openid = f'mock_{str(login_code)[:48]}'
                    unionid = ''
                else:
                    session_payload = _code_to_wechat_session(login_code)
                    if not session_payload or not session_payload.get('openid'):
                        return Response({'detail': '微信登录失败，请重试'}, status=status.HTTP_400_BAD_REQUEST)
                    openid = session_payload['openid']
                    unionid = session_payload.get('unionid', '')

            wechat_user = get_user_by_wechat_openid(openid) if openid else None
            phone_user = get_user_by_phone(phone)

            if wechat_user and phone_user and wechat_user.id != phone_user.id:
                return Response(
                    {'detail': '该微信和手机号分别绑定了不同账号，请更换后重试'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            existing_user = wechat_user or phone_user
            created = False
            if existing_user:
                user = existing_user
                _assert_role_compatible(user, role)
                set_user_phone_binding(user, phone)
            else:
                role = _validate_role(role)
                user, created = get_or_create_user_by_phone(
                    phone=phone,
                    role=role,
                    referral_code=referral_code,
                )

            if openid:
                ensure_wechat_binding(user=user, openid=openid, unionid=unionid)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        record_risk_event(
            user=user,
            event_type=RiskEvent.EventType.REGISTER if created else RiskEvent.EventType.LOGIN,
            request=request,
            metadata={'provider': 'wechat_phone'},
        )
        return _auth_response(user)


class WeChatBindView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        platform_settings = get_platform_settings()
        if not platform_settings.enable_wechat_login:
            return Response(
                {'detail': '当前未开放微信登录'},
                status=status.HTTP_403_FORBIDDEN,
            )

        bind_token = request.data.get('bind_token')
        phone = request.data.get('phone')
        code = request.data.get('code')
        referral_code = request.data.get('referral_code', '')
        if not bind_token:
            return Response({'detail': '缺少绑定凭证，请重新发起绑定'}, status=status.HTTP_400_BAD_REQUEST)
        if not phone:
            return Response({'detail': '请输入手机号'}, status=status.HTTP_400_BAD_REQUEST)
        if not code:
            return Response({'detail': '请输入验证码'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            payload = parse_wechat_bind_token(bind_token)
            verify_phone_code(phone=phone, purpose=PhoneVerificationCode.Purpose.BIND, code=code)
            existing_user = get_user_by_phone(phone)
            selected_role = _validate_role(payload.get('role'))
            role = existing_user.role if existing_user else selected_role
            user, created = get_or_create_user_by_phone(
                phone=phone,
                role=role,
                referral_code='' if existing_user else (referral_code or payload.get('referral_code', '')),
            )
            if existing_user is not None:
                _assert_role_compatible(user, selected_role)
            ensure_wechat_binding(
                user=user,
                openid=payload['openid'],
                unionid=payload.get('unionid', ''),
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        record_risk_event(
            user=user,
            event_type=RiskEvent.EventType.REGISTER if created else RiskEvent.EventType.LOGIN,
            request=request,
            metadata={'provider': 'wechat_bind'},
        )
        return _auth_response(user)


class WeChatLinkView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        platform_settings = get_platform_settings()
        if not platform_settings.enable_wechat_login:
            return Response(
                {'detail': '当前未开放微信登录'},
                status=status.HTTP_403_FORBIDDEN,
            )

        code = request.data.get('code')
        if not code:
            return Response({'detail': '请输入验证码'}, status=status.HTTP_400_BAD_REQUEST)

        if settings.WECHAT_MOCK_LOGIN:
            openid = f'mock_{str(code)[:48]}'
            unionid = ''
        else:
            session_payload = _code_to_wechat_session(code)
            if not session_payload or not session_payload.get('openid'):
                return Response({'detail': '微信登录失败，请重试'}, status=status.HTTP_400_BAD_REQUEST)
            openid = session_payload['openid']
            unionid = session_payload.get('unionid', '')

        existing_wechat_user = get_user_by_wechat_openid(openid)
        if existing_wechat_user and existing_wechat_user.id != request.user.id:
            return Response(
                {'detail': '该微信已绑定其他账号'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            ensure_wechat_binding(user=request.user, openid=openid, unionid=unionid)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        record_risk_event(
            user=request.user,
            event_type=RiskEvent.EventType.LOGIN,
            request=request,
            metadata={'provider': 'wechat_link'},
        )
        return _auth_response(request.user)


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
        user = request.user
        profile = ensure_referral_profile(user)
        expire_due_coupons(user=user)
        all_coupons = UserCoupon.objects.filter(
            user=user,
            source_type__in=[
                UserCoupon.SourceType.REFERRAL_BIND_INVITER_20OFF,
                UserCoupon.SourceType.REFERRAL_BIND_INVITEE_50OFF,
                UserCoupon.SourceType.REFERRAL_FIRST_ORDER_INVITER_50OFF,
                UserCoupon.SourceType.SYSTEM_FIRST_100_FREE,
                UserCoupon.SourceType.LAUNCH_FIRST_100_FREE,
            ],
        )
        recent_coupons = all_coupons.select_related('related_invitee', 'related_inviter').order_by('-issued_at', '-id')[:10]

        qr_code_url = get_or_create_referral_qr_url(user)
        if qr_code_url and qr_code_url.startswith('/'):
            qr_code_url = request.build_absolute_uri(qr_code_url)

        return Response(
            {
                'invite_code': profile.invite_code,
                'qrcode_url': qr_code_url,
                'qr_code_url': qr_code_url,
                'is_referral_enabled': profile.is_referral_enabled,
                'invited_count': InvitationBinding.objects.filter(inviter=user).count(),
                'total_coupon_count': all_coupons.count(),
                'unused_coupon_count': all_coupons.filter(status=UserCoupon.Status.UNUSED).count(),
                'used_coupon_count': all_coupons.filter(status=UserCoupon.Status.USED).count(),
                'expired_coupon_count': all_coupons.filter(status=UserCoupon.Status.EXPIRED).count(),
                'recent_coupons': [
                    {
                        **serialize_coupon(coupon),
                        'related_invitee_name': (coupon.related_invitee.nickname or coupon.related_invitee.phone or '') if coupon.related_invitee else '',
                        'related_inviter_name': (coupon.related_inviter.nickname or coupon.related_inviter.phone or '') if coupon.related_inviter else '',
                    }
                    for coupon in recent_coupons
                ],
            }
        )


class ReferralBindView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        invite_code = request.data.get('invite_code') or request.data.get('referral_code') or ''
        source = request.data.get('source') or 'mini_program'
        try:
            binding, created, bind_status = bind_referral_code(
                user=request.user,
                invite_code=invite_code,
                source=source,
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        if binding is None:
            return Response({'status': bind_status, 'bound': False})
        return Response(
            {
                'status': bind_status,
                'bound': True,
                'created': created,
                'inviter': binding.inviter_id,
                'invitee': binding.invitee_id,
                'invite_code': binding.invite_code,
                'source': binding.source,
                'created_at': binding.created_at,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class CouponMeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        expire_due_coupons(user=request.user)
        coupons = UserCoupon.objects.filter(user=request.user).order_by(
            '-issued_at',
            '-id',
        )
        grouped = {'unused': [], 'used': [], 'expired': []}
        for coupon in coupons:
            bucket = coupon.status
            if bucket == UserCoupon.Status.LOCKED:
                bucket = UserCoupon.Status.UNUSED
            if bucket not in grouped:
                continue
            grouped[bucket].append(serialize_coupon(coupon))
        return Response(grouped)


class CouponRecommendView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from transactions.models import MatchOrder

        order_id = request.query_params.get('order_id')
        if not order_id:
            return Response({'detail': 'missing order_id'}, status=status.HTTP_400_BAD_REQUEST)
        order = MatchOrder.objects.filter(pk=order_id).first()
        if not order:
            return Response({'detail': 'order not found'}, status=status.HTTP_404_NOT_FOUND)
        if order.candidate_user_id != request.user.id:
            return Response({'detail': 'only viewer can use coupons on this order'}, status=status.HTTP_403_FORBIDDEN)
        return Response(recommend_coupon_for_order(user=request.user, order=order))


class AdminCouponGrantView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        user_id = request.data.get('user_id')
        coupon_kind = request.data.get('coupon_kind')
        request_id = str(request.data.get('request_id') or '').strip()
        valid_days = int(request.data.get('valid_days') or 90)
        note = str(request.data.get('note') or '').strip()
        if not user_id:
            return Response({'detail': 'missing user_id'}, status=status.HTTP_400_BAD_REQUEST)
        if not request_id:
            return Response({'detail': 'missing request_id'}, status=status.HTTP_400_BAD_REQUEST)
        if coupon_kind not in {
            UserCoupon.CouponKind.FREE,
            UserCoupon.CouponKind.HALF,
            UserCoupon.CouponKind.TWENTY_OFF,
        }:
            return Response({'detail': 'invalid coupon_kind'}, status=status.HTTP_400_BAD_REQUEST)
        user = CustomUser.objects.filter(pk=user_id).first()
        if not user:
            return Response({'detail': 'user not found'}, status=status.HTTP_404_NOT_FOUND)
        coupon, created = issue_coupon(
            user=user,
            coupon_kind=coupon_kind,
            source_type=UserCoupon.SourceType.ADMIN_GRANT,
            source_ref=f'admin:{request_id}',
            grant_note=note or '后台派券',
            valid_days=valid_days,
        )
        return Response(
            {
                'created': created,
                'coupon': serialize_coupon(coupon),
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class AdminGrantFirst100CouponView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        return Response(grant_first_100_free_coupons(actor=request.user))


class WeChatMediaAuditCallbackView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        signature = str(request.query_params.get('signature') or '').strip()
        timestamp = str(request.query_params.get('timestamp') or '').strip()
        nonce = str(request.query_params.get('nonce') or '').strip()
        echostr = str(request.query_params.get('echostr') or '')
        token = str(getattr(settings, 'WECHAT_MSG_PUSH_TOKEN', '') or '').strip()

        if not signature or not timestamp or not nonce or not token:
            return HttpResponse('invalid signature', status=403, content_type='text/plain; charset=utf-8')

        raw = ''.join(sorted([token, timestamp, nonce]))
        digest = hashlib.sha1(raw.encode('utf-8')).hexdigest()
        if digest != signature:
            logger.warning('WeChat media audit webhook signature mismatch.')
            return HttpResponse('invalid signature', status=403, content_type='text/plain; charset=utf-8')

        return HttpResponse(echostr, content_type='text/plain; charset=utf-8')

    def post(self, request):
        payload = request.data if isinstance(request.data, dict) else {}
        trace_id = self._extract_trace_id(payload)
        suggest = self._extract_suggest(payload)
        label = self._extract_label(payload)

        if not trace_id:
            logger.warning('WeChat media audit callback missing trace_id: %s', payload)
            return Response({'success': True})

        record = MediaAuditRecord.objects.filter(trace_id=trace_id).first()
        if record:
            update_fields = ['callback_payload', 'updated_at']
            record.callback_payload = payload
            if label:
                record.label = label
                update_fields.append('label')
            if suggest == 'pass':
                record.audit_status = MediaAuditRecord.AuditStatus.APPROVED
                record.err_msg = ''
                update_fields.extend(['audit_status', 'err_msg'])
            elif suggest == 'risky':
                record.audit_status = MediaAuditRecord.AuditStatus.REJECTED
                record.err_msg = self._extract_error_message(payload) or 'risky'
                update_fields.extend(['audit_status', 'err_msg'])
            record.save(update_fields=list(dict.fromkeys(update_fields)))

        handle_media_audit_result_task.delay(
            trace_id=trace_id,
            suggest=suggest,
            label=label,
            payload=payload,
        )
        return Response({'success': True})

    def _extract_trace_id(self, payload):
        return str(
            payload.get('trace_id')
            or payload.get('TraceId')
            or payload.get('traceId')
            or ''
        ).strip()

    def _extract_suggest(self, payload):
        result = payload.get('result') or {}
        detail = payload.get('detail') or []
        suggest = (
            result.get('suggest')
            or payload.get('suggest')
            or (detail[0].get('suggest') if detail and isinstance(detail[0], dict) else '')
        )
        return str(suggest or '').strip().lower()

    def _extract_label(self, payload):
        result = payload.get('result') or {}
        detail = payload.get('detail') or []
        label = (
            result.get('label')
            or payload.get('label')
            or (detail[0].get('label') if detail and isinstance(detail[0], dict) else '')
        )
        return str(label or '').strip()

    def _extract_error_message(self, payload):
        return str(
            payload.get('err_msg')
            or payload.get('errmsg')
            or payload.get('errMsg')
            or ''
        ).strip()
