from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from posts.models import Post
from profiles.models import Resume, UserProfile
from transactions.models import MatchOrder, VerifiedReview
from users.models import TeacherScoreRefreshJob
from users.ranking import build_teacher_score_payload, enqueue_teacher_score_refresh
from wallet.models import Wallet


User = get_user_model()


class TeacherRankingTests(TestCase):
    def create_user(self, suffix, *, role='employer', is_staff=False):
        user = User.objects.create_user(
            username=f'user_{suffix}',
            wechat_openid=f'wx_rank_{suffix}',
            password='pass123456',
            phone=f'1390000{suffix:04d}',
            nickname=f'排序用户{suffix}',
            role=role,
            is_staff=is_staff,
        )
        UserProfile.objects.create(
            user=user,
            real_name=f'排序测试{suffix}',
            location_text='上海',
            employer_student_grade='初二' if role == 'employer' else '',
            employer_target_subject='数学' if role == 'employer' else '',
            employer_budget_note='每小时 180' if role == 'employer' else '',
            employer_requirements='希望认真负责' if role == 'employer' else '',
            is_chsi_verified=role == 'teacher',
        )
        if role == 'teacher':
            Resume.objects.create(
                user=user,
                education='本科',
                school='示例大学',
                major='数学',
                expected_subject='数学',
                experience='两年教学经验',
                intro='认真负责',
                chsi_verification_status='verified',
            )
        return user

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def create_selected_order(self, *, publisher, candidate, subject='数学家教', unlock_fee='100.00'):
        post_type = Post.PostType.STUDENT if publisher.role == 'teacher' else Post.PostType.PARENT
        post = Post.objects.create(
            author=publisher,
            post_type=post_type,
            subject=subject,
            content='测试帖子',
            unlock_fee=Decimal(unlock_fee),
            is_active=True,
        )
        candidate_client = self.client_for(candidate)
        publisher_client = self.client_for(publisher)
        intent_resp = candidate_client.post(reverse('hire-intents-list'), {'post': post.id}, format='json')
        self.assertEqual(intent_resp.status_code, 201)
        select_resp = publisher_client.post(reverse('hire-intents-select', args=[intent_resp.data['id']]))
        self.assertEqual(select_resp.status_code, 201)
        order = MatchOrder.objects.get(pk=select_resp.data['id'])
        return order, publisher_client, candidate_client

    def unlock_order(self, *, order, publisher, candidate, publisher_client, candidate_client):
        Wallet.objects.update_or_create(user=publisher, defaults={'balance': Decimal('200.00')})
        Wallet.objects.update_or_create(user=candidate, defaults={'balance': Decimal('200.00')})
        publisher_resp = publisher_client.post(reverse('match-orders-pay-publisher-deposit', args=[order.id]))
        candidate_resp = candidate_client.post(reverse('match-orders-pay-candidate-deposit', args=[order.id]))
        self.assertEqual(publisher_resp.status_code, 200)
        self.assertEqual(candidate_resp.status_code, 200)
        order.refresh_from_db()

    def test_cold_start_verified_complete_teacher_has_higher_score(self):
        complete_teacher = self.create_user(101, role='teacher')
        incomplete_teacher = User.objects.create_user(
            username='user_102',
            wechat_openid='wx_rank_102',
            password='pass123456',
            phone='1390000102',
            nickname='排序用户102',
            role='teacher',
        )
        UserProfile.objects.create(user=incomplete_teacher, real_name='不完整老师', location_text='上海', is_chsi_verified=False)
        Resume.objects.create(user=incomplete_teacher, education='', school='', major='', expected_subject='', experience='', intro='')

        complete_payload = build_teacher_score_payload(complete_teacher)
        incomplete_payload = build_teacher_score_payload(incomplete_teacher)

        self.assertGreater(complete_payload['total_score'], incomplete_payload['total_score'])
        self.assertEqual(complete_payload['auth_weight_score'], Decimal('10.00'))

    def test_duplicate_teacher_score_jobs_are_merged(self):
        teacher = self.create_user(103, role='teacher')

        first = enqueue_teacher_score_refresh(teacher, 'completed')
        second = enqueue_teacher_score_refresh(teacher, 'review_submitted')

        self.assertEqual(first.id, second.id)
        self.assertEqual(
            TeacherScoreRefreshJob.objects.filter(teacher_user=teacher, status=TeacherScoreRefreshJob.Status.PENDING).count(),
            1,
        )

    def test_completed_order_enqueues_and_updates_teacher_score(self):
        employer = self.create_user(104, role='employer')
        teacher = self.create_user(105, role='teacher')
        order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)
        self.unlock_order(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )

        employer_client.post(reverse('match-orders-confirm-success', args=[order.id]))
        teacher_client.post(reverse('match-orders-confirm-success', args=[order.id]))

        self.assertTrue(TeacherScoreRefreshJob.objects.filter(teacher_user=teacher, status='pending').exists())
        call_command('process_teacher_score_jobs')
        teacher.refresh_from_db()

        self.assertEqual(teacher.success_order_count, 1)
        self.assertEqual(teacher.total_score, Decimal('-5.00'))

    def test_review_submission_updates_rating_ratio_via_job(self):
        employer = self.create_user(106, role='employer')
        teacher = self.create_user(107, role='teacher')
        order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)
        self.unlock_order(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )

        employer_client.post(reverse('match-orders-confirm-success', args=[order.id]))
        teacher_client.post(reverse('match-orders-confirm-success', args=[order.id]))
        call_command('process_teacher_score_jobs')

        review_resp = employer_client.post(
            reverse('reviews-list'),
            {
                'order': order.id,
                'reviewee': teacher.id,
                'score': 5,
                'tags': ['沟通顺畅'],
                'content': '不错',
            },
            format='json',
        )
        self.assertEqual(review_resp.status_code, 201)
        call_command('process_teacher_score_jobs')
        teacher.refresh_from_db()

        self.assertEqual(VerifiedReview.objects.filter(reviewee=teacher).count(), 1)
        self.assertEqual(teacher.rating_score_ratio, Decimal('1.0000'))

    def test_failed_refunded_order_updates_failed_count_via_job(self):
        employer = self.create_user(108, role='employer')
        teacher = self.create_user(109, role='teacher')
        order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)
        self.unlock_order(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )

        employer_client.post(reverse('match-orders-confirm-fail', args=[order.id]))
        teacher_client.post(reverse('match-orders-confirm-fail', args=[order.id]))

        call_command('process_teacher_score_jobs')
        teacher.refresh_from_db()

        self.assertEqual(teacher.failed_order_count, 1)

    def test_blacklisted_teacher_is_filtered_out_of_employer_posts(self):
        employer_viewer = self.create_user(110, role='employer')
        safe_teacher = self.create_user(111, role='teacher')
        risky_teacher = self.create_user(112, role='teacher')
        risky_teacher.is_blacklisted = True
        risky_teacher.save(update_fields=['is_blacklisted'])
        safe_teacher.total_score = Decimal('88.00')
        safe_teacher.save(update_fields=['total_score'])
        risky_teacher.total_score = Decimal('999.00')
        risky_teacher.save(update_fields=['total_score'])

        Post.objects.create(author=safe_teacher, post_type=Post.PostType.STUDENT, subject='安全老师', content='A', unlock_fee=Decimal('100.00'), is_active=True)
        Post.objects.create(author=risky_teacher, post_type=Post.PostType.STUDENT, subject='违规老师', content='B', unlock_fee=Decimal('100.00'), is_active=True)

        response = self.client_for(employer_viewer).get(reverse('posts-list'))
        self.assertEqual(response.status_code, 200)
        rows = response.data['results'] if isinstance(response.data, dict) else response.data

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['subject'], '安全老师')
        self.assertEqual(rows[0]['author_total_score'], '88.00')
