import hashlib
import hmac
import json
import logging
import random
from datetime import datetime, timedelta, timezone as datetime_timezone

import requests
from django.conf import settings
from django.core.cache import cache
from django.core import signing
from django.db import transaction
from django.utils import timezone

from .models import CustomUser, PhoneVerificationCode, UserLoginBinding
from .referrals import bind_referral_for_new_user


logger = logging.getLogger(__name__)

PHONE_CODE_TTL_SECONDS = 300
PHONE_CODE_RESEND_SECONDS = 60
PHONE_CODE_MAX_ATTEMPTS = 5
WECHAT_BIND_TOKEN_TTL_SECONDS = 600
WECHAT_BIND_TOKEN_SALT = 'users.wechat-bind'
WECHAT_ACCESS_TOKEN_CACHE_KEY = 'users:wechat-mini-access-token'
TENCENT_SMS_SERVICE = 'sms'
TENCENT_SMS_ACTION = 'SendSms'


def normalize_phone(phone):
    digits = ''.join(ch for ch in str(phone or '') if ch.isdigit())
    if len(digits) != 11 or not digits.startswith('1'):
        raise ValueError('invalid phone number')
    return digits


def mask_phone(phone):
    normalized = normalize_phone(phone)
    return f'{normalized[:3]}****{normalized[-4:]}'


def _hash_phone_code(code):
    base = f'{settings.SECRET_KEY}:{code}'
    return hashlib.sha256(base.encode('utf-8')).hexdigest()


def _generate_phone_code():
    return f'{random.randint(0, 999999):06d}'


