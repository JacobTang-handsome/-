"""Django settings for the my-tutor-app backend."""

import json
import os
import platform
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from dotenv import load_dotenv

from .runtime import validate_runtime_configuration

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    value = os.environ.get(name)
    if value is None:
        return default
    return int(value)


def env_list(name: str, default: str = "") -> list[str]:
    raw_value = os.environ.get(name, default)
    return [item.strip() for item in raw_value.split(",") if item.strip()]


def env_json(name: str, default):
    raw_value = os.environ.get(name)
    if not raw_value:
        return default
    try:
        return json.loads(raw_value)
    except ValueError:
        return default


def database_config_from_url(database_url: str) -> dict:
    parsed = urlparse(database_url)
    query = parse_qs(parsed.query)
    return {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "NAME": (parsed.path or "/").lstrip("/"),
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname or "",
        "PORT": str(parsed.port or 5432),
        "CONN_MAX_AGE": env_int("DB_CONN_MAX_AGE", 30),
        "CONN_HEALTH_CHECKS": True,
        "OPTIONS": {
            key: values[-1]
            for key, values in query.items()
            if key in {"sslmode", "connect_timeout", "application_name"}
        },
    }


def configure_gis_library_paths() -> None:
    """Only use local Windows DLL fallbacks when explicit paths are missing."""

    if platform.system() != "Windows":
        return

    fallback_paths = {
        "GDAL_LIBRARY_PATH": r"C:\Users\28574\anaconda3\Library\bin\gdal.dll",
        "GEOS_LIBRARY_PATH": r"C:\Users\28574\anaconda3\Library\bin\geos_c.dll",
        "PROJ_LIBRARY_PATH": r"C:\Users\28574\anaconda3\Library\bin\proj_9_3.dll",
    }

    for env_name, fallback in fallback_paths.items():
        if os.environ.get(env_name):
            continue
        if Path(fallback).exists():
            os.environ[env_name] = fallback


configure_gis_library_paths()

DJANGO_ENV = os.environ.get("DJANGO_ENV", "development").strip().lower()
IS_PRODUCTION = DJANGO_ENV == "production"

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "dev-only-change-in-production")
DEBUG = env_bool("DJANGO_DEBUG", not IS_PRODUCTION)
LOG_LEVEL = os.environ.get(
    "LOG_LEVEL", "INFO" if IS_PRODUCTION else "DEBUG").upper()

ALLOWED_HOSTS = env_list(
    "DJANGO_ALLOWED_HOSTS",
    "127.0.0.1,localhost,10.32.21.70",
)
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.gis",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "storages",
    "rest_framework",
    "rest_framework_simplejwt",
    "locations",
    "users",
    "profiles",
    "posts",
    "moderation",
    "interactions",
    "notifications",
    "transactions",
    "payments",
    "files",
    "wallet",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

GDAL_LIBRARY_PATH = os.environ.get("GDAL_LIBRARY_PATH")
GEOS_LIBRARY_PATH = os.environ.get("GEOS_LIBRARY_PATH")
PROJ_LIBRARY_PATH = os.environ.get("PROJ_LIBRARY_PATH")

POSTGRES_DB = os.environ.get("POSTGRES_DB", "mytutor_db")
POSTGRES_USER = os.environ.get("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "postgres")
POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "127.0.0.1")
POSTGRES_PORT = os.environ.get("POSTGRES_PORT", "5432")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

if DATABASE_URL:
    DEFAULT_DATABASE = database_config_from_url(DATABASE_URL)
else:
    DEFAULT_DATABASE = {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "NAME": POSTGRES_DB,
        "USER": POSTGRES_USER,
        "PASSWORD": POSTGRES_PASSWORD,
        "HOST": POSTGRES_HOST,
        "PORT": POSTGRES_PORT,
        "CONN_MAX_AGE": env_int("DB_CONN_MAX_AGE", 30),
        "CONN_HEALTH_CHECKS": True,
    }

DATABASES = {"default": DEFAULT_DATABASE}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "users.CustomUser"

