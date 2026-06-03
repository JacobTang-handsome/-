import logging
from pathlib import Path

import requests
from django.conf import settings
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from django.utils import timezone

from .models import CustomUser, InvitationBinding, ReferralProfile


logger = logging.getLogger(__name__)

REFERRAL_SCENE_PREFIX = 'ref_'
WECHAT_ACCESS_TOKEN_CACHE_KEY = 'users:wechat-mini-access-token'


def normalize_referral_code(value):
    raw = str(value or '').strip()
    if not raw:
        return ''
    if raw.startswith(REFERRAL_SCENE_PREFIX):
        raw = raw[len(REFERRAL_SCENE_PREFIX):]
    return raw[:24]


def ensure_referral_profile(user):
    if not user.invite_code:
        user.save(update_fields=['invite_code'])

    profile, created = ReferralProfile.objects.get_or_create(
        user=user,
        defaults={'invite_code': user.invite_code},
    )
    if not profile.invite_code:
        profile.invite_code = user.invite_code
        profile.save(update_fields=['invite_code', 'updated_at'])
    if user.invite_code != profile.invite_code:
        user.invite_code = profile.invite_code
        user.save(update_fields=['invite_code'])
    return profile


@transaction.atomic
def bind_referral_code(*, user, invite_code, source='mini_program'):
    code = normalize_referral_code(invite_code)
    if not code:
        raise ValueError('missing invite_code')
    if user.is_demo:
        return None, False, 'demo_ignored'

    existing = InvitationBinding.objects.select_related('inviter').filter(invitee=user).first()
    if existing:
        return existing, False, 'already_bound'
    if user.referred_by_id:
        binding, _ = InvitationBinding.objects.get_or_create(
            invitee=user,
            defaults={
                'inviter': user.referred_by,
                'invite_code': user.referred_by.invite_code or code,
                'source': source or 'legacy',
            },
        )
        return binding, False, 'already_bound'

    profile = ReferralProfile.objects.select_for_update().select_related('user').filter(invite_code=code).first()
    if not profile:
        inviter = CustomUser.objects.filter(invite_code=code, is_active=True).first()
        if not inviter:
            raise ValueError('invalid invite_code')
        profile = ensure_referral_profile(inviter)

    inviter = profile.user
    if inviter.id == user.id:
        raise ValueError('cannot invite yourself')
    if inviter.is_demo or inviter.is_blacklisted or not inviter.is_active:
        raise ValueError('inviter is not eligible')
    if not profile.is_referral_enabled:
        raise ValueError('referral is disabled')

    binding = InvitationBinding.objects.create(
        inviter=inviter,
        invitee=user,
        invite_code=profile.invite_code,
        source=(source or 'mini_program')[:40],
    )
    user.referred_by = inviter
    user.referred_at = timezone.now()
    user.save(update_fields=['referred_by', 'referred_at'])
    from .coupons import issue_referral_bind_coupons

    issue_referral_bind_coupons(binding)
    return binding, True, 'bound'


def bind_referral_for_new_user(*, user, referral_code):
    try:
        _, created, status = bind_referral_code(
            user=user,
            invite_code=referral_code,
            source='register',
        )
    except ValueError:
        return False
    return created or status == 'already_bound'


def _get_wechat_access_token():
    cached = cache.get(WECHAT_ACCESS_TOKEN_CACHE_KEY)
    if cached:
        return cached

    if not settings.WECHAT_MINI_APPID or not settings.WECHAT_MINI_SECRET:
        logger.warning('Referral QR skipped because WeChat Mini Program credentials are not configured.')
        return ''

    try:
        response = requests.get(
            'https://api.weixin.qq.com/cgi-bin/token',
            params={
                'grant_type': 'client_credential',
                'appid': settings.WECHAT_MINI_APPID,
                'secret': settings.WECHAT_MINI_SECRET,
            },
            timeout=getattr(settings, 'WECHAT_API_TIMEOUT_SECONDS', 10),
        )
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.exception('WeChat access token request failed for referral QR: %s', exc)
        return ''

    token = payload.get('access_token')
    if not token:
        safe_payload = {key: value for key, value in payload.items() if key != 'access_token'}
        logger.warning('WeChat access token request failed for referral QR: %s', safe_payload)
        return ''

    cache.set(WECHAT_ACCESS_TOKEN_CACHE_KEY, token, max(int(payload.get('expires_in', 7200)) - 300, 60))
    return token


def get_or_create_referral_qr_url(user):
    profile = ensure_referral_profile(user)
    if profile.qrcode_url:
        return profile.qrcode_url

    relative_path = Path('referrals') / f'{profile.invite_code}.png'
    storage_path = relative_path.as_posix()
    if default_storage.exists(storage_path):
        profile.qrcode_url = default_storage.url(storage_path)
        profile.save(update_fields=['qrcode_url', 'updated_at'])
        return profile.qrcode_url

    token = _get_wechat_access_token()
    if not token:
        return ''

    page = getattr(settings, 'REFERRAL_QR_PAGE', 'pages/invite/landing')
    payload = {
        'scene': profile.invite_code,
        'page': page,
        'width': int(getattr(settings, 'REFERRAL_QR_WIDTH', 430)),
        'check_path': False,
    }
    try:
        response = requests.post(
            'https://api.weixin.qq.com/wxa/getwxacodeunlimit',
            params={'access_token': token},
            json=payload,
            timeout=getattr(settings, 'WECHAT_API_TIMEOUT_SECONDS', 10),
        )
    except requests.RequestException as exc:
        logger.exception('WeChat referral QR request failed user_id=%s page=%s: %s', user.id, page, exc)
        return ''

    content_type = response.headers.get('Content-Type', '')
    if 'application/json' in content_type:
        try:
            error_payload = response.json()
        except ValueError:
            error_payload = {'raw': response.text[:300]}
        logger.warning(
            'WeChat referral QR request returned JSON error user_id=%s page=%s payload=%s',
            user.id,
            page,
            error_payload,
        )
        return ''
    if not response.content:
        logger.warning('WeChat referral QR response was empty user_id=%s page=%s', user.id, page)
        return ''

    try:
        saved_path = default_storage.save(storage_path, ContentFile(response.content))
        profile.qrcode_url = default_storage.url(saved_path)
        profile.save(update_fields=['qrcode_url', 'updated_at'])
    except Exception as exc:
        logger.exception('Saving referral QR failed user_id=%s path=%s: %s', user.id, storage_path, exc)
        return ''
    return profile.qrcode_url
