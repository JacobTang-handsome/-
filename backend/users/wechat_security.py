import json
import logging
import re
from typing import Mapping

import requests
from django.conf import settings
from django.core.cache import cache
from rest_framework import exceptions

logger = logging.getLogger(__name__)

WECHAT_ACCESS_TOKEN_CACHE_KEY = "wechat:mini-program:access-token"
WECHAT_VIOLATION_ERRCODES = {87014}
CONTACT_INFO_PATTERNS = [
    re.compile(r"1[3-9]\d[\s-]?\d{4}[\s-]?\d{4}"),
    re.compile(r"(微信|微\s*信|wx|wechat|v信|加我|私聊|二维码|qrcode|qq)\s*[:：]?\s*[a-zA-Z0-9_-]{4,}", re.IGNORECASE),
]


class WeChatContentSecurityViolation(exceptions.PermissionDenied):
    default_code = "wechat_content_violation"
    default_detail = "Submitted content violates WeChat content security rules."

    def __init__(self, detail=None, *, field_name=None, check_name="content security"):
        if detail is None:
            target = field_name or "content"
            detail = f"WeChat {check_name} rejected the submitted {target}."
        super().__init__(detail)


class WeChatContentSecurityUnavailable(exceptions.APIException):
    status_code = 503
    default_code = "wechat_content_security_unavailable"
    default_detail = "WeChat content security check is temporarily unavailable."


def content_security_enabled():
    if not getattr(settings, "WECHAT_CONTENT_SECURITY_ENABLED", False):
        return False
    return bool(settings.WECHAT_MINI_APPID and settings.WECHAT_MINI_SECRET)


def ensure_text_fields_safe(fields: Mapping[str, object]) -> None:
    if not content_security_enabled():
        return

    checked_texts = set()
    for field_name, raw_value in fields.items():
        text = _normalize_text(raw_value)
        if not text or text in checked_texts:
            continue
        checked_texts.add(text)
        payload = _call_wechat_json_api("/wxa/msg_sec_check", {"content": text})
        _raise_for_violation(payload, field_name=field_name, check_name="msgSecCheck")


def ensure_no_public_contact_info(fields: Mapping[str, object]) -> None:
    for field_name, raw_value in fields.items():
        text = _normalize_text(raw_value)
        if not text:
            continue
        for pattern in CONTACT_INFO_PATTERNS:
            if pattern.search(text):
                raise WeChatContentSecurityViolation(
                    detail=f"Public contact information is not allowed in {field_name}.",
                    field_name=field_name,
                    check_name="local contact screening",
                )


def ensure_image_file_safe(file_obj, *, field_name="image") -> None:
    if not content_security_enabled():
        return

    initial_position = None
    if hasattr(file_obj, "tell") and hasattr(file_obj, "seek"):
        try:
            initial_position = file_obj.tell()
        except (OSError, ValueError):
            initial_position = None

    try:
        file_bytes = file_obj.read()
    finally:
        if initial_position is not None:
            try:
                file_obj.seek(initial_position)
            except (OSError, ValueError):
                logger.debug("Failed to reset file pointer after imgSecCheck.", exc_info=True)

    if not file_bytes:
        return

    payload = _call_wechat_file_api(
        "/wxa/img_sec_check",
        file_bytes=file_bytes,
        filename=getattr(file_obj, "name", "upload.jpg"),
        content_type=getattr(file_obj, "content_type", None),
    )
    _raise_for_violation(payload, field_name=field_name, check_name="imgSecCheck")


def _normalize_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple, set)):
        parts = [str(item).strip() for item in value if str(item or "").strip()]
        return "\n".join(parts)
    return str(value).strip()


def _get_access_token() -> str:
    cached_token = cache.get(WECHAT_ACCESS_TOKEN_CACHE_KEY)
    if cached_token:
        return cached_token

    url = "https://api.weixin.qq.com/cgi-bin/token"
    params = {
        "grant_type": "client_credential",
        "appid": settings.WECHAT_MINI_APPID,
        "secret": settings.WECHAT_MINI_SECRET,
    }
    timeout = getattr(settings, "WECHAT_API_TIMEOUT_SECONDS", 10)
    try:
        response = requests.get(url, params=params, timeout=timeout)
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.exception("Failed to fetch WeChat access token: %s", exc)
        raise WeChatContentSecurityUnavailable()

    access_token = data.get("access_token")
    if not access_token:
        logger.warning("WeChat access token response missing token: %s", data)
        raise WeChatContentSecurityUnavailable("Failed to obtain WeChat access token.")

    expires_in = max(int(data.get("expires_in", 7200)) - 300, 60)
    cache.set(WECHAT_ACCESS_TOKEN_CACHE_KEY, access_token, expires_in)
    return access_token


def _call_wechat_json_api(path: str, payload: dict) -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def requester(access_token: str):
        url = f"https://api.weixin.qq.com{path}?access_token={access_token}"
        return requests.post(
            url,
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            timeout=getattr(settings, "WECHAT_API_TIMEOUT_SECONDS", 10),
        )

    return _call_wechat_api_with_retry(requester)


def _call_wechat_file_api(path: str, *, file_bytes: bytes, filename: str, content_type: str | None) -> dict:
    media_type = content_type or "application/octet-stream"

    def requester(access_token: str):
        url = f"https://api.weixin.qq.com{path}?access_token={access_token}"
        return requests.post(
            url,
            files={"media": (filename, file_bytes, media_type)},
            timeout=getattr(settings, "WECHAT_API_TIMEOUT_SECONDS", 10),
        )

    return _call_wechat_api_with_retry(requester)


def _call_wechat_api_with_retry(requester) -> dict:
    access_token = _get_access_token()
    data = _decode_wechat_response(requester(access_token))
    if _to_int(data.get("errcode")) not in {40001, 42001}:
        return data

    cache.delete(WECHAT_ACCESS_TOKEN_CACHE_KEY)
    access_token = _get_access_token()
    return _decode_wechat_response(requester(access_token))


def _decode_wechat_response(response) -> dict:
    try:
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.exception("WeChat content security request failed: %s", exc)
        raise WeChatContentSecurityUnavailable()

    if not isinstance(data, dict):
        logger.warning("Unexpected WeChat content security response: %s", data)
        raise WeChatContentSecurityUnavailable()

    return data


def _raise_for_violation(payload: dict, *, field_name: str, check_name: str) -> None:
    errcode = _to_int(payload.get("errcode"))
    if errcode == 0:
        return
    if errcode in WECHAT_VIOLATION_ERRCODES:
        logger.warning("WeChat %s rejected field %s: %s", check_name, field_name, payload)
        raise WeChatContentSecurityViolation(field_name=field_name, check_name=check_name)

    errmsg = payload.get("errmsg") or payload.get("errMsg") or "unknown error"
    logger.warning("WeChat %s failed for field %s: %s", check_name, field_name, payload)
    raise WeChatContentSecurityUnavailable(
        f"WeChat {check_name} failed for {field_name}: {errmsg}"
    )


def _to_int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return -1
