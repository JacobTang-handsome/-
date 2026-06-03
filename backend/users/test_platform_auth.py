import json
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from users.models import PlatformSettings, UserLoginBinding
from users.auth_services import issue_phone_verification_code, send_phone_verification_code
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

    @override_settings(WECHAT_MOCK_LOGIN=True, DEBUG=True)
    def test_wechat_bind_updates_existing_phone_account_to_selected_teacher_role(self):
        user = User.objects.create_user(
            phone="13800000003",
            nickname="existing-employer",
            role="employer",
        )

        login_response = self.client.post(
            reverse("auth-wechat"),
            {
                "code": "mock-bind-role-upgrade",
                "role": "teacher",
            },
            format="json",
        )
        self.assertEqual(login_response.status_code, 200)

        code_response = self.client.post(
            reverse("auth-phone-request-code"),
            {
                "phone": "13800000003",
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
                "phone": "13800000003",
                "code": code_response.data["debug_code"],
            },
            format="json",
        )

        self.assertEqual(bind_response.status_code, 200)
        self.assertEqual(bind_response.data["user"]["id"], user.id)
        self.assertEqual(bind_response.data["user"]["role"], "teacher")
        user.refresh_from_db()
        self.assertEqual(user.role, "teacher")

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
        self.assertEqual(response.data["user"]["role"], "teacher")
        user.refresh_from_db()
        self.assertEqual(user.role, "teacher")
        self.assertTrue(
            UserLoginBinding.objects.filter(
                user=user,
                provider=UserLoginBinding.Provider.WECHAT_MP,
            ).exists()
        )


