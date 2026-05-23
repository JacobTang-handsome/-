import json
import logging
import re
import time
from dataclasses import dataclass
from typing import Any, Mapping

import requests
from django.conf import settings
from django.core.cache import cache
from rest_framework import exceptions

logger = logging.getLogger(__name__)

WECHAT_ACCESS_TOKEN_CACHE_KEY = "wechat:mini-program:access-token:v2"
WECHAT_ACCESS_TOKEN_LOCK_KEY = "wechat:mini-program:access-token:v2:lock"
WECHAT_ACCESS_TOKEN_DEFAULT_EXPIRES_IN = 7200
WECHAT_ACCESS_TOKEN_REFRESH_BUFFER_SECONDS = 300
WECHAT_ACCESS_TOKEN_LOCK_SECONDS = 15
WECHAT_API_RETRYABLE_ERRCODES = {40001, 42001}
WECHAT_VIOLATION_ERRCODES = {87014}
DEFAULT_WECHAT_SECURITY_SCENE = 2

CONTACT_INFO_PATTERNS = [
    re.compile(r"1[3-9]\d[\s-]?\d{4}[\s-]?\d{4}"),
    re.compile(r"(wechat|wx|qq|vxin|vx|qrcode)\s*[:：]?\s*[a-zA-Z0-9_-]{4,}", re.IGNORECASE),
]


class WeChatContentSecurityViolation(exceptions.PermissionDenied):
    default_code = "wechat_content_violation"
    default_detail = "Submitted content violates WeChat content security rules."

    def __init__(self, detail=None, *, field_name=None, check_name="content security", payload=None):
        if detail is None:
            target = field_name or "content"
            detail = f"WeChat {check_name} rejected the submitted {target}."
        self.field_name = field_name
        self.check_name = check_name
        self.payload = payload or {}
        super().__init__(detail)


class WeChatContentSecurityUnavailable(exceptions.APIException):
    status_code = 503
    default_code = "wechat_content_security_unavailable"
    default_detail = "WeChat content security check is temporarily unavailable."


@dataclass(slots=True)
class WeChatAccessTokenRecord:
    access_token: str
    expires_at: int
    refresh_at: int

    @classmethod
    def from_cache_payload(cls, payload: Mapping[str, Any] | None):
        if not payload:
            return None
        access_token = str(payload.get("access_token") or "").strip()
        expires_at = _to_int(payload.get("expires_at"))
        refresh_at = _to_int(payload.get("refresh_at"))
        if not access_token or expires_at <= 0 or refresh_at <= 0:
            return None
        return cls(
            access_token=access_token,
            expires_at=expires_at,
            refresh_at=refresh_at,
        )

    def to_cache_payload(self) -> dict[str, Any]:
        return {
            "access_token": self.access_token,
            "expires_at": self.expires_at,
            "refresh_at": self.refresh_at,
        }

    @property
    def expires_in_cache_seconds(self) -> int:
        return max(self.expires_at - int(time.time()), 60)

    def is_usable(self, now_ts: int) -> bool:
        return bool(self.access_token) and now_ts < self.expires_at

    def needs_refresh(self, now_ts: int) -> bool:
        return now_ts >= self.refresh_at


