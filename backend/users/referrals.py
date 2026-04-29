import logging
from pathlib import Path

import requests
from django.conf import settings
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.utils import timezone

from .models import CustomUser


logger = logging.getLogger(__name__)

REFERRAL_SCENE_PREFIX = 'ref_'
REFERRAL_QR_PAGE = 'pages/login/index'
WECHAT_ACCESS_TOKEN_CACHE_KEY = 'users:wechat-mini-access-token'


def normalize_referral_code(value):
    raw = str(value or '').strip()
    if not raw:
        return ''
    if raw.startswith(REFERRAL_SCENE_PREFIX):
        raw = raw[len(REFERRAL_SCENE_PREFIX):]
    return raw[:24]


def bind_referral_for_new_user(*, user, referral_code):
    code = normalize_referral_code(referral_code)
    if not code or user.referred_by_id or user.is_demo:
        return False

    inviter = CustomUser.objects.filter(invite_code=code, is_active=True).first()
    if not inviter:
        return False
    if inviter.id == user.id or inviter.is_demo or inviter.is_blacklisted:
        return False

    user.referred_by = inviter
    user.referred_at = timezone.now()
    user.save(update_fields=['referred_by', 'referred_at'])
    return True


def _get_wechat_access_token():
    cached = cache.get(WECHAT_ACCESS_TOKEN_CACHE_KEY)
    if cached:
        return cached

    if not settings.WECHAT_MINI_APPID or not settings.WECHAT_MINI_SECRET:
        return ''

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
    token = payload.get('access_token')
    if not token:
        logger.warning('WeChat access token request failed: %s', payload)
        return ''

    cache.set(WECHAT_ACCESS_TOKEN_CACHE_KEY, token, max(int(payload.get('expires_in', 7200)) - 300, 60))
    return token


def get_or_create_referral_qr_url(user):
    if not user.invite_code:
        user.save(update_fields=['invite_code'])

    relative_path = Path('referrals') / f'{user.invite_code}.png'
    storage_path = relative_path.as_posix()
    if default_storage.exists(storage_path):
        return default_storage.url(storage_path)

    token = _get_wechat_access_token()
    if not token:
        return ''

    response = requests.post(
        'https://api.weixin.qq.com/wxa/getwxacodeunlimit',
        params={'access_token': token},
        json={
            'scene': f'{REFERRAL_SCENE_PREFIX}{user.invite_code}',
            'page': REFERRAL_QR_PAGE,
            'check_path': False,
        },
        timeout=getattr(settings, 'WECHAT_API_TIMEOUT_SECONDS', 10),
    )
    content_type = response.headers.get('Content-Type', '')
    if 'application/json' in content_type:
        logger.warning('WeChat referral QR request failed: %s', response.text[:300])
        return ''

    saved_path = default_storage.save(storage_path, ContentFile(response.content))
    return default_storage.url(saved_path)