class PhoneVerificationSmsTests(SimpleTestCase):
    @override_settings(
        SMS_DELIVERY_BACKEND="tencentcloud",
        TENCENT_SMS_SECRET_ID="secret-id",
        TENCENT_SMS_SECRET_KEY="secret-key",
        TENCENT_SMS_SDK_APP_ID="1400006666",
        TENCENT_SMS_SIGN_NAME="MyTutor",
        TENCENT_SMS_TEMPLATE_ID="123456",
        TENCENT_SMS_REGION="ap-guangzhou",
        TENCENT_SMS_ENDPOINT="sms.tencentcloudapi.com",
        TENCENT_SMS_API_VERSION="2021-01-11",
        TENCENT_SMS_IS_INTERNATIONAL=False,
        TENCENT_SMS_TEMPLATE_PARAMS=["code", "ttl_minutes"],
    )
    @patch("users.auth_services.requests.post")
    def test_tencentcloud_sms_backend_sends_expected_payload(self, post_mock):
        response_mock = Mock()
        response_mock.json.return_value = {
            "Response": {
                "SendStatusSet": [
                    {
                        "PhoneNumber": "+8613800000000",
                        "Code": "Ok",
                        "Message": "send success",
                    }
                ],
                "RequestId": "request-id",
            }
        }
        post_mock.return_value = response_mock

        send_phone_verification_code("13800000000", "123456", purpose="login")

        self.assertEqual(post_mock.call_count, 1)
        _, kwargs = post_mock.call_args
        self.assertEqual(kwargs["headers"]["X-TC-Action"], "SendSms")
        self.assertEqual(kwargs["headers"]["X-TC-Version"], "2021-01-11")
        body = json.loads(kwargs["data"].decode("utf-8"))
        self.assertEqual(body["PhoneNumberSet"], ["+8613800000000"])
        self.assertEqual(body["SmsSdkAppId"], "1400006666")
        self.assertEqual(body["SignName"], "MyTutor")
        self.assertEqual(body["TemplateId"], "123456")
        self.assertEqual(body["TemplateParamSet"], ["123456", "5"])

    @override_settings(
        SMS_DELIVERY_BACKEND="tencentcloud",
        TENCENT_SMS_SECRET_ID="secret-id",
        TENCENT_SMS_SECRET_KEY="secret-key",
        TENCENT_SMS_SDK_APP_ID="1400006666",
        TENCENT_SMS_SIGN_NAME="MyTutor",
        TENCENT_SMS_TEMPLATE_ID="123456",
        TENCENT_SMS_REGION="ap-guangzhou",
        TENCENT_SMS_ENDPOINT="sms.tencentcloudapi.com",
        TENCENT_SMS_API_VERSION="2021-01-11",
        TENCENT_SMS_IS_INTERNATIONAL=False,
        TENCENT_SMS_TEMPLATE_PARAMS=["code"],
    )
    @patch("users.auth_services.requests.post")
    def test_tencentcloud_sms_backend_raises_for_failed_status(self, post_mock):
        response_mock = Mock()
        response_mock.json.return_value = {
            "Response": {
                "SendStatusSet": [
                    {
                        "PhoneNumber": "+8613800000000",
                        "Code": "FailedOperation.TemplateParamSetNotMatchApprovedTemplate",
                        "Message": "request content does not match the template content",
                    }
                ],
                "RequestId": "request-id",
            }
        }
        post_mock.return_value = response_mock

        with self.assertRaises(ValueError):
            send_phone_verification_code("13800000000", "123456", purpose="login")

    @override_settings(
        SMS_DELIVERY_BACKEND="tencentcloud",
        TENCENT_SMS_SECRET_ID="secret-id",
        TENCENT_SMS_SECRET_KEY="secret-key",
        TENCENT_SMS_SDK_APP_ID="1400006666",
        TENCENT_SMS_SIGN_NAME="MyTutor",
        TENCENT_SMS_TEMPLATE_ID="123456",
        TENCENT_SMS_REGION="ap-guangzhou",
        TENCENT_SMS_ENDPOINT="sms.tencentcloudapi.com",
        TENCENT_SMS_API_VERSION="2021-01-11",
        TENCENT_SMS_IS_INTERNATIONAL=False,
        TENCENT_SMS_TEMPLATE_PARAMS=["code"],
        DEBUG=False,
    )
    @patch("users.auth_services.requests.post")
    def test_tencentcloud_sms_backend_maps_daily_limit_error_to_chinese_message(self, post_mock):
        response_mock = Mock()
        response_mock.json.return_value = {
            "Response": {
                "SendStatusSet": [
                    {
                        "PhoneNumber": "+8613800000000",
                        "Code": "LimitExceeded.PhoneNumberDailyLimit",
                        "Message": "the number of sms messages sent from a single mobile number every day exceeds the upper limit",
                    }
                ],
                "RequestId": "request-id",
            }
        }
        post_mock.return_value = response_mock

        with self.assertRaisesRegex(ValueError, "该手机号今日接收验证码次数已达上限，请明天再试或更换手机号"):
            send_phone_verification_code("13800000000", "123456", purpose="login")


    @override_settings(
        SMS_DELIVERY_BACKEND="tencentcloud",
        TENCENT_SMS_SECRET_ID="secret-id",
        TENCENT_SMS_SECRET_KEY="secret-key",
        TENCENT_SMS_SDK_APP_ID="1400006666",
        TENCENT_SMS_SIGN_NAME="MyTutor",
        TENCENT_SMS_TEMPLATE_ID="123456",
        TENCENT_SMS_REGION="ap-guangzhou",
        TENCENT_SMS_ENDPOINT="sms.tencentcloudapi.com",
        TENCENT_SMS_API_VERSION="2021-01-11",
        TENCENT_SMS_IS_INTERNATIONAL=False,
        TENCENT_SMS_TEMPLATE_PARAMS=["code"],
        DEBUG=False,
    )
    @patch("users.auth_services.requests.post")
    def test_tencentcloud_sms_daily_limit_can_be_bypassed_for_login(self, post_mock):
        response_mock = Mock()
        response_mock.json.return_value = {
            "Response": {
                "SendStatusSet": [
                    {
                        "PhoneNumber": "+8613800000000",
                        "Code": "LimitExceeded.PhoneNumberDailyLimit",
                        "Message": "the number of sms messages sent from a single mobile number every day exceeds the upper limit",
                    }
                ],
                "RequestId": "request-id",
            }
        }
        post_mock.return_value = response_mock

        _, payload = issue_phone_verification_code(phone="13800000000", purpose="login")

        self.assertRegex(payload["debug_code"], r"^\d{6}$")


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
