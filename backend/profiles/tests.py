from decimal import Decimal
from datetime import timedelta
from unittest.mock import patch
from unittest.mock import MagicMock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from posts.models import Post
from users.wechat_security import WeChatContentSecurityViolation

from .models import Resume, SchoolEmailRule, StudentEmailVerificationCode, UserProfile


User = get_user_model()


class UserProfileMeUpsertTests(APITestCase):
    def test_patch_me_creates_profile_for_new_teacher(self):
        user = User.objects.create_user(
            username="new_teacher_profile_user",
            wechat_openid="wx_new_teacher_profile_user",
            password="pass123456",
            role="teacher",
        )
        client = APIClient()
        client.force_authenticate(user)

        response = client.patch(
            reverse("user-profiles-me"),
            {
                "real_name": "New Teacher",
                "gender": "female",
                "location_province": "广东省",
                "location_city": "深圳市",
                "location_district": "南山区",
                "location_street": "科技园",
                "location_text": "广东省深圳市南山区科技园",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        profile = UserProfile.objects.get(user=user)
        self.assertEqual(profile.real_name, "New Teacher")
        self.assertEqual(profile.gender, "female")
        self.assertEqual(profile.location_text, "广东省深圳市南山区科技园")

    def test_patch_me_updates_existing_profile_owned_by_current_user(self):
        user = User.objects.create_user(
            username="existing_profile_user",
            wechat_openid="wx_existing_profile_user",
            password="pass123456",
            role="teacher",
        )
        profile = UserProfile.objects.create(user=user, real_name="Old Name")
        client = APIClient()
        client.force_authenticate(user)

        response = client.patch(
            reverse("user-profiles-me"),
            {"real_name": "Updated Name"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        profile.refresh_from_db()
        self.assertEqual(profile.real_name, "Updated Name")
        self.assertEqual(profile.user_id, user.id)


class StudentEmailVerificationTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="student_email_user",
            wechat_openid="wx_student_email_user",
            password="pass123456",
            phone="13699990000",
            nickname="Student Email User",
            role="teacher",
        )
        SchoolEmailRule.objects.update_or_create(
            school_code="cuhksz",
            defaults={
                "school_name": "香港中文大学（深圳）",
                "school_type": "university",
                "domains": ["link.cuhk.edu.cn"],
                "local_part_regex": "^[0-9]{9}$",
                "student_id_extract_regex": "^([0-9]{9})$",
                "education_level": None,
                "example": "123456789@link.cuhk.edu.cn",
                "is_active": True,
            },
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_valid_school_email_can_send_code(self):
        response = self.client.post("/api/student-verification/send-code/", {"email": "123456789@link.cuhk.edu.cn"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["school_name"], "香港中文大学（深圳）")
        self.assertIn("debug_code", response.data)

    def test_unsupported_domain_cannot_send_code(self):
        response = self.client.post("/api/student-verification/send-code/", {"email": "123456789@example.com"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["detail"], "当前暂不支持该学校邮箱认证")

    def test_invalid_local_part_cannot_send_code(self):
        response = self.client.post("/api/student-verification/send-code/", {"email": "abc@link.cuhk.edu.cn"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["detail"], "邮箱格式不符合该学校学生邮箱规则")

    def test_wrong_code_returns_clear_error(self):
        self.client.post("/api/student-verification/send-code/", {"email": "123456789@link.cuhk.edu.cn"}, format="json")
        response = self.client.post("/api/student-verification/verify-code/", {"email": "123456789@link.cuhk.edu.cn", "code": "000000"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["detail"], "验证码错误")

    def test_expired_code_returns_clear_error(self):
        send_response = self.client.post("/api/student-verification/send-code/", {"email": "123456789@link.cuhk.edu.cn"}, format="json")
        StudentEmailVerificationCode.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
        response = self.client.post(
            "/api/student-verification/verify-code/",
            {"email": "123456789@link.cuhk.edu.cn", "code": send_response.data["debug_code"]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["detail"], "验证码已过期，请重新获取")

    def test_verify_success_updates_profile_and_resume(self):
        send_response = self.client.post("/api/student-verification/send-code/", {"email": "123456789@link.cuhk.edu.cn"}, format="json")
        response = self.client.post(
            "/api/student-verification/verify-code/",
            {"email": "123456789@link.cuhk.edu.cn", "code": send_response.data["debug_code"]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        profile = UserProfile.objects.get(user=self.user)
        self.assertTrue(profile.is_student_verified)
        self.assertEqual(profile.verified_school_code, "cuhksz")
        self.assertEqual(profile.verified_school_name, "香港中文大学（深圳）")
        self.assertEqual(profile.verified_school_email, "123456789@link.cuhk.edu.cn")
        self.assertEqual(profile.student_id, "123456789")
        self.assertEqual(profile.student_verified_method, "school_email")
        self.assertIsNotNone(profile.student_verified_at)
        resume = Resume.objects.get(user=self.user)
        self.assertEqual(resume.school, "香港中文大学（深圳）")
        self.assertEqual(resume.education_verification_method, "school_email")
        self.assertEqual(resume.chsi_verification_status, "verified")

    def test_status_returns_verified_profile(self):
        profile = UserProfile.objects.create(
            user=self.user,
            is_student_verified=True,
            verified_school_code="cuhksz",
            verified_school_name="香港中文大学（深圳）",
            verified_school_email="123456789@link.cuhk.edu.cn",
            student_id="123456789",
            student_verified_at=timezone.now(),
            student_verified_method="school_email",
        )
        response = self.client.get("/api/student-verification/status/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["is_verified"])
        self.assertEqual(response.data["school_code"], profile.verified_school_code)

    def test_repeat_send_within_cooldown_is_limited(self):
        self.client.post("/api/student-verification/send-code/", {"email": "123456789@link.cuhk.edu.cn"}, format="json")
        response = self.client.post("/api/student-verification/send-code/", {"email": "123456789@link.cuhk.edu.cn"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["detail"], "验证码已发送，请 60 秒后再试")

    @patch("profiles.student_verification.settings.DEBUG", False)
    @patch("profiles.student_verification.settings.IS_PRODUCTION", True)
    def test_production_response_has_no_debug_code(self):
        response = self.client.post("/api/student-verification/send-code/", {"email": "123456789@link.cuhk.edu.cn"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("debug_code", response.data)


class PublicProfileApiTests(APITestCase):
    def create_user(self, suffix, *, role="employer"):
        user = User.objects.create_user(
            username=f"public_user_{suffix}",
            wechat_openid=f"wx_public_{suffix}",
            password="pass123456",
            phone=f"1360000{suffix:04d}",
            nickname=f"Public User {suffix}",
            avatar_url=f"https://example.com/avatar-{suffix}.png",
            role=role,
        )
        UserProfile.objects.create(
            user=user,
            real_name=f"Real Name {suffix}",
            gender="female" if role == "teacher" else "male",
            chsi_code=f"CHSI-{suffix}",
            location_text="Shanghai",
            employer_student_grade="Grade 10" if role == "employer" else "",
            employer_target_subject="Math" if role == "employer" else "",
            employer_budget_note="200/h" if role == "employer" else "",
            employer_requirements="Patient and responsible" if role == "employer" else "",
            is_chsi_verified=role == "teacher",
            chsi_result_payload={"secret": True},
        )
        if role == "teacher":
            Resume.objects.create(
                user=user,
                education="bachelor",
                school="Example University",
                major="Mathematics",
                current_grade="Senior",
                subject_tags=["Math", "Olympiad"],
                intro="Responsible",
                experience="Three years experience",
                teaching_years=3,
                personality_traits="Patient",
                hobbies="Reading",
                chsi_verification_status="verified",
                chsi_verification_note="Verified",
                chsi_payload={"secret": True},
            )
        return user

    def api_client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def create_post(self, author, subject):
        post_type = Post.PostType.STUDENT if author.role == "teacher" else Post.PostType.PARENT
        return Post.objects.create(
            author=author,
            post_type=post_type,
            subject=subject,
            content="Public profile test post",
            unlock_fee=Decimal("100.00"),
            review_status=Post.ReviewStatus.APPROVED,
            reviewed_at=timezone.now(),
            is_active=True,
        )

    def test_public_profile_returns_only_safe_fields_for_teacher(self):
        viewer = self.create_user(1, role="employer")
        teacher = self.create_user(2, role="teacher")
        self.create_post(teacher, "Teacher public post")

        response = self.api_client_for(viewer).get(reverse("public-profile-detail", args=[teacher.id]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["user_summary"]["nickname"], teacher.nickname)
        self.assertNotIn("phone", response.data["user_summary"])
        self.assertNotIn("wechat_openid", response.data["user_summary"])
        self.assertEqual(response.data["profile"]["location_text"], "Shanghai")
        self.assertEqual(response.data["profile"]["gender"], "female")
        self.assertNotIn("real_name", response.data["profile"])
        self.assertNotIn("chsi_code", response.data["profile"])
        self.assertEqual(response.data["resume"]["school"], "Example University")
        self.assertEqual(response.data["resume"]["gender"], "female")
        self.assertNotIn("education_proof_url", response.data["resume"])
        self.assertNotIn("chsi_payload", response.data["resume"])
        self.assertEqual(len(response.data["active_posts"]), 1)
        self.assertEqual(response.data["active_posts"][0]["subject"], "Teacher public post")

    def test_public_profile_filters_posts_by_viewer_role(self):
        teacher_viewer = self.create_user(3, role="teacher")
        employer_viewer = self.create_user(4, role="employer")
        teacher_author = self.create_user(5, role="teacher")
        employer_author = self.create_user(6, role="employer")
        self.create_post(teacher_author, "Teacher post")
        self.create_post(employer_author, "Employer post")

        teacher_response = self.api_client_for(teacher_viewer).get(
            reverse("public-profile-detail", args=[teacher_author.id])
        )
        employer_response = self.api_client_for(employer_viewer).get(
            reverse("public-profile-detail", args=[employer_author.id])
        )

        self.assertEqual(teacher_response.status_code, status.HTTP_200_OK)
        self.assertEqual(employer_response.status_code, status.HTTP_200_OK)
        self.assertEqual(teacher_response.data["active_posts"], [])
        self.assertEqual(employer_response.data["active_posts"], [])


class ProfileContentSecurityTests(APITestCase):
    def setUp(self):
        self.employer = User.objects.create_user(
            username="profile-security-employer",
            phone="13600008888",
            nickname="Employer",
            role="employer",
            password="pass123456",
        )
        self.teacher = User.objects.create_user(
            username="profile-security-teacher",
            phone="13600009999",
            nickname="Teacher",
            role="teacher",
            password="pass123456",
        )

    @patch("profiles.views.ensure_text_fields_safe")
    def test_user_profile_update_rejects_risky_content(self, mocked_security_check):
        mocked_security_check.side_effect = WeChatContentSecurityViolation(
            field_name="employer_requirements",
            check_name="msgSecCheck",
        )
        profile = UserProfile.objects.create(user=self.employer, employer_requirements="Initial content")
        client = APIClient()
        client.force_authenticate(self.employer)

        response = client.patch(
            reverse("user-profiles-detail", args=[profile.id]),
            {"employer_requirements": "Blocked content"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        profile.refresh_from_db()
        self.assertEqual(profile.employer_requirements, "Initial content")

    @patch("profiles.views.ensure_text_fields_safe")
    def test_resume_update_rejects_risky_content(self, mocked_security_check):
        mocked_security_check.side_effect = WeChatContentSecurityViolation(
            field_name="intro",
            check_name="msgSecCheck",
        )
        resume = Resume.objects.create(user=self.teacher, intro="Initial intro")
        client = APIClient()
        client.force_authenticate(self.teacher)

        response = client.patch(
            reverse("resumes-detail", args=[resume.id]),
            {"intro": "Blocked intro"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        resume.refresh_from_db()
        self.assertEqual(resume.intro, "Initial intro")

    def test_upload_verification_material_requires_cos_direct_upload_for_multipart(self):
        client = APIClient()
        client.force_authenticate(self.teacher)

        response = client.post(
            reverse("resumes-upload-verification-material"),
            {"file": b"fake-image-bytes"},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_410_GONE)
        self.assertIn("/api/upload/credential/", response.data["detail"])

    def test_upload_verification_material_requires_cos_direct_upload_for_base64(self):
        client = APIClient()
        client.force_authenticate(self.teacher)

        response = client.post(
            reverse("resumes-upload-verification-material"),
            {
                "file_name": "proof.jpg",
                "content_type": "image/jpeg",
                "file_base64": "ZmFrZS1pbWFnZS1ieXRlcw==",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_410_GONE)
        self.assertIn("/api/upload/confirm/", response.data["detail"])