MEDIA_FILE_STORAGE = os.environ.get(
    "MEDIA_FILE_STORAGE",
    "cos" if IS_PRODUCTION else "local",
).strip().lower()
COS_S3_ADDRESSING_STYLE = os.environ.get("COS_S3_ADDRESSING_STYLE", "virtual")
COS_SECRET_ID = os.environ.get("COS_SECRET_ID", "")
COS_SECRET_KEY = os.environ.get("COS_SECRET_KEY", "")
COS_PUBLIC_BUCKET = os.environ.get(
    "COS_PUBLIC_BUCKET") or os.environ.get("COS_BUCKET", "")
COS_PUBLIC_REGION = os.environ.get(
    "COS_PUBLIC_REGION") or os.environ.get("COS_REGION", "")
COS_PUBLIC_BASE_URL = (
    os.environ.get("COS_PUBLIC_BASE_URL")
    or os.environ.get("COS_BASE_URL", "")
).rstrip("/")
COS_PRIVATE_BUCKET = os.environ.get("COS_PRIVATE_BUCKET", "")
COS_PRIVATE_REGION = os.environ.get("COS_PRIVATE_REGION", "")
COS_PRIVATE_BASE_URL = os.environ.get("COS_PRIVATE_BASE_URL", "").rstrip("/")
COS_UPLOAD_PREFIX = os.environ.get("COS_UPLOAD_PREFIX", "").strip("/")
COS_UPLOAD_MAX_SIZE = env_int("COS_UPLOAD_MAX_SIZE", 10 * 1024 * 1024)
COS_UPLOAD_PRESIGN_EXPIRES = env_int("COS_UPLOAD_PRESIGN_EXPIRES", 600)
COS_PUBLIC_ENDPOINT_URL = os.environ.get(
    "COS_PUBLIC_ENDPOINT_URL",
    os.environ.get(
        "COS_ENDPOINT_URL",
        f"https://cos.{COS_PUBLIC_REGION}.myqcloud.com" if COS_PUBLIC_REGION else "",
    ),
)
COS_PRIVATE_ENDPOINT_URL = os.environ.get(
    "COS_PRIVATE_ENDPOINT_URL",
    f"https://cos.{COS_PRIVATE_REGION}.myqcloud.com" if COS_PRIVATE_REGION else "",
)

