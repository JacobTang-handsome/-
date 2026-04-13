from datetime import timedelta
from decimal import Decimal

from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from posts.models import Post
from profiles.models import Resume, UserProfile
from transactions.models import ContactUnlock, HireIntent, MatchOrder, OrderReport, VerifiedReview, WalletLedger
from wallet.models import Wallet


User = get_user_model()


class TransactionFlowTests(APITestCase):
    def create_user(self, suffix, *, role='employer', is_staff=False, exposure_score='0'):
        user = User.objects.create_user(
            username=f'user_{suffix}',
            wechat_openid=f'wx_{suffix}',
            password='pass123456',
            phone=f'1380000{suffix:04d}',
            nickname=f'用户{suffix}',
            role=role,
            is_staff=is_staff,
        )
        user.exposure_score = Decimal(exposure_score)
        user.save(update_fields=['exposure_score'])
        UserProfile.objects.create(
            user=user,
            real_name=f'测试用户{suffix}',
            location_text='上海',
            employer_student_grade='初二' if role == 'employer' else '',
            employer_target_subject='数学' if role == 'employer' else '',
            employer_budget_note='每小时 150' if role == 'employer' else '',
            employer_requirements='希望认真负责' if role == 'employer' else '',
            is_chsi_verified=role == 'teacher',
        )
        if role == 'teacher':
            Resume.objects.create(
                user=user,
                education='本科',
                school='测试大学',
                major='数学',
                expected_subject='数学',
                experience='三年教学经验',
                intro='认真负责',
                chsi_verification_status='verified',
            )
        return user

    def api_client_for(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def create_post(self, author, *, post_type=None, subject='数学家教', unlock_fee='100.00'):
        if post_type is None:
            post_type = Post.PostType.STUDENT if author.role == 'teacher' else Post.PostType.PARENT
        return Post.objects.create(
            author=author,
            post_type=post_type,
            subject=subject,
            content='需要稳定可靠的家教服务。',
            unlock_fee=Decimal(unlock_fee),
            is_active=True,
        )

    def create_intent(self, *, post, candidate):
        client = self.api_client_for(candidate)
        response = client.post(reverse('hire-intents-list'), {'post': post.id}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return response, client

    def select_intent(self, *, intent_id, publisher):
        client = self.api_client_for(publisher)
        response = client.post(reverse('hire-intents-select', args=[intent_id]))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return MatchOrder.objects.get(id=response.data['id']), client

    def create_selected_order(self, *, publisher, candidate, unlock_fee='100.00'):
        post = self.create_post(publisher, unlock_fee=unlock_fee)
        intent_resp, candidate_client = self.create_intent(post=post, candidate=candidate)
        order, publisher_client = self.select_intent(intent_id=intent_resp.data['id'], publisher=publisher)
        return post, order, publisher_client, candidate_client

    def pay_both_deposits(
        self,
        *,
        order,
        publisher,
        candidate,
        publisher_client,
        candidate_client,
        publisher_balance='200.00',
        candidate_balance='200.00',
    ):
        Wallet.objects.update_or_create(user=publisher, defaults={'balance': Decimal(publisher_balance)})
        Wallet.objects.update_or_create(user=candidate, defaults={'balance': Decimal(candidate_balance)})

        publisher_resp = publisher_client.post(reverse('match-orders-pay-publisher-deposit', args=[order.id]))
        self.assertEqual(publisher_resp.status_code, status.HTTP_200_OK)

        candidate_resp = candidate_client.post(reverse('match-orders-pay-candidate-deposit', args=[order.id]))
        self.assertEqual(candidate_resp.status_code, status.HTTP_200_OK)

        order.refresh_from_db()
        return publisher_resp, candidate_resp

    def test_publisher_and_candidate_deposits_unlock_contact_for_both_sides(self):
        employer = self.create_user(1, role='employer')
        teacher = self.create_user(2, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)

        _, candidate_resp = self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )
        self.assertEqual(order.status, MatchOrder.Status.NEGOTIATING)
        self.assertEqual(candidate_resp.data['contact_phone_visible'], employer.phone)

        publisher_order_resp = employer_client.get(reverse('match-orders-detail', args=[order.id]))
        self.assertEqual(publisher_order_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(publisher_order_resp.data['contact_phone_visible'], teacher.phone)
        self.assertTrue(ContactUnlock.objects.filter(order=order).exists())

    def test_success_requires_both_confirmations_and_keeps_candidate_deposit_as_info_fee(self):
        employer = self.create_user(3, role='employer')
        teacher = self.create_user(4, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)

        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )

        first_confirm = employer_client.post(reverse('match-orders-confirm-success', args=[order.id]))
        self.assertEqual(first_confirm.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.PENDING_SUCCESS_CONFIRMATION)

        second_confirm = teacher_client.post(reverse('match-orders-confirm-success', args=[order.id]))
        self.assertEqual(second_confirm.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        employer.refresh_from_db()
        teacher.refresh_from_db()

        self.assertEqual(order.status, MatchOrder.Status.COMPLETED)
        self.assertEqual(Wallet.objects.get(user=employer).balance, Decimal('200.00'))
        self.assertEqual(Wallet.objects.get(user=teacher).balance, Decimal('100.00'))
        self.assertEqual(employer.completed_order_count, 1)
        self.assertEqual(teacher.completed_order_count, 1)
        self.assertTrue(
            WalletLedger.objects.filter(
                order=order,
                entry_type=WalletLedger.EntryType.CANDIDATE_DEPOSIT_BURN,
                user=teacher,
            ).exists()
        )

    def test_failed_order_auto_refunds_after_cooling_period_and_penalizes_both_sides(self):
        employer = self.create_user(5, role='employer')
        teacher = self.create_user(6, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)

        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )

        fail_resp = employer_client.post(reverse('match-orders-confirm-fail', args=[order.id]))
        self.assertEqual(fail_resp.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.PENDING_FAIL_CONFIRMATION)

        order.cooling_off_until = timezone.now() - timedelta(minutes=1)
        order.save(update_fields=['cooling_off_until', 'updated_at'])
        call_command('process_order_timeouts')

        order.refresh_from_db()
        employer.refresh_from_db()
        teacher.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.FAILED_REFUNDED)
        self.assertEqual(Wallet.objects.get(user=employer).balance, Decimal('200.00'))
        self.assertEqual(Wallet.objects.get(user=teacher).balance, Decimal('200.00'))
        self.assertEqual(employer.cancel_or_fail_count, 1)
        self.assertEqual(teacher.cancel_or_fail_count, 1)

    def test_second_fail_confirmation_immediately_refunds_both_sides(self):
        employer = self.create_user(23, role='employer')
        teacher = self.create_user(24, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)

        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )

        first_fail = employer_client.post(reverse('match-orders-confirm-fail', args=[order.id]))
        self.assertEqual(first_fail.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.PENDING_FAIL_CONFIRMATION)

        second_fail = teacher_client.post(reverse('match-orders-confirm-fail', args=[order.id]))
        self.assertEqual(second_fail.status_code, status.HTTP_200_OK)

        order.refresh_from_db()
        employer.refresh_from_db()
        teacher.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.FAILED_REFUNDED)
        self.assertEqual(Wallet.objects.get(user=employer).balance, Decimal('200.00'))
        self.assertEqual(Wallet.objects.get(user=teacher).balance, Decimal('200.00'))
        self.assertEqual(employer.cancel_or_fail_count, 1)
        self.assertEqual(teacher.cancel_or_fail_count, 1)

    def test_confirmed_report_rewards_innocent_side_and_blacklists_guilty_side(self):
        employer = self.create_user(7, role='employer')
        teacher = self.create_user(8, role='teacher')
        staff = self.create_user(9, role='employer', is_staff=True)
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)

        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )

        fail_resp = employer_client.post(reverse('match-orders-confirm-fail', args=[order.id]))
        self.assertEqual(fail_resp.status_code, status.HTTP_200_OK)

        report_resp = employer_client.post(
            reverse('match-orders-report', args=[order.id]),
            {
                'reported_user': teacher.id,
                'reason_type': 'bypass_trade',
                'evidence_urls': ['https://example.com/chat.png'],
            },
            format='json',
        )
        self.assertEqual(report_resp.status_code, status.HTTP_201_CREATED)

        staff_client = self.api_client_for(staff)
        resolve_resp = staff_client.post(
            reverse('reports-resolve', args=[report_resp.data['id']]),
            {'approved': True, 'decision': '核实存在跳单行为'},
            format='json',
        )
        self.assertEqual(resolve_resp.status_code, status.HTTP_200_OK)

        order.refresh_from_db()
        employer.refresh_from_db()
        teacher.refresh_from_db()

        self.assertEqual(order.status, MatchOrder.Status.CLOSED)
        self.assertTrue(order.fraud_confirmed)
        self.assertTrue(teacher.is_blacklisted)
        self.assertEqual(Wallet.objects.get(user=employer).balance, Decimal('250.00'))
        self.assertEqual(employer.cancel_or_fail_count, 0)
        self.assertEqual(teacher.cancel_or_fail_count, 1)
        self.assertTrue(
            WalletLedger.objects.filter(
                order=order,
                entry_type=WalletLedger.EntryType.REPORT_BOUNTY_REWARD,
                user=employer,
            ).exists()
        )

    def test_failure_restores_frozen_candidate_pool(self):
        employer = self.create_user(10, role='employer')
        teacher_a = self.create_user(11, role='teacher')
        teacher_b = self.create_user(12, role='teacher')

        post = self.create_post(employer)
        intent_a_resp, teacher_a_client = self.create_intent(post=post, candidate=teacher_a)
        order, employer_client = self.select_intent(intent_id=intent_a_resp.data['id'], publisher=employer)

        intent_b_resp, _ = self.create_intent(post=post, candidate=teacher_b)
        intent_b = HireIntent.objects.get(id=intent_b_resp.data['id'])
        self.assertEqual(intent_b.status, HireIntent.Status.FROZEN)

        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher_a,
            publisher_client=employer_client,
            candidate_client=teacher_a_client,
        )
        employer_client.post(reverse('match-orders-confirm-fail', args=[order.id]))

        order.cooling_off_until = timezone.now() - timedelta(minutes=1)
        order.save(update_fields=['cooling_off_until', 'updated_at'])
        employer_client.get(reverse('match-orders-list'))

        intent_b.refresh_from_db()
        self.assertEqual(intent_b.status, HireIntent.Status.PENDING)

    def test_success_closes_other_candidates_without_penalizing_them(self):
        employer = self.create_user(13, role='employer')
        teacher_a = self.create_user(14, role='teacher')
        teacher_b = self.create_user(15, role='teacher')

        post = self.create_post(employer)
        intent_a_resp, teacher_a_client = self.create_intent(post=post, candidate=teacher_a)
        self.create_intent(post=post, candidate=teacher_b)

        order, employer_client = self.select_intent(intent_id=intent_a_resp.data['id'], publisher=employer)
        frozen_intent = HireIntent.objects.filter(post=post, candidate_user=teacher_b).first()
        self.assertEqual(frozen_intent.status, HireIntent.Status.FROZEN)

        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher_a,
            publisher_client=employer_client,
            candidate_client=teacher_a_client,
        )
        employer_client.post(reverse('match-orders-confirm-success', args=[order.id]))
        teacher_a_client.post(reverse('match-orders-confirm-success', args=[order.id]))

        frozen_intent.refresh_from_db()
        teacher_b.refresh_from_db()
        post.refresh_from_db()
        self.assertEqual(frozen_intent.status, HireIntent.Status.CLOSED_DUE_TO_OTHER_SUCCESS)
        self.assertEqual(teacher_b.cancel_or_fail_count, 0)
        self.assertFalse(post.is_active)

    def test_only_completed_orders_can_be_reviewed_and_each_side_can_review_once(self):
        employer = self.create_user(16, role='employer')
        teacher = self.create_user(17, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)

        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )

        invalid_review = employer_client.post(
            reverse('reviews-list'),
            {'order': order.id, 'reviewee': teacher.id, 'score': 5, 'tags': ['准时'], 'content': '尚未完成'},
            format='json',
        )
        self.assertEqual(invalid_review.status_code, status.HTTP_400_BAD_REQUEST)

        employer_client.post(reverse('match-orders-confirm-success', args=[order.id]))
        teacher_client.post(reverse('match-orders-confirm-success', args=[order.id]))

        review_resp = employer_client.post(
            reverse('reviews-list'),
            {'order': order.id, 'reviewee': teacher.id, 'score': 5, 'tags': ['沟通顺畅'], 'content': '合作愉快'},
            format='json',
        )
        self.assertEqual(review_resp.status_code, status.HTTP_201_CREATED)

        duplicate_resp = employer_client.post(
            reverse('reviews-list'),
            {'order': order.id, 'reviewee': teacher.id, 'score': 4, 'tags': ['重复'], 'content': '重复评价'},
            format='json',
        )
        self.assertEqual(duplicate_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(VerifiedReview.objects.filter(order=order, reviewer=employer).count(), 1)

    def test_posts_are_filtered_by_role_and_ordered_by_exposure(self):
        employer_viewer = self.create_user(18, role='employer')
        teacher_viewer = self.create_user(19, role='teacher')
        high_teacher = self.create_user(20, role='teacher', exposure_score='88.00')
        low_teacher = self.create_user(21, role='teacher', exposure_score='12.00')
        employer_author = self.create_user(22, role='employer', exposure_score='66.00')

        high_post = self.create_post(high_teacher, subject='高曝光老师')
        low_post = self.create_post(low_teacher, subject='低曝光老师')
        employer_post = self.create_post(employer_author, subject='雇主需求')

        employer_client = self.api_client_for(employer_viewer)
        teacher_client = self.api_client_for(teacher_viewer)

        employer_resp = employer_client.get(reverse('posts-list'))
        teacher_resp = teacher_client.get(reverse('posts-list'))

        self.assertEqual(employer_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(teacher_resp.status_code, status.HTTP_200_OK)

        employer_results = employer_resp.data['results'] if isinstance(employer_resp.data, dict) else employer_resp.data
        teacher_results = teacher_resp.data['results'] if isinstance(teacher_resp.data, dict) else teacher_resp.data

        self.assertEqual(employer_results[0]['id'], high_post.id)
        self.assertIn(low_post.id, [item['id'] for item in employer_results])
        self.assertEqual([item['id'] for item in teacher_results], [employer_post.id])
