from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from posts.models import Post
from profiles.models import Resume, UserProfile
from transactions.models import ContactUnlock, MatchOrder, VerifiedReview, WalletLedger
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
            employer_requirements='希望耐心负责' if role == 'employer' else '',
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
            content='需要靠谱家教服务',
            unlock_fee=Decimal(unlock_fee),
            is_active=True,
        )

    def create_hire_intent_and_order(self, *, teacher, parent, unlock_fee='100.00'):
        post = self.create_post(teacher, post_type=Post.PostType.STUDENT, unlock_fee=unlock_fee)
        parent_client = self.api_client_for(parent)
        intent_resp = parent_client.post(reverse('hire-intents-list'), {'post': post.id}, format='json')
        self.assertEqual(intent_resp.status_code, status.HTTP_201_CREATED)

        teacher_client = self.api_client_for(teacher)
        accept_resp = teacher_client.post(reverse('hire-intents-accept', args=[intent_resp.data['id']]))
        self.assertEqual(accept_resp.status_code, status.HTTP_201_CREATED)

        order = MatchOrder.objects.get(id=accept_resp.data['id'])
        return post, order, teacher_client, parent_client

    def lock_deposit(self, *, order, teacher, teacher_client, teacher_balance='200.00'):
        Wallet.objects.update_or_create(user=teacher, defaults={'balance': Decimal(teacher_balance)})
        pay_resp = teacher_client.post(reverse('match-orders-pay-deposit', args=[order.id]))
        self.assertEqual(pay_resp.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        return pay_resp

    def complete_order(self, *, order, teacher_client, parent, parent_client, parent_balance='150.00'):
        declare_resp = teacher_client.post(reverse('match-orders-declare-deal', args=[order.id]))
        self.assertEqual(declare_resp.status_code, status.HTTP_200_OK)
        Wallet.objects.update_or_create(user=parent, defaults={'balance': Decimal(parent_balance)})
        pay_resp = parent_client.post(reverse('match-orders-pay-info-fee', args=[order.id]))
        self.assertEqual(pay_resp.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        return pay_resp

    def test_hire_intent_accept_and_teacher_deposit_unlocks_contact(self):
        teacher = self.create_user(1, role='teacher')
        parent = self.create_user(2, role='employer')
        _, order, teacher_client, _ = self.create_hire_intent_and_order(teacher=teacher, parent=parent)

        pay_resp = self.lock_deposit(order=order, teacher=teacher, teacher_client=teacher_client)

        self.assertEqual(pay_resp.data['status'], MatchOrder.Status.CONTACT_UNLOCKED)
        self.assertEqual(pay_resp.data['contact_phone_visible'], parent.phone)
        self.assertTrue(ContactUnlock.objects.filter(order=order, unlock_by_user=teacher).exists())
        self.assertEqual(Wallet.objects.get(user=teacher).balance, Decimal('100.00'))

    def test_parent_info_fee_completes_order_and_refunds_teacher_deposit(self):
        teacher = self.create_user(3, role='teacher')
        parent = self.create_user(4, role='employer')
        _, order, teacher_client, parent_client = self.create_hire_intent_and_order(teacher=teacher, parent=parent)
        self.lock_deposit(order=order, teacher=teacher, teacher_client=teacher_client)

        self.complete_order(order=order, teacher_client=teacher_client, parent=parent, parent_client=parent_client)

        teacher.refresh_from_db()
        parent.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.COMPLETED)
        self.assertEqual(Wallet.objects.get(user=teacher).balance, Decimal('200.00'))
        self.assertEqual(Wallet.objects.get(user=parent).balance, Decimal('50.00'))
        self.assertEqual(teacher.completed_order_count, 1)
        self.assertEqual(parent.completed_order_count, 1)
        self.assertTrue(
            WalletLedger.objects.filter(order=order, entry_type=WalletLedger.EntryType.TEACHER_DEPOSIT_REFUND).exists()
        )

    def test_no_deal_reserves_deposit_until_teacher_requests_refund(self):
        teacher = self.create_user(5, role='teacher')
        parent = self.create_user(6, role='employer')
        _, order, teacher_client, parent_client = self.create_hire_intent_and_order(teacher=teacher, parent=parent)
        self.lock_deposit(order=order, teacher=teacher, teacher_client=teacher_client)

        no_deal_resp = parent_client.post(reverse('match-orders-declare-no-deal', args=[order.id]))
        self.assertEqual(no_deal_resp.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.DEPOSIT_RESERVED)
        self.assertEqual(Wallet.objects.get(user=teacher).balance, Decimal('100.00'))

        refund_resp = teacher_client.post(reverse('match-orders-request-refund', args=[order.id]))
        self.assertEqual(refund_resp.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.DEPOSIT_REFUNDED)
        self.assertEqual(Wallet.objects.get(user=teacher).balance, Decimal('200.00'))

    def test_only_completed_orders_can_be_reviewed_and_each_side_can_review_once(self):
        teacher = self.create_user(7, role='teacher')
        parent = self.create_user(8, role='employer')
        _, order, teacher_client, parent_client = self.create_hire_intent_and_order(teacher=teacher, parent=parent)
        self.lock_deposit(order=order, teacher=teacher, teacher_client=teacher_client)

        invalid_review_resp = teacher_client.post(
            reverse('reviews-list'),
            {'order': order.id, 'reviewee': parent.id, 'score': 5, 'tags': ['守时'], 'content': '还没完成'},
            format='json',
        )
        self.assertEqual(invalid_review_resp.status_code, status.HTTP_400_BAD_REQUEST)

        self.complete_order(order=order, teacher_client=teacher_client, parent=parent, parent_client=parent_client)

        first_review_resp = teacher_client.post(
            reverse('reviews-list'),
            {'order': order.id, 'reviewee': parent.id, 'score': 5, 'tags': ['沟通顺畅'], 'content': '合作愉快'},
            format='json',
        )
        self.assertEqual(first_review_resp.status_code, status.HTTP_201_CREATED)

        duplicate_review_resp = teacher_client.post(
            reverse('reviews-list'),
            {'order': order.id, 'reviewee': parent.id, 'score': 4, 'tags': ['重复'], 'content': '重复评价'},
            format='json',
        )
        self.assertEqual(duplicate_review_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(VerifiedReview.objects.filter(order=order, reviewer=teacher).count(), 1)

    def test_confirmed_report_blacklists_user_and_awards_bounty(self):
        teacher = self.create_user(9, role='teacher')
        parent = self.create_user(10, role='employer')
        staff = self.create_user(11, role='employer', is_staff=True)
        _, order, teacher_client, parent_client = self.create_hire_intent_and_order(teacher=teacher, parent=parent)
        self.lock_deposit(order=order, teacher=teacher, teacher_client=teacher_client)

        no_deal_resp = parent_client.post(reverse('match-orders-declare-no-deal', args=[order.id]))
        self.assertEqual(no_deal_resp.status_code, status.HTTP_200_OK)

        report_resp = parent_client.post(
            reverse('reports-list'),
            {
                'order': order.id,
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
        teacher.refresh_from_db()
        parent.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.CLOSED)
        self.assertTrue(order.fraud_confirmed)
        self.assertTrue(teacher.is_blacklisted)
        self.assertEqual(parent.wallet.balance, Decimal('100.00'))
        self.assertTrue(
            WalletLedger.objects.filter(order=order, entry_type=WalletLedger.EntryType.BOUNTY_REWARD, user=parent).exists()
        )

    def test_posts_are_ordered_by_author_exposure_score(self):
        viewer = self.create_user(12, role='employer')
        high_author = self.create_user(13, role='teacher', exposure_score='88.00')
        low_author = self.create_user(14, role='teacher', exposure_score='12.00')
        high_post = self.create_post(high_author, subject='高曝光帖子')
        low_post = self.create_post(low_author, subject='低曝光帖子')

        viewer_client = self.api_client_for(viewer)
        resp = viewer_client.get(reverse('posts-list'))

        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        results = resp.data['results'] if isinstance(resp.data, dict) else resp.data
        self.assertEqual(results[0]['id'], high_post.id)
        self.assertIn(low_post.id, [item['id'] for item in results])
