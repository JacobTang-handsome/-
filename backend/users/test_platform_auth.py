from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from users.models import PlatformSettings, UserLoginBinding
from users.platform import clear_platform_settings_cache


User = get_user_model()


class PlatformAuthFlowTests(TestCase):
    def setUp(self):
        clear_platform_settings_cache()
        self.client = APIClient()
        self.settings = PlatformSettings.objects.get_or_create(singleton_key=1)[0]

    def tearDown(self):
        clear_platform_settings_cache()

    def test_public_platform_settings_endpoint_returns_summary(self):
        response = self.client.get(reverse("public-platform-settings"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("enable_phone_login", response.data)
        self.assertIn("enable_wechat_login", response.data)
        self.assertEqual(response.data["enable_phone_login"], False)
        self.assertEqual(response.data["enable_wechat_login"], True)

    def test_phone_login_request_rejected_when_disabled(self):
        self.settings.enable_phone_login = False
        self.settings.save()

        response = self.client.post(
            reverse("auth-phone-request-code"),
            {
                "phone": "13800000000",
                "purpose": "login",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    @override_settings(WECHAT_MOCK_LOGIN=True)
    def test_unbound_wechat_login_returns_bind_token(self):
        response = self.client.post(
            reverse("auth-wechat"),
            {
                "code": "mock-wechat-code",
                "role": "teacher",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["needs_phone_bind"])
        self.assertIn("bind_token", response.data)

    @override_settings(WECHAT_MOCK_LOGIN=True, DEBUG=True)
    def test_wechat_bind_reuses_existing_phone_account(self):
        user = User.objects.create_user(
            phone="13800000000",
            nickname="phone-user",
            role="teacher",
        )

        login_response = self.client.post(
            reverse("auth-wechat"),
            {
                "code": "mock-bind-code",
                "role": "teacher",
            },
            format="json",
        )
        self.assertEqual(login_response.status_code, 200)
        self.assertTrue(login_response.data["needs_phone_bind"])

        code_response = self.client.post(
            reverse("auth-phone-request-code"),
            {
                "phone": "13800000000",
                "purpose": "bind",
                "bind_token": login_response.data["bind_token"],
            },
            format="json",
        )
        self.assertEqual(code_response.status_code, 201)

        bind_response = self.client.post(
            reverse("auth-wechat-bind"),
            {
                "bind_token": login_response.data["bind_token"],
                "phone": "13800000000",
                "code": code_response.data["debug_code"],
            },
            format="json",
        )

        self.assertEqual(bind_response.status_code, 200)
        self.assertEqual(bind_response.data["user"]["id"], user.id)
        self.assertTrue(
            UserLoginBinding.objects.filter(
                user=user,
                provider=UserLoginBinding.Provider.WECHAT_MP,
            ).exists()
        )

    @override_settings(WECHAT_MOCK_LOGIN=True)
    def test_wechat_phone_login_creates_user_and_binds_wechat(self):
        response = self.client.post(
            reverse("auth-wechat-phone-login"),
            {
                "phone_code": "mock-phone-13900001234",
                "login_code": "mock-wechat-phone-login",
                "role": "teacher",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["phone"], "13900001234")
        self.assertEqual(response.data["user"]["role"], "teacher")
        user = User.objects.get(id=response.data["user"]["id"])
        self.assertTrue(
            UserLoginBinding.objects.filter(
                user=user,
                provider=UserLoginBinding.Provider.PHONE,
                identifier="13900001234",
            ).exists()
        )
        self.assertTrue(
            UserLoginBinding.objects.filter(
                user=user,
                provider=UserLoginBinding.Provider.WECHAT_MP,
            ).exists()
        )

    @override_settings(WECHAT_MOCK_LOGIN=True)
    def test_wechat_phone_login_with_bind_token_reuses_existing_phone_account(self):
        user = User.objects.create_user(
            phone="13800000002",
            nickname="phone-user",
            role="employer",
        )

        login_response = self.client.post(
            reverse("auth-wechat"),
            {
                "code": "mock-bind-phone-login",
                "role": "teacher",
            },
            format="json",
        )
        self.assertEqual(login_response.status_code, 200)
        self.assertTrue(login_response.data["needs_phone_bind"])

        response = self.client.post(
            reverse("auth-wechat-phone-login"),
            {
                "phone_code": "mock-phone-13800000002",
                "bind_token": login_response.data["bind_token"],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["id"], user.id)
        self.assertTrue(
            UserLoginBinding.objects.filter(
                user=user,
                provider=UserLoginBinding.Provider.WECHAT_MP,
            ).exists()
        )


class TokenAndPermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_me_endpoint_requires_authentication(self):
        response = self.client.get(reverse("users-me"))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token_endpoint_returns_new_access_token(self):
        user = User.objects.create_user(
            username="token_refresh_user",
            phone="13800000001",
            nickname="token-refresh-user",
            role="teacher",
        )
        refresh = RefreshToken.for_user(user)

        response = self.client.post(
            reverse("token-refresh"),
            {"refresh": str(refresh)},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
