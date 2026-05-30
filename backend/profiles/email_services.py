import logging
import hashlib
import hmac
import json
import os
from datetime import datetime, timezone as datetime_timezone

import requests

from django.conf import settings

logger = logging.getLogger(__name__)


class MockEmailService:
    def send_verification_code(self, email, code, expire_minutes):
        if (
            settings.DEBUG
            and not getattr(settings, "IS_PRODUCTION", False)
            and getattr(settings, "EMAIL_PROVIDER", "mock") == "mock"
        ):
            logger.info("Mock student email verification code email=%s code=%s ttl=%s", email, code, expire_minutes)
        return {"success": True, "provider": "mock"}


class TencentSESEmailService:
    SERVICE = "ses"
    ACTION = "SendEmail"
    VERSION = "2020-10-02"

    @staticmethod
    def _hmac_sha256(key, message):
        return hmac.new(key, message.encode("utf-8"), hashlib.sha256).digest()

    def _build_authorization(self, *, payload, timestamp, host, secret_id, secret_key):
        canonical_request = "\n".join(
            [
                "POST",
                "/",
                "",
                f"content-type:application/json; charset=utf-8\nhost:{host}\nx-tc-action:{self.ACTION.lower()}\n",
                "content-type;host;x-tc-action",
                hashlib.sha256(payload.encode("utf-8")).hexdigest(),
            ]
        )
        credential_date = datetime.fromtimestamp(timestamp, tz=datetime_timezone.utc).strftime("%Y-%m-%d")
        credential_scope = f"{credential_date}/{self.SERVICE}/tc3_request"
        string_to_sign = "\n".join(
            [
                "TC3-HMAC-SHA256",
                str(timestamp),
                credential_scope,
                hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
            ]
        )
        secret_date = self._hmac_sha256(("TC3" + secret_key).encode("utf-8"), credential_date)
        secret_service = self._hmac_sha256(secret_date, self.SERVICE)
        secret_signing = self._hmac_sha256(secret_service, "tc3_request")
        signature = hmac.new(secret_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
        return (
            "TC3-HMAC-SHA256 "
            f"Credential={secret_id}/{credential_scope}, "
            "SignedHeaders=content-type;host;x-tc-action, "
            f"Signature={signature}"
        )

    def send_verification_code(self, email, code, expire_minutes):
        secret_id = os.environ.get("TENCENT_SES_SECRET_ID", "").strip()
        secret_key = os.environ.get("TENCENT_SES_SECRET_KEY", "").strip()
        region = os.environ.get("TENCENT_SES_REGION", "").strip()
        from_email = os.environ.get("TENCENT_SES_FROM_EMAIL", "").strip()
        template_id = os.environ.get("TENCENT_SES_TEMPLATE_ID", "").strip()
        endpoint = os.environ.get("TENCENT_SES_ENDPOINT", "ses.tencentcloudapi.com").strip() or "ses.tencentcloudapi.com"
        subject = os.environ.get("TENCENT_SES_SUBJECT", "Student Email Verification").strip() or "Student Email Verification"
        template_keys_raw = os.environ.get("TENCENT_SES_TEMPLATE_DATA_KEYS", "code,expire_minutes")
        timeout_seconds = int(os.environ.get("TENCENT_SES_TIMEOUT_SECONDS", "10"))

        if not secret_id or not secret_key:
            raise ValueError("Tencent SES credentials are not configured.")
        if not region:
            raise ValueError("TENCENT_SES_REGION is required.")
        if not from_email:
            raise ValueError("TENCENT_SES_FROM_EMAIL is required.")
        if not template_id:
            raise ValueError("TENCENT_SES_TEMPLATE_ID is required.")

        values = {
            "code": str(code),
            "expire_minutes": str(expire_minutes),
            "ttl_minutes": str(expire_minutes),
        }
        template_data = {}
        for token in [item.strip() for item in str(template_keys_raw).split(",") if item.strip()]:
            template_data[token] = values.get(token, "")

        request_body = {
            "FromEmailAddress": from_email,
            "Destination": [email],
            "Template": {
                "TemplateID": int(template_id),
                "TemplateData": json.dumps(template_data, ensure_ascii=False),
            },
            "Subject": subject,
        }
        # Tencent SES SendEmail API (2020-10-02) does not accept FromEmailAddressName.
        # Keep env var compatibility by ignoring it instead of failing requests.

        payload = json.dumps(request_body, separators=(",", ":"), ensure_ascii=False)
        timestamp = int(datetime.now(tz=datetime_timezone.utc).timestamp())
        headers = {
            "Authorization": self._build_authorization(
                payload=payload,
                timestamp=timestamp,
                host=endpoint,
                secret_id=secret_id,
                secret_key=secret_key,
            ),
            "Content-Type": "application/json; charset=utf-8",
            "Host": endpoint,
            "X-TC-Action": self.ACTION,
            "X-TC-Timestamp": str(timestamp),
            "X-TC-Version": self.VERSION,
            "X-TC-Region": region,
        }

        try:
            response = requests.post(
                f"https://{endpoint}",
                data=payload.encode("utf-8"),
                headers=headers,
                timeout=timeout_seconds,
            )
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            logger.exception("Tencent SES request failed: %s", exc)
            raise ValueError("Email sending failed.") from exc

        response_payload = data.get("Response") or {}
        if response_payload.get("Error"):
            logger.warning("Tencent SES returned an error: %s", response_payload)
            raise ValueError("Email sending failed.")

        logger.info("Tencent SES email sent to %s request_id=%s", email, response_payload.get("RequestId", ""))
        return {"success": True, "provider": "tencent_ses"}


def get_email_service():
    provider = str(getattr(settings, "EMAIL_PROVIDER", "mock") or "mock").strip().lower()
    if provider == "mock":
        return MockEmailService()
    if provider == "tencent_ses":
        return TencentSESEmailService()
    raise ValueError(f"Unsupported EMAIL_PROVIDER: {provider}")
