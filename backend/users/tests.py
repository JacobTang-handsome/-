from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from posts.models import Post
from profiles.models import Resume, UserProfile
from transactions.models import MatchOrder, VerifiedReview
from users.auth_services import get_or_create_user_by_phone
from users.models import UserCoupon
from users.models import AdminAuditLog, PlatformSettings, TeacherScoreRefreshJob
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
                education='bachelor',
                school='示例大学',
                major='数学',
                subject_tags=['数学'],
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
        Resume.objects.create(user=incomplete_teacher, education='', school='', major='', subject_tags=[], experience='', intro='')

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

        Post.objects.create(
            author=safe_teacher,
            post_type=Post.PostType.STUDENT,
            subject='瀹夊叏鑰佸笀',
            content='A',
            unlock_fee=Decimal('100.00'),
            review_status=Post.ReviewStatus.APPROVED,
            reviewed_at=timezone.now(),
            is_active=True,
        )
        Post.objects.create(
            author=risky_teacher,
            post_type=Post.PostType.STUDENT,
            subject='杩濊鑰佸笀',
            content='B',
            unlock_fee=Decimal('100.00'),
            review_status=Post.ReviewStatus.APPROVED,
            reviewed_at=timezone.now(),
            is_active=True,
        )

        response = self.client_for(employer_viewer).get(reverse('posts-list'))
        self.assertEqual(response.status_code, 200)
        rows = response.data['results'] if isinstance(response.data, dict) else response.data

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['subject'], '瀹夊叏鑰佸笀')
        self.assertEqual(rows[0]['author_total_score'], '88.00')


class CustomUserManagerTests(TestCase):
    def create_user(self, suffix, *, role='employer', is_staff=False):
        user = User.objects.create_user(
            username=f'user_{suffix}',
            wechat_openid=f'wx_rank_{suffix}',
            password='pass123456',
            phone=f'1390000{suffix:04d}',
            nickname=f'user{suffix}',
            role=role,
            is_staff=is_staff,
        )
        UserProfile.objects.create(
            user=user,
            real_name=f'user{suffix}',
            location_text='shanghai',
            employer_student_grade='grade2' if role == 'employer' else '',
            employer_target_subject='math' if role == 'employer' else '',
            employer_budget_note='180/hour' if role == 'employer' else '',
            employer_requirements='careful' if role == 'employer' else '',
            is_chsi_verified=role == 'teacher',
        )
        if role == 'teacher':
            Resume.objects.create(
                user=user,
                education='bachelor',
                school='demo university',
                major='math',
                subject_tags=['math'],
                experience='2 years',
                intro='responsible',
                chsi_verification_status='verified',
            )
        return user

    def client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def test_create_superuser_uses_wechat_openid_as_username_field(self):
        user = User.objects.create_superuser(
            wechat_openid='wx_admin_test',
            password='StrongPass123!',
            nickname='Admin',
        )

        self.assertEqual(user.wechat_openid, 'wx_admin_test')
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)

    def test_new_phone_user_can_bind_referrer_by_invite_code(self):
        inviter = self.create_user(301, role='teacher')

        invitee, created = get_or_create_user_by_phone(
            phone='13600000301',
            role='employer',
            referral_code=inviter.invite_code,
        )

        self.assertTrue(created)
        self.assertEqual(invitee.referred_by_id, inviter.id)
        self.assertIsNotNone(invitee.referred_at)
        self.assertTrue(
            UserCoupon.objects.filter(
                user=invitee,
                source_type=UserCoupon.SourceType.LAUNCH_FIRST_100_FREE,
            ).exists()
        )

    def test_existing_phone_user_does_not_bind_new_referrer(self):
        inviter = self.create_user(302, role='teacher')
        existing = self.create_user(303, role='employer')

        user, created = get_or_create_user_by_phone(
            phone=existing.phone,
            role='employer',
            referral_code=inviter.invite_code,
        )

        self.assertFalse(created)
        self.assertEqual(user.id, existing.id)
        self.assertIsNone(user.referred_by_id)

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

        Post.objects.create(
            author=safe_teacher,
            post_type=Post.PostType.STUDENT,
            subject='安全老师',
            content='A',
            unlock_fee=Decimal('100.00'),
            review_status=Post.ReviewStatus.APPROVED,
            reviewed_at=timezone.now(),
            is_active=True,
        )
        Post.objects.create(
            author=risky_teacher,
            post_type=Post.PostType.STUDENT,
            subject='违规老师',
            content='B',
            unlock_fee=Decimal('100.00'),
            review_status=Post.ReviewStatus.APPROVED,
            reviewed_at=timezone.now(),
            is_active=True,
        )

        response = self.client_for(employer_viewer).get(reverse('posts-list'))
        self.assertEqual(response.status_code, 200)
        rows = response.data['results'] if isinstance(response.data, dict) else response.data

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['subject'], '安全老师')
        self.assertEqual(rows[0]['author_total_score'], '88.00')


