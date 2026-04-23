from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Point
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from profiles.models import UserProfile
from .models import Post


User = get_user_model()


class PostLocationApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="post-location-user",
            phone="13800000002",
            nickname="发帖用户",
            role="employer",
            password="pass123456",
        )
        UserProfile.objects.create(
            user=self.user,
            real_name="发帖用户",
            location_text="上海浦东",
            employer_student_grade="高一",
            employer_target_subject="数学",
            employer_budget_note="每小时200",
            employer_requirements="希望老师耐心",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_create_post_requires_selected_location(self):
        response = self.client.post(
            reverse("posts-list"),
            {
                "subject": "测试帖子",
                "content": "测试内容",
                "unlock_fee": "120.00",
                "location_text": "上海浦东",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("selected_location", response.data)

    def test_create_post_persists_location_and_syncs_profile(self):
        response = self.client.post(
            reverse("posts-list"),
            {
                "subject": "测试帖子",
                "content": "测试内容",
                "unlock_fee": "120.00",
                "selected_location": {
                    "latitude": 31.2397,
                    "longitude": 121.4998,
                    "text": "上海浦东",
                    "poi_name": "环球金融中心",
                    "address": "上海市浦东新区世纪大道100号",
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

        self.assertEqual(post.location_text, "上海浦东")
        self.assertEqual(post.location_poi_name, "环球金融中心")
        self.assertEqual(post.location_address, "上海市浦东新区世纪大道100号")
        self.assertEqual(post.location_source, "search")
        self.assertEqual(post.location_provider, "tencent")
        self.assertIsInstance(post.location, Point)

        self.assertEqual(profile.location_text, "上海浦东")
        self.assertEqual(profile.location_poi_name, "环球金融中心")
        self.assertEqual(profile.location_address, "上海市浦东新区世纪大道100号")

    def test_update_post_keeps_existing_profile_when_sync_disabled(self):
        post = Post.objects.create(
            author=self.user,
            post_type=Post.PostType.PARENT,
            subject="原始标题",
            content="原始内容",
            unlock_fee=Decimal("100.00"),
            review_status=Post.ReviewStatus.APPROVED,
            is_active=True,
        )

        response = self.client.patch(
            reverse("posts-detail", args=[post.id]),
            {
                "selected_location": {
                    "latitude": 31.2304,
                    "longitude": 121.4737,
                    "text": "上海黄浦",
                    "poi_name": "人民广场",
                    "address": "上海市黄浦区人民大道200号",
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

        self.assertEqual(post.location_text, "上海黄浦")
        self.assertEqual(profile.location_text, "上海浦东")
