from types import SimpleNamespace
from unittest.mock import MagicMock
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from config.runtime import validate_runtime_configuration


class RuntimeConfigurationTests(SimpleTestCase):
    def _production_settings(self, **overrides):
        values = {
            "IS_PRODUCTION": True,
            "DEBUG": False,
            "SECRET_KEY": "production-secret",
            "ALLOWED_HOSTS": ["api.example.com"],
            "POSTGRES_HOST": "db.example.com",
            "POSTGRES_DB": "mytutor",
            "POSTGRES_USER": "app",
            "POSTGRES_PASSWORD": "pw",
            "DEFAULT_DATABASE": {
                "ENGINE": "django.contrib.gis.db.backends.postgis",
            },
            "ASYNC_TASKS_ENABLED": True,
            "REDIS_URL": "redis://cache.example.com:6379/0",
            "CACHE_URL": "redis://cache.example.com:6379/0",
            "CELERY_BROKER_URL": "redis://cache.example.com:6379/0",
            "CELERY_RESULT_BACKEND": "redis://cache.example.com:6379/0",
            "MEDIA_FILE_STORAGE": "cos",
            "COS_SECRET_ID": "secret-id",
            "COS_SECRET_KEY": "secret-key",
            "COS_PUBLIC_BUCKET": "bucket-public-1250000000",
            "COS_PUBLIC_REGION": "ap-shanghai",
            "COS_PRIVATE_BUCKET": "bucket-private-1250000000",
            "COS_PRIVATE_REGION": "ap-shanghai",
            "WECHAT_MOCK_LOGIN": False,
            "WECHAT_PAY_MODE": "wechat",
            "WECHAT_MINI_APPID": "wx123",
            "WECHAT_PAY_MCH_ID": "1900000109",
            "WECHAT_PAY_SERIAL_NO": "serial-no",
            "WECHAT_PAY_PRIVATE_KEY_PATH": "/app/certs/apiclient_key.pem",
            "WECHAT_PAY_PUBLIC_KEY_ID": "PUB_KEY_ID_123",
            "WECHAT_PAY_PUBLIC_KEY_PATH": "/app/certs/wechatpay_public_key.pem",
            "WECHAT_PAY_API_V3_KEY": "0123456789abcdef0123456789abcdef",
            "WECHAT_PAY_NOTIFY_URL": "https://api.example.com/api/payments/wechat/callback/",
            "WECHAT_PAY_REFUND_NOTIFY_URL": "https://api.example.com/api/payments/wechat/refund-callback/",
        }
        values.update(overrides)
        return SimpleNamespace(**values)

    def test_validate_runtime_configuration_accepts_valid_production_config(self):
        validate_runtime_configuration(self._production_settings())

    def test_validate_runtime_configuration_rejects_local_storage_in_production(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_runtime_configuration(self._production_settings(MEDIA_FILE_STORAGE="local"))

    def test_validate_runtime_configuration_rejects_default_secret_in_production(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_runtime_configuration(self._production_settings(SECRET_KEY="replace-me-in-production"))

    def test_validate_runtime_configuration_rejects_non_postgis_database_in_production(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_runtime_configuration(
                self._production_settings(
                    DEFAULT_DATABASE={"ENGINE": "django.db.backends.sqlite3"},
                )
            )

    def test_validate_runtime_configuration_requires_redis_in_production(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_runtime_configuration(self._production_settings(REDIS_URL=""))

    def test_validate_runtime_configuration_rejects_mock_integrations_in_production(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_runtime_configuration(
                self._production_settings(
                    WECHAT_MOCK_LOGIN=True,
                    WECHAT_PAY_MODE="mock",
                )
            )

    def test_validate_runtime_configuration_accepts_disabled_wechat_pay_in_production(self):
        validate_runtime_configuration(
            self._production_settings(
                WECHAT_PAY_MODE="disabled",
                WECHAT_PAY_MCH_ID="",
                WECHAT_PAY_SERIAL_NO="",
                WECHAT_PAY_PRIVATE_KEY_PATH="",
                WECHAT_PAY_PUBLIC_KEY_ID="",
                WECHAT_PAY_PUBLIC_KEY_PATH="",
                WECHAT_PAY_API_V3_KEY="",
                WECHAT_PAY_NOTIFY_URL="",
                WECHAT_PAY_REFUND_NOTIFY_URL="",
            )
        )

    def test_validate_runtime_configuration_requires_wechat_pay_verification_material(self):
        with self.assertRaises(ImproperlyConfigured):
            validate_runtime_configuration(
                self._production_settings(
                    WECHAT_PAY_PUBLIC_KEY_ID="",
                    WECHAT_PAY_PUBLIC_KEY_PATH="",
                    WECHAT_PAY_PLATFORM_CERT_PATH="",
                )
            )


class HealthCheckViewTests(APITestCase):
    def test_health_endpoint_returns_ok_when_dependencies_are_ready(self):
        response = self.client.get(reverse("api-health"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "ok")

    @patch("config.views.cache")
    @patch("config.views.connections")
    def test_health_endpoint_returns_503_when_dependencies_fail(self, mocked_connections, mocked_cache):
        mocked_connection = MagicMock()
        mocked_connection.cursor.side_effect = RuntimeError("db down")
        mocked_connections.__getitem__.return_value = mocked_connection
        mocked_cache.set.side_effect = RuntimeError("cache down")

        response = self.client.get(reverse("api-health"))

        self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(response.data["status"], "degraded")
