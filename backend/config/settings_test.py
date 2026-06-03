import os


os.environ["DJANGO_ENV"] = "test"
os.environ["DJANGO_DEBUG"] = "0"
os.environ["MEDIA_FILE_STORAGE"] = "local"
os.environ["WECHAT_PAY_MODE"] = "mock"
os.environ["WECHAT_MOCK_LOGIN"] = "1"
os.environ["WECHAT_CONTENT_SECURITY_ENABLED"] = "0"
os.environ["SMS_DELIVERY_BACKEND"] = "console"
os.environ["EMAIL_PROVIDER"] = "mock"
os.environ["ASYNC_TASKS_ENABLED"] = "0"
os.environ["CELERY_TASK_ALWAYS_EAGER"] = "1"
os.environ["CELERY_TASK_EAGER_PROPAGATES"] = "1"
os.environ["CACHE_URL"] = "locmem"
os.environ.setdefault("DATABASE_URL", "")
os.environ.setdefault("POSTGRES_DB", "mytutor_db")
os.environ.setdefault("POSTGRES_USER", "postgres")
os.environ.setdefault("POSTGRES_PASSWORD", "postgres")
os.environ.setdefault("POSTGRES_HOST", "db")
os.environ.setdefault("POSTGRES_PORT", "5432")

from .settings import *  # noqa


DJANGO_ENV = "test"
IS_PRODUCTION = False
DEBUG = False

MEDIA_FILE_STORAGE = "local"
WECHAT_PAY_MODE = "mock"
WECHAT_MOCK_LOGIN = True
WECHAT_CONTENT_SECURITY_ENABLED = False
SMS_DELIVERY_BACKEND = "console"
EMAIL_PROVIDER = "mock"
ASYNC_TASKS_ENABLED = False
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
FORCE_SCRIPT_NAME = None
USE_X_FORWARDED_HOST = False

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "my-tutor-app-tests",
    }
}

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

DATABASES["default"]["TEST"] = {
    "NAME": os.environ.get("POSTGRES_TEST_DB", "test_mytutor_db"),
}
