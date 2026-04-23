from django.core.cache import cache

from .models import PlatformSettings


PLATFORM_SETTINGS_CACHE_KEY = 'users:platform-settings:singleton'
PLATFORM_SETTINGS_CACHE_TTL = 60


def get_platform_settings():
    settings_obj = cache.get(PLATFORM_SETTINGS_CACHE_KEY)
    if settings_obj is not None:
        return settings_obj

    settings_obj, _ = PlatformSettings.objects.get_or_create(singleton_key=1)
    cache.set(PLATFORM_SETTINGS_CACHE_KEY, settings_obj, PLATFORM_SETTINGS_CACHE_TTL)
    return settings_obj


def clear_platform_settings_cache():
    cache.delete(PLATFORM_SETTINGS_CACHE_KEY)


def get_public_platform_settings_summary():
    settings_obj = get_platform_settings()
    return {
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