def _build_sms_template_params(code, *, purpose):
    token_values = {
        'code': code,
        'ttl_minutes': str(max(PHONE_CODE_TTL_SECONDS // 60, 1)),
        'ttl_seconds': str(PHONE_CODE_TTL_SECONDS),
        'purpose': purpose,
    }
    params = []
    for token in getattr(settings, 'TENCENT_SMS_TEMPLATE_PARAMS', ['code', 'ttl_minutes']):
        params.append(token_values.get(str(token).strip(), str(token).strip()))
    return params


def _format_e164_cn_phone(phone):
    return f'+86{normalize_phone(phone)}'


def _hmac_sha256(key, message):
    return hmac.new(key, message.encode('utf-8'), hashlib.sha256).digest()


def _build_tencentcloud_authorization(*, payload, timestamp, host):
    secret_id = settings.TENCENT_SMS_SECRET_ID
    secret_key = settings.TENCENT_SMS_SECRET_KEY
    if not secret_id or not secret_key:
        raise ValueError('Tencent Cloud SMS credentials are not configured.')

    canonical_request = '\n'.join(
        [
            'POST',
            '/',
            '',
            f'content-type:application/json; charset=utf-8\nhost:{host}\nx-tc-action:{TENCENT_SMS_ACTION.lower()}\n',
            'content-type;host;x-tc-action',
            hashlib.sha256(payload.encode('utf-8')).hexdigest(),
        ]
    )
    credential_date = datetime.fromtimestamp(timestamp, tz=datetime_timezone.utc).strftime('%Y-%m-%d')
    credential_scope = f'{credential_date}/{TENCENT_SMS_SERVICE}/tc3_request'
    string_to_sign = '\n'.join(
        [
            'TC3-HMAC-SHA256',
            str(timestamp),
            credential_scope,
            hashlib.sha256(canonical_request.encode('utf-8')).hexdigest(),
        ]
    )
    secret_date = _hmac_sha256(('TC3' + secret_key).encode('utf-8'), credential_date)
    secret_service = _hmac_sha256(secret_date, TENCENT_SMS_SERVICE)
    secret_signing = _hmac_sha256(secret_service, 'tc3_request')
    signature = hmac.new(secret_signing, string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()

    return (
        'TC3-HMAC-SHA256 '
        f'Credential={secret_id}/{credential_scope}, '
        'SignedHeaders=content-type;host;x-tc-action, '
        f'Signature={signature}'
    )


def send_tencentcloud_sms(phone, code, *, purpose):
    if not settings.TENCENT_SMS_SDK_APP_ID:
        raise ValueError('Tencent Cloud SMS app id is not configured.')
    if not settings.TENCENT_SMS_SIGN_NAME:
        raise ValueError('Tencent Cloud SMS sign name is not configured.')
    if not settings.TENCENT_SMS_TEMPLATE_ID:
        raise ValueError('Tencent Cloud SMS template id is not configured.')

    is_international = bool(getattr(settings, 'TENCENT_SMS_IS_INTERNATIONAL', False))
    if is_international:
        request_body = {
            'PhoneNumberSet': [_format_e164_cn_phone(phone)],
            'SmsSdkAppId': settings.TENCENT_SMS_SDK_APP_ID,
            'SignName': settings.TENCENT_SMS_SIGN_NAME,
            'TemplateId': settings.TENCENT_SMS_TEMPLATE_ID,
            'TemplateParamSet': _build_sms_template_params(code, purpose=purpose),
        }
    else:
        request_body = {
            'PhoneNumberSet': [_format_e164_cn_phone(phone)],
            'SmsSdkAppId': settings.TENCENT_SMS_SDK_APP_ID,
            'SignName': settings.TENCENT_SMS_SIGN_NAME,
            'TemplateId': settings.TENCENT_SMS_TEMPLATE_ID,
            'TemplateParamSet': _build_sms_template_params(code, purpose=purpose),
        }

    payload = json.dumps(request_body, separators=(',', ':'), ensure_ascii=False)
    timestamp = int(timezone.now().timestamp())
    endpoint = settings.TENCENT_SMS_ENDPOINT or 'sms.tencentcloudapi.com'
    headers = {
        'Authorization': _build_tencentcloud_authorization(payload=payload, timestamp=timestamp, host=endpoint),
        'Content-Type': 'application/json; charset=utf-8',
        'Host': endpoint,
        'X-TC-Action': TENCENT_SMS_ACTION,
        'X-TC-Timestamp': str(timestamp),
        'X-TC-Version': settings.TENCENT_SMS_API_VERSION,
        'X-TC-Region': settings.TENCENT_SMS_REGION,
    }

    try:
        response = requests.post(f'https://{endpoint}', data=payload.encode('utf-8'), headers=headers, timeout=10)
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.exception('Tencent Cloud SMS request failed: %s', exc)
        raise ValueError('SMS sending failed.') from exc

    response_payload = data.get('Response') or {}
    if response_payload.get('Error'):
        logger.warning('Tencent Cloud SMS returned an error: %s', response_payload)
        raise ValueError('SMS sending failed.')

    status_set = response_payload.get('SendStatusSet') or []
    failed_statuses = [item for item in status_set if item.get('Code') and item.get('Code') != 'Ok']
    if failed_statuses:
        logger.warning('Tencent Cloud SMS send status failed: %s', failed_statuses)
        raise ValueError('SMS sending failed.')

    logger.info('Tencent Cloud SMS sent to %s for %s, request_id=%s', mask_phone(phone), purpose, response_payload.get('RequestId', ''))


def send_phone_verification_code(phone, code, *, purpose):
    backend = (getattr(settings, 'SMS_DELIVERY_BACKEND', '') or 'console').strip().lower()
    if backend == 'console':
        logger.warning('Phone verification code for %s (%s): %s', phone, purpose, code)
        return
    if backend == 'tencentcloud':
        send_tencentcloud_sms(phone, code, purpose=purpose)
        return

    raise ValueError(f'unsupported sms backend: {backend}')


def issue_phone_verification_code(*, phone, purpose, metadata=None):
    normalized_phone = normalize_phone(phone)
    now = timezone.now()
    latest = (
        PhoneVerificationCode.objects.filter(phone=normalized_phone, purpose=purpose, consumed_at__isnull=True)
        .order_by('-created_at')
        .first()
    )

    if latest and latest.last_sent_at and (now - latest.last_sent_at).total_seconds() < PHONE_CODE_RESEND_SECONDS:
        raise ValueError('Please wait before requesting another verification code.')

    code = _generate_phone_code()
    expires_at = now + timedelta(seconds=PHONE_CODE_TTL_SECONDS)
    payload = metadata or {}

    if latest and latest.expires_at > now:
        latest.code_hash = _hash_phone_code(code)
        latest.expires_at = expires_at
        latest.attempt_count = 0
        latest.send_count = int(latest.send_count or 0) + 1
        latest.last_sent_at = now
        latest.metadata = payload
        latest.save(
            update_fields=[
                'code_hash',
                'expires_at',
                'attempt_count',
                'send_count',
                'last_sent_at',
                'metadata',
                'updated_at',
            ]
        )
        record = latest
    else:
        record = PhoneVerificationCode.objects.create(
            phone=normalized_phone,
            purpose=purpose,
            code_hash=_hash_phone_code(code),
            expires_at=expires_at,
            metadata=payload,
        )

    send_phone_verification_code(normalized_phone, code, purpose=purpose)
    response = {
        'phone': mask_phone(normalized_phone),
        'purpose': purpose,
        'expires_in': PHONE_CODE_TTL_SECONDS,
    }
    if settings.DEBUG:
        response['debug_code'] = code
    return record, response


@transaction.atomic
def verify_phone_code(*, phone, purpose, code):
    normalized_phone = normalize_phone(phone)
    record = (
        PhoneVerificationCode.objects.select_for_update()
        .filter(phone=normalized_phone, purpose=purpose, consumed_at__isnull=True)
        .order_by('-created_at')
        .first()
    )

    if not record or record.expires_at <= timezone.now():
        raise ValueError('Verification code expired or not found.')

    record.attempt_count = int(record.attempt_count or 0) + 1
    if record.attempt_count > PHONE_CODE_MAX_ATTEMPTS:
        record.save(update_fields=['attempt_count', 'updated_at'])
        raise ValueError('Verification code attempt limit exceeded.')

    if record.code_hash != _hash_phone_code(code):
        record.save(update_fields=['attempt_count', 'updated_at'])
        raise ValueError('Invalid verification code.')

    record.consumed_at = timezone.now()
    record.save(update_fields=['attempt_count', 'consumed_at', 'updated_at'])
    return record


def ensure_phone_binding(user):
    phone = normalize_phone(user.phone)
    binding, _ = UserLoginBinding.objects.get_or_create(
        provider=UserLoginBinding.Provider.PHONE,
        identifier=phone,
        defaults={'user': user},
    )
    if binding.user_id != user.id:
        raise ValueError('This phone number is already bound to another account.')
    return binding


def set_user_phone_binding(user, phone):
    normalized_phone = normalize_phone(phone)
    binding, created = UserLoginBinding.objects.get_or_create(
        provider=UserLoginBinding.Provider.PHONE,
        identifier=normalized_phone,
        defaults={'user': user},
    )
    if binding.user_id != user.id:
        raise ValueError('This phone number is already bound to another account.')

    if user.phone != normalized_phone:
        user.phone = normalized_phone
        user.save(update_fields=['phone'])

    return binding, created


def ensure_wechat_binding(*, user, openid, unionid=''):
    binding, created = UserLoginBinding.objects.get_or_create(
        provider=UserLoginBinding.Provider.WECHAT_MP,
        identifier=openid,
        defaults={
            'user': user,
            'metadata': {'unionid': unionid or ''},
        },
    )
    if binding.user_id != user.id:
        raise ValueError('This WeChat account is already bound to another account.')

    metadata = dict(binding.metadata or {})
    if unionid:
        metadata['unionid'] = unionid
    if metadata != (binding.metadata or {}):
        binding.metadata = metadata
        binding.save(update_fields=['metadata', 'updated_at'])

    update_fields = []
    if user.wechat_openid != openid:
        user.wechat_openid = openid
        update_fields.append('wechat_openid')
    if unionid and user.wechat_unionid != unionid:
        user.wechat_unionid = unionid
        update_fields.append('wechat_unionid')
    if update_fields:
        user.save(update_fields=update_fields)

    return binding, created


def get_user_by_phone(phone):
    normalized_phone = normalize_phone(phone)
    binding = (
        UserLoginBinding.objects.select_related('user')
        .filter(provider=UserLoginBinding.Provider.PHONE, identifier=normalized_phone)
        .first()
    )
    if binding:
        return binding.user

    user = CustomUser.objects.filter(phone=normalized_phone).first()
    if user:
        ensure_phone_binding(user)
    return user


def get_user_by_wechat_openid(openid):
    binding = (
        UserLoginBinding.objects.select_related('user')
        .filter(provider=UserLoginBinding.Provider.WECHAT_MP, identifier=openid)
        .first()
    )
    if binding:
        return binding.user

    user = CustomUser.objects.filter(wechat_openid=openid).first()
    if user:
        ensure_wechat_binding(user=user, openid=openid, unionid=user.wechat_unionid or '')
    return user


@transaction.atomic
def get_or_create_user_by_phone(*, phone, role, referral_code=''):
    normalized_phone = normalize_phone(phone)
    user = get_user_by_phone(normalized_phone)
    if user:
        if not user.phone:
            user.phone = normalized_phone
            user.save(update_fields=['phone'])
        ensure_phone_binding(user)
        return user, False

    user = CustomUser.objects.create_user(
        phone=normalized_phone,
        nickname=f'用户{normalized_phone[-4:]}',
        role=role,
        is_active=True,
    )
    ensure_phone_binding(user)
    bind_referral_for_new_user(user=user, referral_code=referral_code)
    return user, True


def build_wechat_bind_token(*, openid, role, unionid='', referral_code=''):
    return signing.dumps(
        {
            'openid': openid,
            'role': role,
            'unionid': unionid or '',
            'referral_code': referral_code or '',
        },
        salt=WECHAT_BIND_TOKEN_SALT,
    )


def parse_wechat_bind_token(token):
    try:
        payload = signing.loads(token, salt=WECHAT_BIND_TOKEN_SALT, max_age=WECHAT_BIND_TOKEN_TTL_SECONDS)
    except signing.BadSignature as exc:
        raise ValueError('Invalid or expired bind token.') from exc
    return payload


def get_wechat_mini_access_token():
    cached_token = cache.get(WECHAT_ACCESS_TOKEN_CACHE_KEY)
    if cached_token:
        return cached_token

    if not (settings.WECHAT_MINI_APPID and settings.WECHAT_MINI_SECRET):
        raise ValueError('WeChat Mini Program credentials are not configured.')

    try:
        response = requests.get(
            'https://api.weixin.qq.com/cgi-bin/token',
            params={
                'grant_type': 'client_credential',
                'appid': settings.WECHAT_MINI_APPID,
                'secret': settings.WECHAT_MINI_SECRET,
            },
            timeout=settings.WECHAT_API_TIMEOUT_SECONDS,
        )
        data = response.json()
    except requests.RequestException as exc:
        logger.exception('WeChat access_token request failed: %s', exc)
        raise ValueError('WeChat access token request failed.') from exc

    access_token = data.get('access_token')
    if not access_token:
        logger.warning('WeChat access_token response error: %s', data)
        raise ValueError('WeChat access token request failed.')

    expires_in = max(int(data.get('expires_in') or 7200) - 300, 60)
    cache.set(WECHAT_ACCESS_TOKEN_CACHE_KEY, access_token, expires_in)
    return access_token


def get_wechat_phone_number(phone_code):
    if not phone_code:
        raise ValueError('missing phone_code')

    if settings.WECHAT_MOCK_LOGIN:
        digits = ''.join(ch for ch in str(phone_code) if ch.isdigit())
        if len(digits) >= 11 and digits[-11:].startswith('1'):
            return normalize_phone(digits[-11:])
        suffix = (digits[-4:] if digits else '0000').rjust(4, '0')
        return normalize_phone(f'1390000{suffix}')

    access_token = get_wechat_mini_access_token()
    try:
        response = requests.post(
            'https://api.weixin.qq.com/wxa/business/getuserphonenumber',
            params={'access_token': access_token},
            json={'code': phone_code},
            timeout=settings.WECHAT_API_TIMEOUT_SECONDS,
        )
        data = response.json()
    except requests.RequestException as exc:
        logger.exception('WeChat getuserphonenumber request failed: %s', exc)
        raise ValueError('WeChat phone authorization failed.') from exc

    if data.get('errcode'):
        logger.warning('WeChat getuserphonenumber returned an error: %s', data)
        raise ValueError('WeChat phone authorization failed.')

    phone_info = data.get('phone_info') or {}
    phone = phone_info.get('purePhoneNumber') or phone_info.get('phoneNumber')
    if not phone:
        logger.warning('WeChat getuserphonenumber response missed phone_info: %s', data)
        raise ValueError('WeChat phone authorization failed.')
    return normalize_phone(phone)