STORAGES = {
    "default": {
        "BACKEND": (
            "config.storage_backends.COSPublicMediaStorage"
            if MEDIA_FILE_STORAGE == "cos"
            else "django.core.files.storage.FileSystemStorage"
        )
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

WECHAT_MINI_APPID = os.environ.get(
    "WECHAT_MINI_APPID") or os.environ.get("WECHAT_APPID", "")
WECHAT_MINI_SECRET = os.environ.get(
    "WECHAT_MINI_SECRET") or os.environ.get("WECHAT_SECRET", "")
WECHAT_MOCK_LOGIN = env_bool("WECHAT_MOCK_LOGIN", False)
WECHAT_CONTENT_SECURITY_ENABLED = env_bool(
    "WECHAT_CONTENT_SECURITY_ENABLED",
    bool(WECHAT_MINI_APPID and WECHAT_MINI_SECRET),
)
WECHAT_API_TIMEOUT_SECONDS = env_int("WECHAT_API_TIMEOUT_SECONDS", 10)
WECHAT_SUBSCRIBE_MINIPROGRAM_STATE = os.environ.get("WECHAT_SUBSCRIBE_MINIPROGRAM_STATE", "formal").strip().lower()
WECHAT_SUBSCRIBE_DEMAND_MATCH_TEMPLATE_ID = os.environ.get(
    "WECHAT_SUBSCRIBE_DEMAND_MATCH_TEMPLATE_ID",
    "8GxGP83DhOzSfzDIh6UrIef-a7n1zi1gNWcGofBLVkM",
)
WECHAT_SUBSCRIBE_APPLICATION_RESULT_TEMPLATE_ID = os.environ.get(
    "WECHAT_SUBSCRIBE_APPLICATION_RESULT_TEMPLATE_ID",
    "rhspvmA8IK0w0YBWktftC6coZ-L2q-vVu59irCC3-2E",
)
WECHAT_SUBSCRIBE_AUDIT_PASSED_TEMPLATE_ID = os.environ.get(
    "WECHAT_SUBSCRIBE_AUDIT_PASSED_TEMPLATE_ID",
    "PcF8yRyKxU3i3g5LZG691Enbk20GL1pmU8Eks9tjpDE",
)
WECHAT_SUBSCRIBE_ORDER_STATUS_TEMPLATE_ID = os.environ.get(
    "WECHAT_SUBSCRIBE_ORDER_STATUS_TEMPLATE_ID",
    "CRyNlH_cRPhpyn1Pym9y0AdRtQzj0CLFJNLle6Br4dU",
)
WECHAT_SUBSCRIBE_PAYMENT_RESULT_TEMPLATE_ID = os.environ.get("WECHAT_SUBSCRIBE_PAYMENT_RESULT_TEMPLATE_ID", "")
WECHAT_SUBSCRIBE_REFUND_RESULT_TEMPLATE_ID = os.environ.get(
    "WECHAT_SUBSCRIBE_REFUND_RESULT_TEMPLATE_ID",
    "oLqPTkBVCSLxBZZXpPYtt45LtZAhqXvBqGlNpmibZRw",
)
WECHAT_SUBSCRIBE_TEMPLATE_PAGES = env_json(
    "WECHAT_SUBSCRIBE_TEMPLATE_PAGES",
    {
        "demand_match": "pages/profile/matches",
        "application_result": "pages/profile/matches",
        "audit_passed": "pages/profile/posts",
        "order_status": "pages/profile/matches",
        "payment_result": "pages/profile/matches",
        "refund_result": "pages/profile/matches",
    },
)
WECHAT_SUBSCRIBE_TEMPLATE_DATA_MAPPINGS = env_json("WECHAT_SUBSCRIBE_TEMPLATE_DATA_MAPPINGS", {})
if not WECHAT_SUBSCRIBE_TEMPLATE_DATA_MAPPINGS:
    WECHAT_SUBSCRIBE_TEMPLATE_DATA_MAPPINGS = {
        "demand_match": {
            "sender": "thing8",
            "type": "thing6",
        },
        "application_result": {
            "result": "phrase1",
            "note": "thing5",
        },
        "audit_passed": {
            "result": "phrase1",
            "review_time": "date3",
        },
        "order_status": {
            "order_status": "phrase3",
            "order_content": "thing9",
            "payment_progress": "thing21",
        },
        "refund_result": {
            "refund_amount": "amount1",
            "refund_method": "phrase3",
            "item_name": "thing9",
        },
    }
REFERRAL_DEFAULT_COMMISSION_RATE = os.environ.get(
    "REFERRAL_DEFAULT_COMMISSION_RATE", "0.20")
REFERRAL_MAX_COMMISSION_RATE = os.environ.get(
    "REFERRAL_MAX_COMMISSION_RATE", "0.50")
REFERRAL_FIRST_ORDER_ONLY = env_bool("REFERRAL_FIRST_ORDER_ONLY", True)
REFERRAL_REWARD_HOLD_DAYS = env_int("REFERRAL_REWARD_HOLD_DAYS", 3)
REFERRAL_QR_PAGE = os.environ.get(
    "REFERRAL_QR_PAGE", "pages/invite/landing").strip()
REFERRAL_QR_WIDTH = env_int("REFERRAL_QR_WIDTH", 430)
WECHAT_PAY_MODE = os.environ.get(
    "WECHAT_PAY_MODE", "mock" if not IS_PRODUCTION else "wechat").strip().lower()
WECHAT_PAY_MCH_ID = os.environ.get(
    "WECHAT_PAY_MCH_ID") or os.environ.get("WECHAT_MCH_ID", "")
WECHAT_PAY_SERIAL_NO = os.environ.get("WECHAT_PAY_SERIAL_NO", "")
WECHAT_PAY_PRIVATE_KEY_PATH = os.environ.get("WECHAT_PAY_PRIVATE_KEY_PATH", "")
WECHAT_PAY_PLATFORM_CERT_PATH = os.environ.get(
    "WECHAT_PAY_PLATFORM_CERT_PATH", "")
WECHAT_PAY_PUBLIC_KEY_ID = os.environ.get("WECHAT_PAY_PUBLIC_KEY_ID", "")
WECHAT_PAY_PUBLIC_KEY_PATH = os.environ.get("WECHAT_PAY_PUBLIC_KEY_PATH", "")
WECHAT_PAY_API_V3_KEY = os.environ.get(
    "WECHAT_PAY_API_V3_KEY") or os.environ.get("WECHAT_PAY_KEY", "")
WECHAT_PAY_CERT = os.environ.get("WECHAT_PAY_CERT", "")
WECHAT_PAY_NOTIFY_URL = os.environ.get("WECHAT_PAY_NOTIFY_URL", "")
WECHAT_PAY_REFUND_NOTIFY_URL = os.environ.get(
    "WECHAT_PAY_REFUND_NOTIFY_URL", "")
SMS_DELIVERY_BACKEND = os.environ.get("SMS_DELIVERY_BACKEND", "console")
TENCENT_SMS_SECRET_ID = os.environ.get("TENCENT_SMS_SECRET_ID", "")
TENCENT_SMS_SECRET_KEY = os.environ.get("TENCENT_SMS_SECRET_KEY", "")
TENCENT_SMS_SDK_APP_ID = os.environ.get("TENCENT_SMS_SDK_APP_ID", "")
TENCENT_SMS_SIGN_NAME = os.environ.get("TENCENT_SMS_SIGN_NAME", "")
TENCENT_SMS_TEMPLATE_ID = os.environ.get("TENCENT_SMS_TEMPLATE_ID", "")
TENCENT_SMS_REGION = os.environ.get("TENCENT_SMS_REGION", "ap-guangzhou")
TENCENT_SMS_ENDPOINT = os.environ.get(
    "TENCENT_SMS_ENDPOINT", "sms.tencentcloudapi.com")
TENCENT_SMS_API_VERSION = os.environ.get(
    "TENCENT_SMS_API_VERSION", "2021-01-11")
TENCENT_SMS_IS_INTERNATIONAL = env_bool("TENCENT_SMS_IS_INTERNATIONAL", False)
TENCENT_SMS_TEMPLATE_PARAMS = env_list(
    "TENCENT_SMS_TEMPLATE_PARAMS", "code,ttl_minutes")
TENCENT_MAP_KEY = os.environ.get("TENCENT_MAP_KEY", "")
TENCENT_MAP_TIMEOUT_SECONDS = env_int("TENCENT_MAP_TIMEOUT_SECONDS", 6)

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_ORIGIN_REGEXES = [
    r"^https?://localhost(:\d+)?$",
    r"^https?://127\.0\.0\.1(:\d+)?$",
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
    ),
    "DEFAULT_PARSER_CLASSES": (
        "rest_framework.parsers.JSONParser",
    ),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 15,
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=14),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": False,
    "SIGNING_KEY": os.environ.get("JWT_SECRET", SECRET_KEY),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
}