class MeViewTests(TestCase):
    def test_me_view_does_not_create_wallet_record_on_read(self):
        user = User.objects.create_user(
            username='me_view_user',
            wechat_openid='wx_me_view_user',
            password='pass123456',
            nickname='me-view',
            role='employer',
        )
        UserProfile.objects.create(
            user=user,
            real_name='me-view',
            location_text='shanghai',
            employer_student_grade='grade2',
            employer_target_subject='math',
            employer_budget_note='180/hour',
            employer_requirements='careful',
        )

        client = APIClient()
        client.force_authenticate(user=user)
        initial_wallet_count = Wallet.objects.filter(user=user).count()
        response = client.get(reverse('users-me'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['wallet_balance'], '0.00')
        self.assertEqual(Wallet.objects.filter(user=user).count(), initial_wallet_count)


class AdminManagementTests(TestCase):
    def create_user(self, suffix, *, role='employer', is_staff=False, is_superuser=False):
        user = User.objects.create_user(
            username=f'admin_user_{suffix}',
            wechat_openid=f'wx_admin_{suffix}',
            password='pass123456',
            phone=f'1370000{suffix:04d}',
            nickname=f'后台用户{suffix}',
            role=role,
            is_staff=is_staff,
            is_superuser=is_superuser,
        )
        UserProfile.objects.create(
            user=user,
            real_name=f'后台测试{suffix}',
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
                education='bachelor',
                school='示例大学',
                major='数学',
                subject_tags=['数学'],
                experience='两年教学经验',
                intro='认真负责',
                chsi_verification_status='verified',
            )
        return user

    def create_selected_order(self, *, publisher, candidate, subject='后台测试订单'):
        post_type = Post.PostType.STUDENT if publisher.role == 'teacher' else Post.PostType.PARENT
        post = Post.objects.create(
            author=publisher,
            post_type=post_type,
            subject=subject,
            content='后台测试帖子',
            unlock_fee=Decimal('100.00'),
            review_status=Post.ReviewStatus.APPROVED,
            reviewed_at=timezone.now(),
            is_active=True,
        )
        candidate_client = APIClient()
        candidate_client.force_authenticate(candidate)
        publisher_client = APIClient()
        publisher_client.force_authenticate(publisher)
        intent_resp = candidate_client.post(reverse('hire-intents-list'), {'post': post.id}, format='json')
        self.assertEqual(intent_resp.status_code, 201)
        select_resp = publisher_client.post(reverse('hire-intents-select', args=[intent_resp.data['id']]))
        self.assertEqual(select_resp.status_code, 201)
        order = MatchOrder.objects.get(pk=select_resp.data['id'])
        Wallet.objects.update_or_create(user=publisher, defaults={'balance': Decimal('200.00')})
        Wallet.objects.update_or_create(user=candidate, defaults={'balance': Decimal('200.00')})
        publisher_client.post(reverse('match-orders-pay-publisher-deposit', args=[order.id]))
        candidate_client.post(reverse('match-orders-pay-candidate-deposit', args=[order.id]))
        return order, publisher_client, candidate_client

    def test_admin_is_available_to_superuser_only(self):
        superuser = self.create_user(201, is_staff=True, is_superuser=True)
        staff_user = self.create_user(202, is_staff=True, is_superuser=False)

        super_client = Client()
        super_client.force_login(superuser)
        staff_client = Client()
        staff_client.force_login(staff_user)

        super_response = super_client.get('/admin/')
        staff_response = staff_client.get('/admin/')

        self.assertEqual(super_response.status_code, 200)
        self.assertNotEqual(staff_response.status_code, 200)

    def test_platform_settings_changelist_redirects_to_change_view(self):
        superuser = self.create_user(205, is_staff=True, is_superuser=True)
        settings_obj, _ = PlatformSettings.objects.get_or_create(singleton_key=1)

        client = Client()
        client.force_login(superuser)

        response = client.get(reverse('admin:users_platformsettings_changelist'))

        self.assertRedirects(
            response,
            reverse('admin:users_platformsettings_change', args=[settings_obj.id]),
            fetch_redirect_response=False,
        )

    def test_admin_post_approval_makes_post_public_and_logs_audit(self):
        superuser = self.create_user(203, is_staff=True, is_superuser=True)
        teacher = self.create_user(204, role='teacher')
        employer_viewer = self.create_user(205, role='employer')

        post = Post.objects.create(
            author=teacher,
            post_type=Post.PostType.STUDENT,
            subject='待审核帖子',
            content='等待审核',
            unlock_fee=Decimal('120.00'),
            is_active=False,
        )

        admin_client = Client()
        admin_client.force_login(superuser)
        response = admin_client.post(
            reverse('admin:posts_post_changelist'),
            {
                'action': 'approve_posts',
                '_selected_action': [post.id],
                'action_note': '内容合规，允许展示',
                'index': 0,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)

        post.refresh_from_db()
        self.assertEqual(post.review_status, Post.ReviewStatus.APPROVED)
        self.assertTrue(post.is_active)
        self.assertTrue(
            AdminAuditLog.objects.filter(object_id=post.id, action_type='approve_post').exists()
        )

        api_client = APIClient()
        api_client.force_authenticate(employer_viewer)
        list_response = api_client.get(reverse('posts-list'))
        rows = list_response.data['results'] if isinstance(list_response.data, dict) else list_response.data
        self.assertEqual(rows[0]['subject'], '待审核帖子')

    def test_admin_report_approval_uses_business_logic_and_logs_audit(self):
        superuser = self.create_user(206, is_staff=True, is_superuser=True)
        employer = self.create_user(207, role='employer')
        teacher = self.create_user(208, role='teacher')

        order, publisher_client, candidate_client = self.create_selected_order(publisher=employer, candidate=teacher)
        publisher_client.post(reverse('match-orders-confirm-fail', args=[order.id]))
        report_resp = publisher_client.post(
            reverse('match-orders-report', args=[order.id]),
            {
                'reported_user': teacher.id,
                'reason_type': 'bypass_trade',
                'evidence_urls': ['https://example.com/evidence.png'],
            },
            format='json',
        )
        self.assertEqual(report_resp.status_code, 201)

        admin_client = Client()
        admin_client.force_login(superuser)
        response = admin_client.post(
            reverse('admin:transactions_orderreport_changelist'),
            {
                'action': 'approve_reports',
                '_selected_action': [report_resp.data['id']],
                'action_note': '后台核实举报成立',
                'index': 0,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)

        order.refresh_from_db()
        teacher.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.CLOSED)
        self.assertTrue(teacher.is_blacklisted)
        self.assertTrue(
            AdminAuditLog.objects.filter(object_id=report_resp.data['id'], action_type='approve_report').exists()
        )
