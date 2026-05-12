from django.core.exceptions import ImproperlyConfigured


DEFAULT_SECRET_VALUES = {
    "",
    "replace-me-in-production",
    "dev-only-change-in-production",
}


def _read(settings_obj, name, default=None):
    if isinstance(settings_obj, dict):
        return settings_obj.get(name, default)
    return getattr(settings_obj, name, default)


def validate_runtime_configuration(settings_obj) -> None:
    if not _read(settings_obj, "IS_PRODUCTION", False):
        return

    issues = []

    if _read(settings_obj, "DEBUG", False):
        issues.append("DJANGO_DEBUG must be False in production.")

    if _read(settings_obj, "SECRET_KEY", "") in DEFAULT_SECRET_VALUES:
        issues.append("DJANGO_SECRET_KEY must be set to a non-default production secret.")

    allowed_hosts = list(_read(settings_obj, "ALLOWED_HOSTS", []))
    if not allowed_hosts or allowed_hosts == ["127.0.0.1", "localhost", "10.32.21.70"]:
        issues.append("DJANGO_ALLOWED_HOSTS must include the production hostnames.")

    if not _read(settings_obj, "DATABASE_URL", ""):
        for name in ("POSTGRES_HOST", "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD"):
            if not _read(settings_obj, name, ""):
                issues.append(f"{name} is required in production when DATABASE_URL is not set.")

    default_database = _read(settings_obj, "DEFAULT_DATABASE", {}) or {}
    database_engine = str(default_database.get("ENGINE", "")).lower()
    if database_engine and "postgis" not in database_engine:
        issues.append("Production database engine must be PostgreSQL/PostGIS.")

    for name in ("REDIS_URL", "CACHE_URL", "CELERY_BROKER_URL", "CELERY_RESULT_BACKEND"):
        if not _read(settings_obj, name, ""):
            issues.append(f"{name} is required in production.")

    if _read(settings_obj, "MEDIA_FILE_STORAGE", "local") != "cos":
        issues.append("MEDIA_FILE_STORAGE must be set to 'cos' in production.")
    else:
        for name in (
            "COS_SECRET_ID",
            "COS_SECRET_KEY",
            "COS_PUBLIC_BUCKET",
            "COS_PUBLIC_REGION",
            "COS_PRIVATE_BUCKET",
            "COS_PRIVATE_REGION",
        ):
            if not _read(settings_obj, name, ""):
                issues.append(f"{name} is required when COS storage is enabled.")

    if _read(settings_obj, "WECHAT_MOCK_LOGIN", False):
        issues.append("WECHAT_MOCK_LOGIN must be disabled in production.")

    wechat_pay_mode = str(_read(settings_obj, "WECHAT_PAY_MODE", "") or "").strip().lower()
    if wechat_pay_mode == "mock":
        issues.append("WECHAT_PAY_MODE must not be 'mock' in production.")
    elif wechat_pay_mode == "wechat":
        for name in (
            "WECHAT_MINI_APPID",
            "WECHAT_PAY_MCH_ID",
            "WECHAT_PAY_SERIAL_NO",
            "WECHAT_PAY_PRIVATE_KEY_PATH",
            "WECHAT_PAY_API_V3_KEY",
            "WECHAT_PAY_NOTIFY_URL",
            "WECHAT_PAY_REFUND_NOTIFY_URL",
        ):
            if not _read(settings_obj, name, ""):
                issues.append(f"{name} is required when WECHAT_PAY_MODE=wechat.")
        has_platform_cert = bool(_read(settings_obj, "WECHAT_PAY_PLATFORM_CERT_PATH", ""))
        has_public_key = bool(_read(settings_obj, "WECHAT_PAY_PUBLIC_KEY_ID", "")) and bool(
            _read(settings_obj, "WECHAT_PAY_PUBLIC_KEY_PATH", "")
        )
        if not (has_platform_cert or has_public_key):
            issues.append(
                "Either WECHAT_PAY_PLATFORM_CERT_PATH or "
                "WECHAT_PAY_PUBLIC_KEY_ID + WECHAT_PAY_PUBLIC_KEY_PATH is required "
                "when WECHAT_PAY_MODE=wechat."
            )
    elif wechat_pay_mode not in {"", "disabled"}:
        issues.append("WECHAT_PAY_MODE must be one of: disabled, wechat.")

    sms_backend = str(_read(settings_obj, "SMS_DELIVERY_BACKEND", "console") or "").strip().lower()
    if sms_backend == "tencentcloud":
        for name in (
            "TENCENT_SMS_SECRET_ID",
            "TENCENT_SMS_SECRET_KEY",
            "TENCENT_SMS_SDK_APP_ID",
            "TENCENT_SMS_SIGN_NAME",
            "TENCENT_SMS_TEMPLATE_ID",
        ):
            if not _read(settings_obj, name, ""):
                issues.append(f"{name} is required when SMS_DELIVERY_BACKEND=tencentcloud.")
    elif sms_backend not in {"console", "tencentcloud"}:
        issues.append("SMS_DELIVERY_BACKEND must be one of: console, tencentcloud.")

    if issues:
        raise ImproperlyConfigured(" ".join(issues))