REDIS_URL = os.environ.get("REDIS_URL", "")
CACHE_URL = os.environ.get("CACHE_URL", REDIS_URL)
ASYNC_TASKS_ENABLED = env_bool("ASYNC_TASKS_ENABLED", IS_PRODUCTION)
POST_LIST_CACHE_TTL = env_int("POST_LIST_CACHE_TTL", 15)
EMAIL_PROVIDER = os.environ.get("EMAIL_PROVIDER", "mock").strip().lower()
EMAIL_VERIFY_EXPIRE_MINUTES = env_int("EMAIL_VERIFY_EXPIRE_MINUTES", 5)
EMAIL_VERIFY_COOLDOWN_SECONDS = env_int("EMAIL_VERIFY_COOLDOWN_SECONDS", 60)
EMAIL_VERIFY_IP_HOURLY_LIMIT = env_int("EMAIL_VERIFY_IP_HOURLY_LIMIT", 20)

if CACHE_URL and CACHE_URL.strip().lower() not in {"local", "locmem", "memory"}:
    CACHES = {
        "default": {
            "BACKEND": "django_redis.cache.RedisCache",
            "LOCATION": CACHE_URL,
            "OPTIONS": {
                "CLIENT_CLASS": "django_redis.client.DefaultClient",
            },
            "KEY_PREFIX": "my-tutor-app",
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "my-tutor-app",
        }
    }

