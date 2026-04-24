from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Point
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from profiles.models import UserProfile
from users.wechat_security import WeChatContentSecurityViolation

from .models import Post


User = get_user_model()


class PostLocationApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="post-location-user",
            phone="13800000002",
            nickname="Poster",
            role="employer",
            password="pass123456",
        )
        UserProfile.objects.create(
            user=self.user,
            real_name="Poster",
            location_text="Shanghai Pudong",
            employer_student_grade="Grade 10",
            employer_target_subject="Math",
            employer_budget_note="100/h",
            employer_requirements="Patient teacher",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_create_post_requires_selected_location(self):
        response = self.client.post(
            reverse("posts-list"),
            {
                "subject": "Test post",
                "content": "Test content",
                "unlock_fee": "120.00",
                "location_text": "Shanghai Pudong",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("selected_location", response.data)

    def test_create_post_persists_location_and_syncs_profile(self):
        response = self.client.post(
            reverse("posts-list"),
            {
                "subject": "Test post",
                "content": "Test content",
                "unlock_fee": "120.00",
                "selected_location": {
                    "latitude": 31.2397,
                    "longitude": 121.4998,
                    "text": "Shanghai Pudong",
                    "poi_name": "Lujiazui",
                    "address": "Century Avenue 100",
                    "source": "search",
                    "provider": "tencent",
                },
                "save_default_location": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        post = Post.objects.get(id=response.data["id"])
        profile = UserProfile.objects.get(user=self.user)

        self.assertEqual(post.location_text, "Shanghai Pudong")
        self.assertEqual(post.location_poi_name, "Lujiazui")
        self.assertEqual(post.location_address, "Century Avenue 100")
        self.assertEqual(post.location_source, "search")
        self.assertEqual(post.location_provider, "tencent")
        self.assertIsInstance(post.location, Point)

        self.assertEqual(profile.location_text, "Shanghai Pudong")
        self.assertEqual(profile.location_poi_name, "Lujiazui")
        self.assertEqual(profile.location_address, "Century Avenue 100")

    def test_update_post_keeps_existing_profile_when_sync_disabled(self):
        post = Post.objects.create(
            author=self.user,
            post_type=Post.PostType.PARENT,
            subject="Original title",
            content="Original content",
            unlock_fee=Decimal("100.00"),
            review_status=Post.ReviewStatus.APPROVED,
            is_active=True,
        )

        response = self.client.patch(
            f"{reverse('posts-detail', args=[post.id])}?mine=1",
            {
                "selected_location": {
                    "latitude": 31.2304,
                    "longitude": 121.4737,
                    "text": "Shanghai Huangpu",
                    "poi_name": "People Square",
                    "address": "Renmin Avenue 200",
                    "source": "current",
                    "provider": "tencent",
                },
                "save_default_location": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        post.refresh_from_db()
        profile = UserProfile.objects.get(user=self.user)

        self.assertEqual(post.location_text, "Shanghai Huangpu")
        self.assertEqual(profile.location_text, "Shanghai Pudong")


class PostContentSecurityTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="post-security-user",
            phone="13800000012",
            nickname="Poster",
            role="employer",
            password="pass123456",
        )
        UserProfile.objects.create(
            user=self.user,
            real_name="Poster",
            location_text="Shanghai",
            employer_student_grade="Grade 10",
            employer_target_subject="Math",
            employer_budget_note="100/h",
            employer_requirements="Patient teacher",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    @patch("posts.views.ensure_text_fields_safe")
    def test_create_post_rejects_risky_content(self, mocked_security_check):
        mocked_security_check.side_effect = WeChatContentSecurityViolation(
            field_name="content",
            check_name="msgSecCheck",
        )

        response = self.client.post(
            reverse("posts-list"),
            {
                "subject": "Unsafe post",
                "content": "Blocked content",
                "unlock_fee": "120.00",
                "selected_location": {
                    "latitude": 31.2397,
                    "longitude": 121.4998,
                    "text": "Pudong",
                    "poi_name": "Lujiazui",
                    "address": "Century Avenue 100",
                    "source": "search",
                    "provider": "tencent",
                },
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Post.objects.count(), 0)
