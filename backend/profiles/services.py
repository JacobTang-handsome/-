import json
import os
from urllib import error, request

from users.platform import get_platform_settings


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


def verify_chsi_identity(*, real_name, school, graduation_year, verification_code):
    return verify_education_identity(
        real_name=real_name,
        school=school,
        graduation_year=graduation_year,
        method='chsi_screenshot',
        verification_code=verification_code,
        material_urls=[],
        cuhksz_identifier='',
    )


def verify_education_identity(
    *,
    real_name,
    school,
    graduation_year,
    method,
    verification_code='',
    material_urls=None,
    cuhksz_identifier='',
):
    platform_settings = get_platform_settings()
    mode = platform_settings.chsi_verification_mode
    method = method or 'student_card'
    material_urls = [str(item).strip() for item in (material_urls or []) if str(item).strip()]

    if mode == platform_settings.ChsiVerificationMode.DISABLED:
        return {
            'verified': False,
            'status': 'not_submitted',
            'note': '当前未开启学信网校验。',
            'payload': {
                'mode': 'disabled',
            },
        }

    if method in {'student_card', 'chsi_screenshot'}:
        if not material_urls and not verification_code:
            return {
                'verified': False,
                'status': 'rejected',
                'note': '请先提交学生证或学信网截图材料。',
                'payload': {
                    'method': method,
                    'material_count': 0,
                },
            }
        return {
            'verified': False,
            'status': 'pending',
            'note': '认证材料已提交，等待平台审核。',
            'payload': {
                'method': method,
                'material_urls': material_urls,
                'verification_code_tail': str(verification_code)[-4:] if verification_code else '',
            },
        }

    if method == 'cuhksz_api':
        api_url = os.environ.get('CUHKSZ_VERIFY_API_URL', '').strip()
        api_token = os.environ.get('CUHKSZ_VERIFY_API_TOKEN', '').strip()

        if mode == platform_settings.ChsiVerificationMode.REMOTE and api_url:
            payload = {
                'real_name': real_name,
                'school': school,
                'graduation_year': graduation_year,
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
            and graduation_year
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
                'graduation_year': graduation_year,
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
