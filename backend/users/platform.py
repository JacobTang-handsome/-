import logging
import time

from django.core.cache import cache

from .models import PlatformSettings

logger = logging.getLogger(__name__)

PLATFORM_SETTINGS_CACHE_KEY = 'users:platform-settings:singleton'
PLATFORM_SETTINGS_CACHE_TTL = 60


def get_platform_settings():
    started_at = time.perf_counter()
    logger.info('platform_settings:get start')

    settings_obj = None
    try:
        cache_started_at = time.perf_counter()
        settings_obj = cache.get(PLATFORM_SETTINGS_CACHE_KEY)
        logger.info(
            'platform_settings:cache_get done hit=%s duration_ms=%.2f',
            settings_obj is not None,
            (time.perf_counter() - cache_started_at) * 1000,
        )
    except Exception:
        logger.exception('platform_settings:cache_get failed, falling back to database')

    if settings_obj is not None:
        logger.info(
            'platform_settings:get done source=cache duration_ms=%.2f',
            (time.perf_counter() - started_at) * 1000,
        )
        return settings_obj

    db_started_at = time.perf_counter()
    settings_obj, created = PlatformSettings.objects.get_or_create(singleton_key=1)
    logger.info(
        'platform_settings:db_get_or_create done created=%s duration_ms=%.2f',
        created,
        (time.perf_counter() - db_started_at) * 1000,
    )

    try:
        cache_set_started_at = time.perf_counter()
        cache.set(PLATFORM_SETTINGS_CACHE_KEY, settings_obj, PLATFORM_SETTINGS_CACHE_TTL)
        logger.info(
            'platform_settings:cache_set done duration_ms=%.2f',
            (time.perf_counter() - cache_set_started_at) * 1000,
        )
    except Exception:
        logger.exception('platform_settings:cache_set failed, response will continue without cache')

    logger.info(
        'platform_settings:get done source=db duration_ms=%.2f',
        (time.perf_counter() - started_at) * 1000,
    )
    return settings_obj


def clear_platform_settings_cache():
    try:
        cache.delete(PLATFORM_SETTINGS_CACHE_KEY)
    except Exception:
        logger.exception('platform_settings:cache_delete failed')


def get_public_platform_settings_summary():
    started_at = time.perf_counter()
    logger.info('platform_settings:summary start')
    settings_obj = get_platform_settings()
    payload = {
        'enable_phone_login': settings_obj.enable_phone_login,
        'enable_wechat_login': settings_obj.enable_wechat_login,
        'enable_guest_mode': settings_obj.enable_guest_mode,
        'enable_example_mode': settings_obj.enable_example_mode,
        'allow_teacher_publish_without_complete_profile': settings_obj.allow_teacher_publish_without_complete_profile,
        'allow_employer_publish_without_complete_profile': settings_obj.allow_employer_publish_without_complete_profile,
        'require_post_review': settings_obj.require_post_review,
        'demo_accounts_read_only': settings_obj.demo_accounts_read_only,
        'enable_teacher_freeze_rule': settings_obj.enable_teacher_freeze_rule,
        'chsi_verification_mode': settings_obj.chsi_verification_mode,
    }
    logger.info(
        'platform_settings:summary done duration_ms=%.2f payload=%s',
        (time.perf_counter() - started_at) * 1000,
        payload,
    )
    return payload