class WeChatAccessTokenManager:
    def __init__(self):
        self.cache_key = WECHAT_ACCESS_TOKEN_CACHE_KEY
        self.lock_key = WECHAT_ACCESS_TOKEN_LOCK_KEY
        self.timeout = getattr(settings, "WECHAT_API_TIMEOUT_SECONDS", 10)
        self.refresh_buffer_seconds = max(
            getattr(settings, "WECHAT_ACCESS_TOKEN_REFRESH_BUFFER_SECONDS", WECHAT_ACCESS_TOKEN_REFRESH_BUFFER_SECONDS),
            60,
        )
        self.lock_seconds = max(
            getattr(settings, "WECHAT_ACCESS_TOKEN_LOCK_SECONDS", WECHAT_ACCESS_TOKEN_LOCK_SECONDS),
            5,
        )
        self.max_retries = max(getattr(settings, "WECHAT_ACCESS_TOKEN_FETCH_RETRIES", 2), 1)

    def get_access_token(self, *, force_refresh: bool = False) -> str:
        if not content_security_enabled():
            raise WeChatContentSecurityUnavailable("WeChat content security is disabled.")

        now_ts = int(time.time())
        if not force_refresh:
            cached_record = self._load_cached_record()
            if cached_record and cached_record.is_usable(now_ts) and not cached_record.needs_refresh(now_ts):
                return cached_record.access_token
            if cached_record and cached_record.is_usable(now_ts):
                refreshed_record = self._refresh_in_lock(cached_record, allow_stale_fallback=True)
                return refreshed_record.access_token

        refreshed_record = self._refresh_in_lock(None, allow_stale_fallback=False)
        return refreshed_record.access_token

    def invalidate(self) -> None:
        cache.delete(self.cache_key)

    def _load_cached_record(self):
        payload = cache.get(self.cache_key)
        return WeChatAccessTokenRecord.from_cache_payload(payload)

    def _refresh_in_lock(self, stale_record, *, allow_stale_fallback: bool):
        if cache.add(self.lock_key, "1", timeout=self.lock_seconds):
            try:
                fresh_record = self._fetch_and_cache_access_token()
                return fresh_record
            finally:
                cache.delete(self.lock_key)

        for _ in range(5):
            time.sleep(0.2)
            cached_record = self._load_cached_record()
            now_ts = int(time.time())
            if cached_record and cached_record.is_usable(now_ts) and not cached_record.needs_refresh(now_ts):
                return cached_record

        now_ts = int(time.time())
        if allow_stale_fallback and stale_record and stale_record.is_usable(now_ts):
            logger.warning("Using stale cached WeChat access token because refresh lock could not be acquired in time.")
            return stale_record

        cached_record = self._load_cached_record()
        if cached_record and cached_record.is_usable(now_ts):
            return cached_record

        raise WeChatContentSecurityUnavailable("Failed to refresh WeChat access token.")

    def _fetch_and_cache_access_token(self):
        last_exc = None
        for attempt in range(1, self.max_retries + 1):
            try:
                record = self._fetch_access_token_once()
                cache.set(self.cache_key, record.to_cache_payload(), record.expires_in_cache_seconds)
                return record
            except WeChatContentSecurityUnavailable as exc:
                last_exc = exc
                logger.warning(
                    "Failed to fetch WeChat access token on attempt %s/%s: %s",
                    attempt,
                    self.max_retries,
                    exc,
                )
                if attempt < self.max_retries:
                    time.sleep(min(0.5 * attempt, 1.5))
        raise last_exc or WeChatContentSecurityUnavailable("Failed to obtain WeChat access token.")

    def _fetch_access_token_once(self):
        url = "https://api.weixin.qq.com/cgi-bin/token"
        params = {
            "grant_type": "client_credential",
            "appid": settings.WECHAT_MINI_APPID,
            "secret": settings.WECHAT_MINI_SECRET,
        }
        try:
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            logger.exception("Failed to fetch WeChat access token: %s", exc)
            raise WeChatContentSecurityUnavailable("Failed to fetch WeChat access token.")

        errcode = _to_int(data.get("errcode"))
        if errcode not in {-1, 0}:
            errmsg = data.get("errmsg") or data.get("errMsg") or "unknown error"
            logger.warning("WeChat access token API returned an error: %s", data)
            raise WeChatContentSecurityUnavailable(f"WeChat access token API failed: {errmsg}")

        access_token = str(data.get("access_token") or "").strip()
        if not access_token:
            logger.warning("WeChat access token response missing token: %s", data)
            raise WeChatContentSecurityUnavailable("WeChat access token response missing access_token.")

        expires_in = max(_to_int(data.get("expires_in")) or WECHAT_ACCESS_TOKEN_DEFAULT_EXPIRES_IN, 300)
        now_ts = int(time.time())
        refresh_at = now_ts + max(expires_in - self.refresh_buffer_seconds, 60)
        expires_at = now_ts + expires_in
        return WeChatAccessTokenRecord(
            access_token=access_token,
            expires_at=expires_at,
            refresh_at=refresh_at,
        )


