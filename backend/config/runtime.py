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

    for name in ("POSTGRES_HOST", "POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD"):
        if not _read(settings_obj, name, ""):
            issues.append(f"{name} is required in production.")

    if _read(settings_obj, "ASYNC_TASKS_ENABLED", False):
        for name in ("REDIS_URL", "CACHE_URL", "CELERY_BROKER_URL", "CELERY_RESULT_BACKEND"):
            if not _read(settings_obj, name, ""):
                issues.append(f"{name} is required when async tasks are enabled in production.")

    if _read(settings_obj, "MEDIA_FILE_STORAGE", "local") != "cos":
        issues.append("MEDIA_FILE_STORAGE must be set to 'cos' in production.")
    else:
        for name in ("COS_SECRET_ID", "COS_SECRET_KEY", "COS_BUCKET", "COS_REGION"):
            if not _read(settings_obj, name, ""):
                issues.append(f"{name} is required when COS storage is enabled.")

    if issues:
        raise ImproperlyConfigured(" ".join(issues))
