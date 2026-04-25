from decimal import Decimal
from unittest.mock import patch
from unittest.mock import MagicMock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from posts.models import Post
from users.wechat_security import WeChatContentSecurityViolation

from .models import Resume, UserProfile


User = get_user_model()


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
                graduation_year=2022,
                expected_subject="Math",
                subject_tags=["Math", "Olympiad"],
                intro="Responsible",
                experience="Three years experience",
                teaching_cases="Improved multiple students",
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
        self.assertNotIn("real_name", response.data["profile"])
        self.assertNotIn("chsi_code", response.data["profile"])
        self.assertEqual(response.data["resume"]["school"], "Example University")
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

    @patch("profiles.views.ensure_image_file_safe")
    def test_upload_verification_material_rejects_risky_image(self, mocked_security_check):
        mocked_security_check.side_effect = WeChatContentSecurityViolation(
            field_name="verification_material",
            check_name="imgSecCheck",
        )
        client = APIClient()
        client.force_authenticate(self.teacher)

        response = client.post(
            reverse("resumes-upload-verification-material"),
            {"file": SimpleUploadedFile("proof.jpg", b"fake-image-bytes", content_type="image/jpeg")},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @patch("profiles.views.ensure_image_file_safe")
    @patch("profiles.views.default_storage")
    def test_upload_verification_material_accepts_base64_payload(self, mocked_storage, mocked_security_check):
        mocked_security_check.return_value = None
        mocked_storage.save.return_value = "education_verifications/user_1/proof.jpg"
        mocked_storage.url.return_value = "https://cdn.example.com/media/proof.jpg"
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

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["url"], "https://cdn.example.com/media/proof.jpg")
        self.assertEqual(response.data["path"], "education_verifications/user_1/proof.jpg")

    @patch("profiles.views.ensure_image_file_safe")
    @patch("profiles.views.default_storage")
    def test_upload_verification_material_returns_storage_url(self, mocked_storage, mocked_security_check):
        mocked_security_check.return_value = None
        mocked_storage.save.return_value = "education_verifications/user_1/proof.jpg"
        mocked_storage.url.return_value = "https://cdn.example.com/media/proof.jpg"
        client = APIClient()
        client.force_authenticate(self.teacher)

        response = client.post(
            reverse("resumes-upload-verification-material"),
            {"file": SimpleUploadedFile("proof.jpg", b"fake-image-bytes", content_type="image/jpeg")},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["url"], "https://cdn.example.com/media/proof.jpg")
        self.assertEqual(response.data["path"], "education_verifications/user_1/proof.jpg")