class WeChatSecurityClient:
    def __init__(self):
        self.timeout = getattr(settings, "WECHAT_API_TIMEOUT_SECONDS", 10)
        self.token_manager = WeChatAccessTokenManager()

    def msg_sec_check_v2(self, *, openid: str, content: str, scene: int = DEFAULT_WECHAT_SECURITY_SCENE, version: int = 2) -> dict:
        payload = {
            "openid": _require_non_empty("openid", openid),
            "scene": int(scene),
            "version": int(version),
            "content": _require_non_empty("content", _normalize_text(content)),
        }
        response_payload = self._call_json_api_with_access_token_retry(
            "/wxa/msg_sec_check",
            payload,
        )
        self._raise_for_security_failure(response_payload, check_name="msg_sec_check_v2", field_name="content")
        return response_payload

    def media_check_async_v2(
        self,
        *,
        openid: str,
        media_url: str,
        media_type: int,
        scene: int = DEFAULT_WECHAT_SECURITY_SCENE,
        version: int = 2,
    ) -> dict:
        payload = {
            "openid": _require_non_empty("openid", openid),
            "scene": int(scene),
            "version": int(version),
            "media_url": _require_non_empty("media_url", str(media_url or "").strip()),
            "media_type": int(media_type),
        }
        response_payload = self._call_json_api_with_access_token_retry(
            "/wxa/media_check_async",
            payload,
        )
        self._raise_for_transport_failure(response_payload, check_name="media_check_async_v2", field_name="media_url")
        return response_payload

    def _call_json_api_with_access_token_retry(self, path: str, payload: dict[str, Any]) -> dict:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        access_token = self.token_manager.get_access_token()
        response_payload = self._request_json(path=path, access_token=access_token, body=body)
        errcode = _to_int(response_payload.get("errcode"))
        if errcode not in WECHAT_API_RETRYABLE_ERRCODES:
            return response_payload

        logger.warning("WeChat API returned token errcode %s, refreshing token and retrying once.", errcode)
        self.token_manager.invalidate()
        refreshed_token = self.token_manager.get_access_token(force_refresh=True)
        return self._request_json(path=path, access_token=refreshed_token, body=body)

    def _request_json(self, *, path: str, access_token: str, body: bytes) -> dict:
        url = f"https://api.weixin.qq.com{path}?access_token={access_token}"
        try:
            response = requests.post(
                url,
                data=body,
                headers={"Content-Type": "application/json; charset=utf-8"},
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            logger.exception("WeChat content security request failed: %s", exc)
            raise WeChatContentSecurityUnavailable("WeChat content security request failed.")

        if not isinstance(data, dict):
            logger.warning("Unexpected WeChat content security response: %s", data)
            raise WeChatContentSecurityUnavailable("Unexpected WeChat content security response.")
        return data

    def _raise_for_security_failure(self, payload: dict[str, Any], *, check_name: str, field_name: str) -> None:
        errcode = _to_int(payload.get("errcode"))
        if errcode == 0:
            result = payload.get("result") or {}
            suggest = str(result.get("suggest") or "").lower()
            label = str(result.get("label") or "").lower()
            if suggest == "risky" or label == "100":
                logger.warning("WeChat %s rejected field %s via result payload: %s", check_name, field_name, payload)
                raise WeChatContentSecurityViolation(
                    field_name=field_name,
                    check_name=check_name,
                    payload=payload,
                )
            return
        if errcode in WECHAT_VIOLATION_ERRCODES:
            logger.warning("WeChat %s rejected field %s: %s", check_name, field_name, payload)
            raise WeChatContentSecurityViolation(
                field_name=field_name,
                check_name=check_name,
                payload=payload,
            )
        errmsg = payload.get("errmsg") or payload.get("errMsg") or "unknown error"
        logger.warning("WeChat %s failed for field %s: %s", check_name, field_name, payload)
        raise WeChatContentSecurityUnavailable(f"WeChat {check_name} failed for {field_name}: {errmsg}")

    def _raise_for_transport_failure(self, payload: dict[str, Any], *, check_name: str, field_name: str) -> None:
        errcode = _to_int(payload.get("errcode"))
        if errcode == 0:
            return
        if errcode in WECHAT_VIOLATION_ERRCODES:
            logger.warning("WeChat %s rejected field %s: %s", check_name, field_name, payload)
            raise WeChatContentSecurityViolation(
                field_name=field_name,
                check_name=check_name,
                payload=payload,
            )
        errmsg = payload.get("errmsg") or payload.get("errMsg") or "unknown error"
        logger.warning("WeChat %s failed for field %s: %s", check_name, field_name, payload)
        raise WeChatContentSecurityUnavailable(f"WeChat {check_name} failed for {field_name}: {errmsg}")


def content_security_enabled():
    if not getattr(settings, "WECHAT_CONTENT_SECURITY_ENABLED", False):
        return False
    return bool(settings.WECHAT_MINI_APPID and settings.WECHAT_MINI_SECRET)


def msg_sec_check_v2(openid, content, scene=DEFAULT_WECHAT_SECURITY_SCENE):
    return get_wechat_security_client().msg_sec_check_v2(
        openid=openid,
        content=content,
        scene=scene,
    )


def media_check_async_v2(openid, media_url, media_type, scene=DEFAULT_WECHAT_SECURITY_SCENE):
    return get_wechat_security_client().media_check_async_v2(
        openid=openid,
        media_url=media_url,
        media_type=media_type,
        scene=scene,
    )


def ensure_text_fields_safe(fields: Mapping[str, object], *, openid: str = "", scene: int = DEFAULT_WECHAT_SECURITY_SCENE) -> None:
    if not content_security_enabled():
        return
    if not openid:
        raise WeChatContentSecurityUnavailable("openid is required for WeChat content security v2 text checks.")

    checked_texts = set()
    client = get_wechat_security_client()
    for field_name, raw_value in fields.items():
        text = _normalize_text(raw_value)
        if not text or text in checked_texts:
            continue
        checked_texts.add(text)
        payload = client.msg_sec_check_v2(openid=openid, content=text, scene=scene)
        client._raise_for_security_failure(payload, check_name="msg_sec_check_v2", field_name=field_name)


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


def get_wechat_access_token_manager():
    return WeChatAccessTokenManager()


def get_wechat_security_client():
    return WeChatSecurityClient()


def _normalize_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple, set)):
        parts = [str(item).strip() for item in value if str(item or "").strip()]
        return "\n".join(parts)
    return str(value).strip()


def _require_non_empty(field_name: str, value: str) -> str:
    normalized = str(value or "").strip()
    if normalized:
        return normalized
    raise ValueError(f"{field_name} is required")


def _to_int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return -1
