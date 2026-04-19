from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from posts.models import Post

from .models import Resume, UserProfile


User = get_user_model()


class PublicProfileApiTests(APITestCase):
    def create_user(self, suffix, *, role='employer'):
        user = User.objects.create_user(
            username=f'public_user_{suffix}',
            wechat_openid=f'wx_public_{suffix}',
            password='pass123456',
            phone=f'1360000{suffix:04d}',
            nickname=f'公开用户{suffix}',
            avatar_url=f'https://example.com/avatar-{suffix}.png',
            role=role,
        )
        UserProfile.objects.create(
            user=user,
            real_name=f'真实姓名{suffix}',
            chsi_code=f'CHSI-{suffix}',
            location_text='上海',
            employer_student_grade='高一' if role == 'employer' else '',
            employer_target_subject='数学' if role == 'employer' else '',
            employer_budget_note='每小时 200' if role == 'employer' else '',
            employer_requirements='希望耐心负责' if role == 'employer' else '',
            is_chsi_verified=role == 'teacher',
            chsi_result_payload={'secret': True},
        )
        if role == 'teacher':
            Resume.objects.create(
                user=user,
                education='本科',
                school='示例大学',
                major='数学',
                graduation_year=2022,
                expected_subject='数学',
                subject_tags=['数学', '奥数'],
                intro='认真负责',
                experience='三年家教经验',
                teaching_cases='带过多名学生提分',
                teaching_years=3,
                personality_traits='耐心',
                hobbies='阅读',
                education_proof_url='https://example.com/proof.png',
                chsi_verification_status='verified',
                chsi_verification_note='已验证',
                chsi_payload={'secret': True},
            )
        return user

    def api_client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def create_post(self, author, subject):
        post_type = Post.PostType.STUDENT if author.role == 'teacher' else Post.PostType.PARENT
        return Post.objects.create(
            author=author,
            post_type=post_type,
            subject=subject,
            content='公开资料测试帖子',
            unlock_fee=Decimal('100.00'),
            review_status=Post.ReviewStatus.APPROVED,
            reviewed_at=timezone.now(),
            is_active=True,
        )

    def test_public_profile_returns_only_safe_fields_for_teacher(self):
        viewer = self.create_user(1, role='employer')
        teacher = self.create_user(2, role='teacher')
        self.create_post(teacher, '老师公开帖子')

        response = self.api_client_for(viewer).get(
            reverse('public-profile-detail', args=[teacher.id])
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user_summary']['nickname'], teacher.nickname)
        self.assertNotIn('phone', response.data['user_summary'])
        self.assertNotIn('wechat_openid', response.data['user_summary'])
        self.assertEqual(response.data['profile']['location_text'], '上海')
        self.assertNotIn('real_name', response.data['profile'])
        self.assertNotIn('chsi_code', response.data['profile'])
        self.assertEqual(response.data['resume']['school'], '示例大学')
        self.assertNotIn('education_proof_url', response.data['resume'])
        self.assertNotIn('chsi_payload', response.data['resume'])
        self.assertEqual(len(response.data['active_posts']), 1)
        self.assertEqual(response.data['active_posts'][0]['subject'], '老师公开帖子')

    def test_public_profile_filters_posts_by_viewer_role(self):
        teacher_viewer = self.create_user(3, role='teacher')
        employer_viewer = self.create_user(4, role='employer')
        teacher_author = self.create_user(5, role='teacher')
        employer_author = self.create_user(6, role='employer')
        self.create_post(teacher_author, '老师帖子')
        self.create_post(employer_author, '雇主帖子')

        teacher_response = self.api_client_for(teacher_viewer).get(
            reverse('public-profile-detail', args=[teacher_author.id])
        )
        employer_response = self.api_client_for(employer_viewer).get(
            reverse('public-profile-detail', args=[employer_author.id])
        )

        self.assertEqual(teacher_response.status_code, status.HTTP_200_OK)
        self.assertEqual(employer_response.status_code, status.HTTP_200_OK)
        self.assertEqual(teacher_response.data['active_posts'], [])
        self.assertEqual(employer_response.data['active_posts'], [])
