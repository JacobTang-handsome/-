from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Point
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from profiles.models import UserProfile
from transactions.models import RiskEvent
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
            location_province="Shanghai",
            location_city="Shanghai",
            location_district="Pudong",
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
                    "province": "Shanghai",
                    "city": "Shanghai",
                    "district": "Pudong",
                    "street": "Lujiazui",
                    "subway_station": "Lujiazui",
                    "subway_line": "2",
                    "location_text": "Century Avenue 100",
                },
                "save_default_location": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        post = Post.objects.get(id=response.data["id"])
        profile = UserProfile.objects.get(user=self.user)

        self.assertEqual(post.location_province, "Shanghai")
        self.assertEqual(post.location_city, "Shanghai")
        self.assertEqual(post.location_district, "Pudong")
        self.assertEqual(post.location_street, "Lujiazui")
        self.assertEqual(post.location_subway_station, "Lujiazui")
        self.assertEqual(post.location_subway_line, "2")
        self.assertEqual(post.location_text, "Century Avenue 100")
        self.assertIsInstance(post.location, Point)

        self.assertEqual(profile.location_city, "Shanghai")
        self.assertEqual(profile.location_district, "Pudong")
        self.assertEqual(profile.location_subway_station, "Lujiazui")
        self.assertEqual(profile.location_text, "Century Avenue 100")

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
                    "province": "Shanghai",
                    "city": "Shanghai",
                    "district": "Huangpu",
                    "street": "People Square",
                    "subway_station": "People Square",
                    "subway_line": "1",
                    "location_text": "Renmin Avenue 200",
                },
                "save_default_location": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        post.refresh_from_db()
        profile = UserProfile.objects.get(user=self.user)

        self.assertEqual(post.location_district, "Huangpu")
        self.assertEqual(post.location_text, "Renmin Avenue 200")
        self.assertEqual(profile.location_text, "Shanghai Pudong")

    def test_new_user_daily_limit_returns_400_after_two_approved_posts(self):
        for index in range(2):
            Post.objects.create(
                author=self.user,
                post_type=Post.PostType.PARENT,
                subject=f"Approved post {index}",
                content="Approved content",
                unlock_fee=Decimal("100.00"),
                review_status=Post.ReviewStatus.APPROVED,
                is_active=True,
            )

        response = self.client.post(
            reverse("posts-list"),
            {
                "subject": "Third post",
                "content": "Test content",
                "unlock_fee": "120.00",
                "selected_location": {
                    "latitude": 31.2397,
                    "longitude": 121.4998,
                    "province": "Shanghai",
                    "city": "Shanghai",
                    "district": "Pudong",
                    "location_text": "Century Avenue 100",
                },
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["detail"], "新用户每天最多发布 2 次，请明天再试。")

    def test_pending_review_posts_do_not_count_toward_new_user_daily_limit(self):
        for index in range(2):
            Post.objects.create(
                author=self.user,
                post_type=Post.PostType.PARENT,
                subject=f"Pending post {index}",
                content="Pending content",
                unlock_fee=Decimal("100.00"),
                review_status=Post.ReviewStatus.PENDING_REVIEW,
                is_active=False,
            )
            RiskEvent.objects.create(user=self.user, event_type=RiskEvent.EventType.POST_CREATE)

        response = self.client.post(
            reverse("posts-list"),
            {
                "subject": "Allowed pending post",
                "content": "Test content",
                "unlock_fee": "120.00",
                "selected_location": {
                    "latitude": 31.2397,
                    "longitude": 121.4998,
                    "province": "Shanghai",
                    "city": "Shanghai",
                    "district": "Pudong",
                    "location_text": "Century Avenue 100",
                },
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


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
            location_province="Shanghai",
            location_city="Shanghai",
            location_district="Pudong",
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
                    "province": "Shanghai",
                    "city": "Shanghai",
                    "district": "Pudong",
                    "street": "Lujiazui",
                    "subway_station": "Lujiazui",
                    "subway_line": "2",
                    "location_text": "Century Avenue 100",
                },
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Post.objects.count(), 0)


class PostSearchFilterTests(APITestCase):
    def setUp(self):
        self.employer = User.objects.create_user(
            username="filter-employer",
            phone="13800000031",
            nickname="Employer",
            role="employer",
            password="pass123456",
        )
        self.teacher_a = User.objects.create_user(
            username="filter-teacher-a",
            phone="13800000032",
            nickname="Teacher A",
            role="teacher",
            password="pass123456",
            completed_order_count=6,
            verified_review_avg_score=Decimal("4.80"),
            cancel_or_fail_count=1,
        )
        self.teacher_b = User.objects.create_user(
            username="filter-teacher-b",
            phone="13800000033",
            nickname="Teacher B",
            role="teacher",
            password="pass123456",
            completed_order_count=2,
            verified_review_avg_score=Decimal("5.00"),
            cancel_or_fail_count=0,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.employer)

        UserProfile.objects.create(user=self.teacher_a, gender="female")
        UserProfile.objects.create(user=self.teacher_b, gender="male")

        self.math_post = Post.objects.create(
            author=self.teacher_a,
            post_type=Post.PostType.STUDENT,
            subject="初中数学老师",
            content="支持线上授课，也可以线下面授。",
            location_city="深圳市",
            location_district="南山区",
            subject_tag="数学",
            show_verification_tag=True,
            unlock_fee=Decimal("120.00"),
            review_status=Post.ReviewStatus.APPROVED,
            is_active=True,
        )
        self.english_post = Post.objects.create(
            author=self.teacher_b,
            post_type=Post.PostType.STUDENT,
            subject="高中英语老师",
            content="周末上门线下辅导。",
            location_city="深圳市",
            location_district="福田区",
            subject_tag="英语",
            show_verification_tag=False,
            unlock_fee=Decimal("200.00"),
            review_status=Post.ReviewStatus.APPROVED,
            is_active=True,
        )

    def test_filter_by_subject_price_method_gender_and_verification(self):
        response = self.client.get(
            reverse("posts-list"),
            {
                "subject": "数学",
                "teaching_method": "online",
                "gender": "female",
                "verified": "1",
                "min_price": "100",
                "max_price": "150",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        rows = response.data["results"] if "results" in response.data else response.data
        self.assertEqual([row["id"] for row in rows], [self.math_post.id])

    def test_ordering_by_price_desc(self):
        response = self.client.get(reverse("posts-list"), {"ordering": "price_desc"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        rows = response.data["results"] if "results" in response.data else response.data
        self.assertEqual([row["id"] for row in rows[:2]], [self.english_post.id, self.math_post.id])