CELERY_BROKER_URL = os.environ.get(
    "CELERY_BROKER_URL", REDIS_URL or "memory://")
CELERY_RESULT_BACKEND = os.environ.get(
    "CELERY_RESULT_BACKEND", REDIS_URL or "cache+memory://")
CELERY_TASK_ALWAYS_EAGER = env_bool("CELERY_TASK_ALWAYS_EAGER", DEBUG)
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_ENABLE_UTC = False
CELERY_BEAT_SCHEDULE = {
    "finalize-expired-orders": {
        "task": "transactions.finalize_expired_orders",
        "schedule": max(env_int("ORDER_TIMEOUT_SWEEP_INTERVAL", 60), 5),
    },
    "process-payment-timeout-orders": {
        "task": "transactions.process_payment_timeout_orders",
        "schedule": max(env_int("PAYMENT_TIMEOUT_SWEEP_INTERVAL", 60), 10),
    },
    "auto-complete-protection-orders": {
        "task": "transactions.auto_complete_protection_orders",
        "schedule": max(env_int("PROTECTION_AUTO_COMPLETE_INTERVAL", 60), 10),
    },
    "sync-processing-refunds": {
        "task": "transactions.sync_processing_refunds",
        "schedule": max(env_int("REFUND_SYNC_INTERVAL", 60), 10),
    },
    "retry-pending-decision-notices": {
        "task": "transactions.retry_pending_decision_notices",
        "schedule": max(env_int("DECISION_NOTICE_RETRY_INTERVAL", 120), 30),
    },
    "process-complaint-response-timeouts": {
        "task": "transactions.process_complaint_response_timeouts",
        "schedule": max(env_int("COMPLAINT_RESPONSE_TIMEOUT_INTERVAL", 60), 30),
    },
    "release-pending-referral-rewards": {
        "task": "transactions.release_pending_referral_rewards",
        "schedule": max(env_int("REFERRAL_REWARD_RELEASE_INTERVAL", 300), 30),
    },
    "process-teacher-score-jobs": {
        "task": "users.process_teacher_score_jobs",
        "schedule": max(env_int("TEACHER_SCORE_JOB_INTERVAL", 30), 5),
    },
}

WHITENOISE_MAX_AGE = env_int(
    "WHITENOISE_MAX_AGE", 31536000 if IS_PRODUCTION else 0)

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = env_bool("DJANGO_USE_X_FORWARDED_HOST", False)
SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", False)
SESSION_COOKIE_SECURE = env_bool("DJANGO_SESSION_COOKIE_SECURE", IS_PRODUCTION)
CSRF_COOKIE_SECURE = env_bool("DJANGO_CSRF_COOKIE_SECURE", IS_PRODUCTION)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s %(levelname)s [%(name)s] %(message)s",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
        }
    },
    "root": {
        "handlers": ["console"],
        "level": LOG_LEVEL,
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        }
    },
}

validate_runtime_configuration(globals())
# --- Nginx 与 HTTPS 代理信任配置 ---
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True
CSRF_TRUSTED_ORIGINS = ['https://api.ygtutor.cn', 'https://ygtutor.cn']
FORCE_SCRIPT_NAME = os.environ.get("FORCE_SCRIPT_NAME") or None
SESSION_COOKIE_NAME = os.environ.get("SESSION_COOKIE_NAME", "sessionid")
CSRF_COOKIE_NAME = os.environ.get("CSRF_COOKIE_NAME", "csrftoken")
