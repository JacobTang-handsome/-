import json
import os
from urllib import error, request


def verify_chsi_identity(*, real_name, school, graduation_year, verification_code):
    mode = os.environ.get('CHSI_VERIFY_MODE', '').strip().lower() or 'mock'
    api_url = os.environ.get('CHSI_VERIFY_API_URL', '').strip()
    api_token = os.environ.get('CHSI_VERIFY_API_TOKEN', '').strip()

    if mode == 'remote' and api_url:
        payload = json.dumps(
            {
                'real_name': real_name,
                'school': school,
                'graduation_year': graduation_year,
                'verification_code': verification_code,
            }
        ).encode('utf-8')

        req = request.Request(
            api_url,
            data=payload,
            headers={
                'Content-Type': 'application/json',
                **({'Authorization': f'Bearer {api_token}'} if api_token else {}),
            },
            method='POST',
        )

        try:
            with request.urlopen(req, timeout=8) as response:
                body = response.read().decode('utf-8')
                parsed = json.loads(body) if body else {}
        except error.HTTPError as exc:
            return {
                'verified': False,
                'status': 'rejected',
                'note': f'学历认证接口返回 HTTP {exc.code}',
                'payload': {'error': 'http_error', 'code': exc.code},
            }
        except Exception as exc:
            return {
                'verified': False,
                'status': 'pending',
                'note': f'学历认证接口暂时不可用：{exc}',
                'payload': {'error': 'unavailable', 'detail': str(exc)},
            }

        verified = bool(parsed.get('verified'))
        return {
            'verified': verified,
            'status': 'verified' if verified else parsed.get('status', 'rejected'),
            'note': parsed.get('note', '认证完成' if verified else '认证未通过'),
            'payload': parsed,
        }

    verified = bool(real_name and school and graduation_year and verification_code and len(str(verification_code)) >= 6)
    return {
        'verified': verified,
        'status': 'verified' if verified else 'pending',
        'note': '已使用本地回退认证逻辑，请在部署环境配置真实学信网认证接口。'
        if verified
        else '请补全姓名、学校、毕业年份和验证码后重试。',
        'payload': {
            'mode': 'mock',
            'real_name': real_name,
            'school': school,
            'graduation_year': graduation_year,
            'verification_code_tail': str(verification_code)[-4:] if verification_code else '',
        },
    }
