import json
import os
from urllib import error, request


def _call_remote_verification(*, api_url, api_token, payload):
    body = json.dumps(payload).encode('utf-8')
    req = request.Request(
        api_url,
        data=body,
        headers={
            'Content-Type': 'application/json',
            **({'Authorization': f'Bearer {api_token}'} if api_token else {}),
        },
        method='POST',
    )

    with request.urlopen(req, timeout=8) as response:
        response_body = response.read().decode('utf-8')
        return json.loads(response_body) if response_body else {}


def verify_education_identity(
    *,
    real_name,
    school,
    current_grade='',
    method,
    verification_code='',
    material_urls=None,
    cuhksz_identifier='',
):
    method = method or 'school_email'
    material_urls = [str(item).strip() for item in (material_urls or []) if str(item).strip()]

    if method != 'school_email':
        return {
            'verified': False,
            'status': 'not_submitted',
            'note': '请使用学生邮箱认证页面完成邮箱验证码认证。',
            'payload': {
                'method': method,
            },
        }

    if method == 'school_email':
        return {
            'verified': False,
            'status': 'not_submitted',
            'note': '请使用学生邮箱认证页面完成邮箱验证码认证。',
            'payload': {
                'method': method,
            },
        }

    if method == 'cuhksz_api':
        api_url = os.environ.get('CUHKSZ_VERIFY_API_URL', '').strip()
        api_token = os.environ.get('CUHKSZ_VERIFY_API_TOKEN', '').strip()

        if api_url:
            payload = {
                'real_name': real_name,
                'school': school,
                'current_grade': current_grade,
                'cuhksz_identifier': cuhksz_identifier,
            }

            try:
                parsed = _call_remote_verification(api_url=api_url, api_token=api_token, payload=payload)
            except error.HTTPError as exc:
                return {
                    'verified': False,
                    'status': 'rejected',
                    'note': f'港中深认证接口返回 HTTP {exc.code}',
                    'payload': {'error': 'http_error', 'code': exc.code, 'method': method},
                }
            except Exception as exc:
                return {
                    'verified': False,
                    'status': 'pending',
                    'note': f'港中深认证接口暂时不可用：{exc}',
                    'payload': {'error': 'unavailable', 'detail': str(exc), 'method': method},
                }

            verified = bool(parsed.get('verified'))
            return {
                'verified': verified,
                'status': 'verified' if verified else parsed.get('status', 'rejected'),
                'note': parsed.get('note', '港中深认证完成' if verified else '港中深认证未通过'),
                'payload': parsed,
            }

        normalized_school = str(school or '').lower()
        verified = bool(
            real_name
            and current_grade
            and cuhksz_identifier
            and (
                '港中深' in str(school or '')
                or '香港中文大学（深圳）' in str(school or '')
                or '香港中文大学(深圳)' in str(school or '')
                or 'cuhk' in normalized_school
            )
        )
        return {
            'verified': verified,
            'status': 'verified' if verified else 'pending',
            'note': (
                '已使用本地回退逻辑完成港中深认证，请在部署环境配置真实接口。'
                if verified
                else '请确认学校填写为香港中文大学（深圳），并补充港中深认证标识。'
            ),
            'payload': {
                'mode': 'mock',
                'method': method,
                'school': school,
                'current_grade': current_grade,
                'cuhksz_identifier_tail': str(cuhksz_identifier)[-4:] if cuhksz_identifier else '',
            },
        }

    return {
        'verified': False,
        'status': 'rejected',
        'note': '不支持的学历认证方式。',
        'payload': {
            'method': method,
        },
    }
