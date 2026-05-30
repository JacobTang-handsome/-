import json
import os
from pathlib import Path

import requests
from django.conf import settings
from django.core.management.base import BaseCommand


TOKEN_URL = 'https://api.weixin.qq.com/cgi-bin/token'
QRCODE_URL = 'https://api.weixin.qq.com/wxa/getwxacodeunlimit'


def mask_value(value):
    value = str(value or '')
    if not value:
        return {'exists': False, 'length': 0, 'masked': ''}
    if len(value) <= 8:
        masked = f'{value[:2]}***{value[-2:]}'
    else:
        masked = f'{value[:4]}***{value[-4:]}'
    return {'exists': True, 'length': len(value), 'masked': masked}


def sanitize_payload(payload):
    sanitized = dict(payload or {})
    if sanitized.get('access_token'):
        sanitized['access_token'] = mask_value(sanitized['access_token'])
    return sanitized


class Command(BaseCommand):
    help = 'Debug WeChat referral mini-program QR generation without touching business flow.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--public-base-url',
            default=os.environ.get('PUBLIC_BASE_URL', '').strip(),
            help='Optional public backend base URL, for example http://127.0.0.1:8000.',
        )

    def handle(self, *args, **options):
        self.stdout.write('== WeChat env check ==')
        for name in ('WECHAT_APPID', 'WECHAT_SECRET', 'WX_APPID', 'WX_SECRET', 'WECHAT_MINI_APPID', 'WECHAT_MINI_SECRET'):
            self.stdout.write(f'{name}: {json.dumps(mask_value(os.environ.get(name)), ensure_ascii=False)}')
        self.stdout.write(f'settings.WECHAT_MINI_APPID: {json.dumps(mask_value(settings.WECHAT_MINI_APPID), ensure_ascii=False)}')
        self.stdout.write(f'settings.WECHAT_MINI_SECRET: {json.dumps(mask_value(settings.WECHAT_MINI_SECRET), ensure_ascii=False)}')

        appid = settings.WECHAT_MINI_APPID
        secret = settings.WECHAT_MINI_SECRET
        if not appid or not secret:
            self.stdout.write(self.style.ERROR('FAILED_POINT=A. 环境变量'))
            return

        self.stdout.write('== access_token request ==')
        try:
            token_response = requests.get(
                TOKEN_URL,
                params={'grant_type': 'client_credential', 'appid': appid, 'secret': secret},
                timeout=getattr(settings, 'WECHAT_API_TIMEOUT_SECONDS', 10),
            )
            token_payload = token_response.json()
        except requests.RequestException as exc:
            self.stdout.write(self.style.ERROR(f'FAILED_POINT=B. access_token transport_error={exc}'))
            return
        except ValueError:
            self.stdout.write(self.style.ERROR(f'FAILED_POINT=B. access_token invalid_json status={token_response.status_code} body={token_response.text[:300]}'))
            return

        self.stdout.write(json.dumps(sanitize_payload(token_payload), ensure_ascii=False))
        access_token = token_payload.get('access_token')
        if not access_token:
            self.stdout.write(self.style.ERROR(
                f'FAILED_POINT=B. access_token errcode={token_payload.get("errcode")} errmsg={token_payload.get("errmsg")}'
            ))
            return

        self.stdout.write('== getwxacodeunlimit request ==')
        body = {
            'scene': 'TEST001',
            'check_path': False,
            'env_version': 'release',
            'width': 430,
        }
        try:
            qr_response = requests.post(
                QRCODE_URL,
                params={'access_token': access_token},
                json=body,
                timeout=getattr(settings, 'WECHAT_API_TIMEOUT_SECONDS', 10),
            )
        except requests.RequestException as exc:
            self.stdout.write(self.style.ERROR(f'FAILED_POINT=C. getwxacodeunlimit transport_error={exc}'))
            return

        content_type = qr_response.headers.get('Content-Type', '')
        self.stdout.write(f'Content-Type: {content_type}')

        if 'application/json' in content_type:
            try:
                error_payload = qr_response.json()
            except ValueError:
                error_payload = {'raw': qr_response.text[:300]}
            self.stdout.write(json.dumps(error_payload, ensure_ascii=False))
            self.stdout.write(self.style.ERROR(
                f'FAILED_POINT=C. getwxacodeunlimit errcode={error_payload.get("errcode")} errmsg={error_payload.get("errmsg")}'
            ))
            return

        if 'image/jpeg' not in content_type and 'image/png' not in content_type:
            self.stdout.write(self.style.ERROR(f'FAILED_POINT=C. getwxacodeunlimit unexpected_content_type={content_type}'))
            return

        if not qr_response.content:
            self.stdout.write(self.style.ERROR('FAILED_POINT=C. getwxacodeunlimit empty_image_response'))
            return

        suffix = '.jpg' if 'image/jpeg' in content_type else '.png'
        media_dir = Path(settings.MEDIA_ROOT) / 'referrals'
        media_dir.mkdir(parents=True, exist_ok=True)
        save_path = media_dir / f'debug_TEST001{suffix}'
        try:
            save_path.write_bytes(qr_response.content)
        except OSError as exc:
            self.stdout.write(self.style.ERROR(f'FAILED_POINT=D. 图片保存 path={save_path} error={exc}'))
            return

        relative_url = f'{settings.MEDIA_URL.rstrip("/")}/referrals/{save_path.name}'
        self.stdout.write(self.style.SUCCESS(f'SAVED_IMAGE={save_path}'))
        self.stdout.write(f'RELATIVE_URL={relative_url}')

        public_base_url = (options.get('public_base_url') or '').rstrip('/')
        if not public_base_url:
            self.stdout.write('URL_CHECK=skipped; pass --public-base-url to verify browser URL.')
            self.stdout.write(self.style.SUCCESS('FAILED_POINT=none. 微信生成成功，图片已保存；URL 访问未验证。'))
            return

        public_url = f'{public_base_url}{relative_url}'
        try:
            url_response = requests.get(public_url, timeout=10)
        except requests.RequestException as exc:
            self.stdout.write(self.style.ERROR(f'FAILED_POINT=E. 前端展示 URL url={public_url} error={exc}'))
            return

        url_content_type = url_response.headers.get('Content-Type', '')
        self.stdout.write(f'PUBLIC_URL={public_url}')
        self.stdout.write(f'URL_STATUS={url_response.status_code}')
        self.stdout.write(f'URL_CONTENT_TYPE={url_content_type}')
        if url_response.status_code != 200 or ('image/jpeg' not in url_content_type and 'image/png' not in url_content_type):
            self.stdout.write(self.style.ERROR('FAILED_POINT=E. 前端展示 URL'))
            return

        self.stdout.write(self.style.SUCCESS('FAILED_POINT=none. 微信生成成功，图片保存成功，URL 可访问。'))
