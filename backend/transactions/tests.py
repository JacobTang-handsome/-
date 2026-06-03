from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from payments.models import PaymentOrder, RefundOrder
from posts.models import Post
from profiles.models import Resume, UserProfile
from transactions.agreement_content import (
    ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE,
    ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION,
    INFO_FEE_AGREEMENT_TYPE,
    INFO_FEE_AGREEMENT_VERSION,
)
from transactions.models import (
    AccountRestriction,
    AgreementConsentRecord,
    ContactUnlock,
    HireIntent,
    MatchOrder,
    OrderComplaint,
    OrderReport,
    ReferralReward,
    RiskEvent,
    VerifiedReview,
    ViolationDecisionNotice,
    WalletLedger,
)
from transactions.services import auto_complete_protection_orders, process_payment_timeout_orders
from wallet.models import Wallet


User = get_user_model()


class TransactionFlowTests(APITestCase):
    def grant_agreement_consent(self, *, user, order, agreement_type, version, scene='tests'):
        now = timezone.now()
        return AgreementConsentRecord.objects.create(
            user=user,
            order=order,
            agreement_type=agreement_type,
            agreement_version=version,
            agreed_at=now,
            ip_address='127.0.0.1',
            user_agent='tests',
            scene=scene,
            must_scroll_to_bottom=True,
            scrolled_to_bottom_at=now,
            checked_agreement_at=now,
        )

    def create_user(self, suffix, *, role='employer', is_staff=False, exposure_score='0', total_score='0'):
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
        user.total_score = Decimal(total_score)
        user.save(update_fields=['exposure_score', 'total_score'])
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
                education='bachelor',
                school='测试大学',
                major='数学',
                subject_tags=['数学'],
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
            review_status=Post.ReviewStatus.APPROVED,
            reviewed_at=timezone.now(),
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
        if order.status == MatchOrder.Status.VIEWER_CONFIRM_PENDING:
            confirm_resp = candidate_client.post(reverse('match-orders-confirm-viewer-continue', args=[order.id]))
            self.assertEqual(confirm_resp.status_code, status.HTTP_200_OK)
            order.refresh_from_db()
        self.grant_agreement_consent(
            user=publisher,
            order=order,
            agreement_type=ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE,
            version=ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION,
            scene='publisher_deposit_payment',
        )
        self.grant_agreement_consent(
            user=candidate,
            order=order,
            agreement_type=ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE,
            version=ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION,
            scene='candidate_deposit_payment',
        )

        publisher_resp = publisher_client.post(reverse('match-orders-pay-publisher-deposit', args=[order.id]))
        self.assertEqual(publisher_resp.status_code, status.HTTP_200_OK)
        self.simulate_payment_success(publisher_client, publisher_resp.data)
        order.refresh_from_db()

        candidate_resp = candidate_client.post(reverse('match-orders-pay-candidate-deposit', args=[order.id]))
        self.assertEqual(candidate_resp.status_code, status.HTTP_200_OK)
        self.simulate_payment_success(candidate_client, candidate_resp.data)

        order.refresh_from_db()
        return publisher_resp, candidate_resp

    def pay_info_fee(self, *, order, candidate, candidate_client):
        self.grant_agreement_consent(
            user=candidate,
            order=order,
            agreement_type=INFO_FEE_AGREEMENT_TYPE,
            version=INFO_FEE_AGREEMENT_VERSION,
            scene='viewer_info_fee_payment',
        )
        response = candidate_client.post(reverse('match-orders-pay-info-fee', args=[order.id]))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.simulate_payment_success(candidate_client, response.data)
        order.refresh_from_db()
        return response

    def simulate_payment_success(self, client, payload):
        response = client.post(
            reverse('payments-wechat-notify'),
            {
                'out_trade_no': payload['out_trade_no'],
                'amount': payload['amount'],
                'trade_state': 'SUCCESS',
                'transaction_id': f"mock_txn_{payload['out_trade_no']}",
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response

    def simulate_refund_success(self, client, refund_order):
        response = client.post(
            reverse('payments-wechat-refund-notify'),
            {
                'out_trade_no': refund_order.payment_order.out_trade_no,
                'out_refund_no': refund_order.out_refund_no,
                'amount': str(refund_order.amount),
                'refund_status': 'SUCCESS',
                'refund_id': f'mock_refund_{refund_order.out_refund_no}',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response

    def make_unlocked_order(self, *, publisher, candidate, unlock_fee='100.00'):
        _, order, publisher_client, candidate_client = self.create_selected_order(
            publisher=publisher,
            candidate=candidate,
            unlock_fee=unlock_fee,
        )
        self.pay_both_deposits(
            order=order,
            publisher=publisher,
            candidate=candidate,
            publisher_client=publisher_client,
            candidate_client=candidate_client,
        )
        self.pay_info_fee(order=order, candidate=candidate, candidate_client=candidate_client)
        return order, publisher_client, candidate_client

    def test_48h_payment_timeout_cancels_order_and_refunds_paid_deposits(self):
        employer = self.create_user(701, role='employer')
        teacher = self.create_user(702, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)

        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )
        order.payment_deadline_at = timezone.now() - timedelta(minutes=1)
        order.save(update_fields=['payment_deadline_at', 'updated_at'])

        result = process_payment_timeout_orders()
        self.assertEqual(result['processed'], 1)
        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.REFUNDING)
        self.assertEqual(order.cancel_reason, 'payment_timeout_48h')
        self.assertTrue(RefundOrder.objects.filter(payment_order__match_order=order).exists())

    def test_72h_protection_auto_complete_refunds_both_deposits(self):
        employer = self.create_user(711, role='employer')
        teacher = self.create_user(712, role='teacher')
        order, employer_client, teacher_client = self.make_unlocked_order(publisher=employer, candidate=teacher)
        order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        order.has_complaint = False
        order.save(update_fields=['protection_deadline_at', 'has_complaint', 'updated_at'])

        result = auto_complete_protection_orders()
        self.assertEqual(result['processed'], 1)
        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.COMPLETED)
        self.assertIsNotNone(order.completed_at)
        self.assertTrue(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT,
            ).exists()
        )
        self.assertTrue(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.CANDIDATE_DEPOSIT,
            ).exists()
        )

    def test_72h_protection_auto_complete_keeps_completion_side_effects(self):
        inviter = self.create_user(713, role='teacher')
        employer = self.create_user(714, role='employer')
        teacher = self.create_user(715, role='teacher')
        teacher.referred_by = inviter
        teacher.referred_at = timezone.now()
        teacher.save(update_fields=['referred_by', 'referred_at'])

        order, _, _ = self.make_unlocked_order(publisher=employer, candidate=teacher)
        order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        order.has_complaint = False
        order.save(update_fields=['protection_deadline_at', 'has_complaint', 'updated_at'])

        result = auto_complete_protection_orders()
        self.assertEqual(result['processed'], 1)
        order.refresh_from_db()
        teacher.refresh_from_db()

        self.assertEqual(order.status, MatchOrder.Status.COMPLETED)
        self.assertEqual(teacher.completed_order_count, 1)
        self.assertEqual(ReferralReward.objects.filter(order=order).count(), 1)

    def test_contact_is_released_only_after_info_fee_paid(self):
        employer = self.create_user(1, role='employer')
        teacher = self.create_user(2, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)

        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )
        self.assertEqual(order.status, MatchOrder.Status.INFO_FEE_PENDING)
        self.assertIsNone(order.contact_unlocked_at)
        self.assertFalse(ContactUnlock.objects.filter(order=order).exists())

        self.pay_info_fee(order=order, candidate=teacher, candidate_client=teacher_client)
        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.PROTECTION_ACTIVE)
        candidate_order_resp = teacher_client.get(reverse('match-orders-detail', args=[order.id]))
        self.assertEqual(candidate_order_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(candidate_order_resp.data['contact_phone_visible'], employer.phone)

        publisher_order_resp = employer_client.get(reverse('match-orders-detail', args=[order.id]))
        self.assertEqual(publisher_order_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(publisher_order_resp.data['contact_phone_visible'], teacher.phone)
        self.assertTrue(ContactUnlock.objects.filter(order=order).exists())

    def test_candidate_can_pay_deposit_before_publisher(self):
        employer = self.create_user(21, role='employer')
        teacher = self.create_user(22, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)

        Wallet.objects.update_or_create(user=employer, defaults={'balance': Decimal('200.00')})
        Wallet.objects.update_or_create(user=teacher, defaults={'balance': Decimal('200.00')})

        confirm_resp = teacher_client.post(reverse('match-orders-confirm-viewer-continue', args=[order.id]))
        self.assertEqual(confirm_resp.status_code, status.HTTP_200_OK)

        self.grant_agreement_consent(
            user=employer,
            order=order,
            agreement_type=ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE,
            version=ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION,
            scene='publisher_deposit_payment',
        )
        self.grant_agreement_consent(
            user=teacher,
            order=order,
            agreement_type=ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE,
            version=ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION,
            scene='candidate_deposit_payment',
        )

        candidate_resp = teacher_client.post(reverse('match-orders-pay-candidate-deposit', args=[order.id]))
        self.assertEqual(candidate_resp.status_code, status.HTTP_200_OK)
        self.simulate_payment_success(teacher_client, candidate_resp.data)
        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.AWAITING_PUBLISHER_DEPOSIT)
        self.assertIsNotNone(order.candidate_deposit_paid_at)
        self.assertIsNone(order.publisher_deposit_paid_at)

        publisher_resp = employer_client.post(reverse('match-orders-pay-publisher-deposit', args=[order.id]))
        self.assertEqual(publisher_resp.status_code, status.HTTP_200_OK)
        self.simulate_payment_success(employer_client, publisher_resp.data)
        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.INFO_FEE_PENDING)
        self.assertIsNotNone(order.publisher_deposit_paid_at)

    def test_deposit_payment_requires_latest_agreement_consent(self):
        employer = self.create_user(61, role='employer')
        teacher = self.create_user(62, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)
        Wallet.objects.update_or_create(user=employer, defaults={'balance': Decimal('200.00')})
        confirm_resp = teacher_client.post(reverse('match-orders-confirm-viewer-continue', args=[order.id]))
        self.assertEqual(confirm_resp.status_code, status.HTTP_200_OK)

        no_consent = employer_client.post(reverse('match-orders-pay-publisher-deposit', args=[order.id]))
        self.assertEqual(no_consent.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('agreement', str(no_consent.data.get('detail', '')).lower())

    def test_confirm_success_endpoint_is_disabled_in_new_flow(self):
        employer = self.create_user(63, role='employer')
        teacher = self.create_user(64, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)
        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )
        self.pay_info_fee(order=order, candidate=teacher, candidate_client=teacher_client)

        resp = employer_client.post(reverse('match-orders-confirm-success', args=[order.id]))
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('no longer part of the main order flow', str(resp.data.get('detail', '')).lower())

    def test_confirm_fail_endpoint_is_disabled_in_new_flow(self):
        employer = self.create_user(65, role='employer')
        teacher = self.create_user(66, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)
        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )
        self.pay_info_fee(order=order, candidate=teacher, candidate_client=teacher_client)

        resp = employer_client.post(reverse('match-orders-confirm-fail', args=[order.id]))
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('no longer part of the main order flow', str(resp.data.get('detail', '')).lower())

    def test_valid_complaint_refunds_innocent_deposit_and_info_fee(self):
        employer = self.create_user(81, role='employer')
        teacher = self.create_user(82, role='teacher')
        staff = self.create_user(83, role='employer', is_staff=True)
        order, _, teacher_client = self.make_unlocked_order(publisher=employer, candidate=teacher)

        complaint_resp = teacher_client.post(
            reverse('order-complaints-list'),
            {
                'order': order.id,
                'target_user': employer.id,
                'complaint_type': OrderComplaint.ComplaintType.CONTACT_INVALID,
                'reason': 'contact invalid and unreachable',
                'evidence_urls': ['https://example.com/evidence-contact-invalid.png'],
            },
            format='json',
        )
        self.assertEqual(complaint_resp.status_code, status.HTTP_201_CREATED, complaint_resp.data)

        staff_client = self.api_client_for(staff)
        resolve_resp = staff_client.post(
            reverse('order-complaints-resolve', args=[complaint_resp.data['id']]),
            {
                'resolution': 'valid',
                'admin_reply': 'validated: effective contact not completed',
            },
            format='json',
        )
        self.assertEqual(resolve_resp.status_code, status.HTTP_200_OK)

        complaint = OrderComplaint.objects.get(pk=complaint_resp.data['id'])
        self.assertEqual(complaint.status, OrderComplaint.Status.RESOLVED_VALID)
        self.assertIsNotNone(complaint.penalty_finalized_at)
        self.assertTrue(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.CANDIDATE_DEPOSIT,
            ).exists()
        )
        self.assertTrue(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.INFO_FEE,
            ).exists()
        )
        self.assertFalse(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT,
            ).exists()
        )
        self.assertTrue(
            AccountRestriction.objects.filter(
                user=employer,
                complaint=complaint,
                source_type=AccountRestriction.SourceType.COMPLAINT,
            ).exists()
        )

    def test_invalid_complaint_refunds_both_deposits_only(self):
        employer = self.create_user(84, role='employer')
        teacher = self.create_user(85, role='teacher')
        staff = self.create_user(86, role='employer', is_staff=True)
        order, _, teacher_client = self.make_unlocked_order(publisher=employer, candidate=teacher)

        complaint_resp = teacher_client.post(
            reverse('order-complaints-list'),
            {
                'order': order.id,
                'target_user': employer.id,
                'complaint_type': OrderComplaint.ComplaintType.OTHER_SERIOUS,
                'reason': 'suspected issue but evidence is insufficient',
                'evidence_urls': [],
            },
            format='json',
        )
        self.assertEqual(complaint_resp.status_code, status.HTTP_201_CREATED)

        staff_client = self.api_client_for(staff)
        resolve_resp = staff_client.post(
            reverse('order-complaints-resolve', args=[complaint_resp.data['id']]),
            {
                'resolution': 'invalid',
                'admin_reply': 'current evidence does not support the complaint',
            },
            format='json',
        )
        self.assertEqual(resolve_resp.status_code, status.HTTP_200_OK)

        complaint = OrderComplaint.objects.get(pk=complaint_resp.data['id'])
        self.assertEqual(complaint.status, OrderComplaint.Status.RESOLVED_INVALID)
        self.assertTrue(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT,
            ).exists()
        )
        self.assertTrue(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.CANDIDATE_DEPOSIT,
            ).exists()
        )
        self.assertFalse(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.INFO_FEE,
            ).exists()
        )

    def test_both_fault_complaint_refunds_info_fee_without_refunding_deposits(self):
        employer = self.create_user(87, role='employer')
        teacher = self.create_user(88, role='teacher')
        staff = self.create_user(89, role='employer', is_staff=True)
        order, _, teacher_client = self.make_unlocked_order(publisher=employer, candidate=teacher)

        complaint_resp = teacher_client.post(
            reverse('order-complaints-list'),
            {
                'order': order.id,
                'target_user': employer.id,
                'complaint_type': OrderComplaint.ComplaintType.CONTACT_INVALID,
                'reason': 'both sides have issues and contact was not completed',
                'evidence_urls': ['https://example.com/both-fault.png'],
            },
            format='json',
        )
        self.assertEqual(complaint_resp.status_code, status.HTTP_201_CREATED)

        staff_client = self.api_client_for(staff)
        resolve_resp = staff_client.post(
            reverse('order-complaints-resolve', args=[complaint_resp.data['id']]),
            {
                'resolution': 'both_fault',
                'admin_reply': 'both sides violated rules and contact was not completed',
            },
            format='json',
        )
        self.assertEqual(resolve_resp.status_code, status.HTTP_200_OK)

        complaint = OrderComplaint.objects.get(pk=complaint_resp.data['id'])
        self.assertEqual(complaint.status, OrderComplaint.Status.RESOLVED_BOTH_FAULT)
        self.assertTrue(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.INFO_FEE,
            ).exists()
        )
        self.assertFalse(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT,
            ).exists()
        )
        self.assertFalse(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.CANDIDATE_DEPOSIT,
            ).exists()
        )
        self.assertTrue(
            AccountRestriction.objects.filter(
                user=teacher,
                complaint=complaint,
                restriction_type=AccountRestriction.RestrictionType.WARNING,
            ).exists()
        )

    def test_resolved_invalid_complaint_can_be_appealed_once(self):
        employer = self.create_user(90, role='employer')
        teacher = self.create_user(91, role='teacher')
        staff = self.create_user(92, role='employer', is_staff=True)
        order, _, teacher_client = self.make_unlocked_order(publisher=employer, candidate=teacher)

        complaint_resp = teacher_client.post(
            reverse('order-complaints-list'),
            {
                'order': order.id,
                'target_user': employer.id,
                'complaint_type': OrderComplaint.ComplaintType.OTHER_SERIOUS,
                'reason': 'submit complaint first and wait for review',
                'evidence_urls': [],
            },
            format='json',
        )
        self.assertEqual(complaint_resp.status_code, status.HTTP_201_CREATED)

        staff_client = self.api_client_for(staff)
        resolve_resp = staff_client.post(
            reverse('order-complaints-resolve', args=[complaint_resp.data['id']]),
            {
                'resolution': 'invalid',
                'admin_reply': 'complaint not established',
            },
            format='json',
        )
        self.assertEqual(resolve_resp.status_code, status.HTTP_200_OK)

        appeal_resp = teacher_client.post(
            reverse('order-complaints-submit-appeal', args=[complaint_resp.data['id']]),
            {
                'appeal_reason': 'new chat evidence attached for another review',
                'appeal_evidence_urls': ['https://example.com/new-evidence.png'],
            },
            format='json',
        )
        self.assertEqual(appeal_resp.status_code, status.HTTP_200_OK)

        complaint = OrderComplaint.objects.get(pk=complaint_resp.data['id'])
        self.assertEqual(complaint.appeal_status, OrderComplaint.AppealStatus.PENDING)
        self.assertEqual(complaint.appeal_count, 1)

    def test_same_device_order_is_flagged_for_manual_review(self):
        employer = self.create_user(301, role='employer')
        teacher = self.create_user(302, role='teacher')
        post = self.create_post(employer)
        teacher_client = self.api_client_for(teacher)
        employer_client = self.api_client_for(employer)

        intent_resp = teacher_client.post(
            reverse('hire-intents-list'),
            {'post': post.id},
            format='json',
            HTTP_X_DEVICE_ID='shared-device',
        )
        self.assertEqual(intent_resp.status_code, status.HTTP_201_CREATED)
        select_resp = employer_client.post(
            reverse('hire-intents-select', args=[intent_resp.data['id']]),
            HTTP_X_DEVICE_ID='shared-device',
        )
        self.assertEqual(select_resp.status_code, status.HTTP_201_CREATED)

        order = MatchOrder.objects.get(pk=select_resp.data['id'])
        self.assertIn('suspicious_same_device', order.risk_flags)
        self.assertEqual(order.risk_level, 'medium')
        self.assertTrue(order.manual_review_required)
        self.assertTrue(RiskEvent.objects.filter(event_type=RiskEvent.EventType.ORDER_SELECTED, order=order).exists())

    def test_protection_auto_complete_completes_order_without_burning_candidate_deposit(self):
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

        self.pay_info_fee(order=order, candidate=teacher, candidate_client=teacher_client)
        order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        order.has_complaint = False
        order.save(update_fields=['protection_deadline_at', 'has_complaint', 'updated_at'])

        result = auto_complete_protection_orders()
        self.assertEqual(result['processed'], 1)
        order.refresh_from_db()
        employer.refresh_from_db()
        teacher.refresh_from_db()

        self.assertEqual(order.status, MatchOrder.Status.COMPLETED)
        self.assertEqual(teacher.completed_order_count, 1)
        self.assertTrue(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT,
            ).exists()
        )
        self.assertTrue(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.CANDIDATE_DEPOSIT,
            ).exists()
        )
        self.assertFalse(
            RefundOrder.objects.filter(
                payment_order__match_order=order,
                payment_order__pay_type=PaymentOrder.PayType.INFO_FEE,
            ).exists()
        )
        self.assertFalse(
            WalletLedger.objects.filter(
                order=order,
                entry_type=WalletLedger.EntryType.CANDIDATE_DEPOSIT_BURN,
            ).exists()
        )
        self.assertTrue(
            WalletLedger.objects.filter(
                order=order,
                entry_type=WalletLedger.EntryType.INFO_FEE_PAID,
            ).exists()
        )

    def test_referred_candidate_first_completed_order_issues_referral_reward_once(self):
        inviter = self.create_user(201, role='teacher')
        employer = self.create_user(202, role='employer')
        second_employer = self.create_user(203, role='employer')
        teacher = self.create_user(204, role='teacher')
        teacher.referred_by = inviter
        teacher.referred_at = timezone.now()
        teacher.save(update_fields=['referred_by', 'referred_at'])

        order, _, teacher_client = self.make_unlocked_order(publisher=employer, candidate=teacher)
        order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        order.has_complaint = False
        order.save(update_fields=['protection_deadline_at', 'has_complaint', 'updated_at'])
        auto_complete_protection_orders()

        self.assertEqual(ReferralReward.objects.count(), 1)
        reward = ReferralReward.objects.get()
        self.assertEqual(reward.inviter_id, inviter.id)
        self.assertEqual(reward.invitee_id, teacher.id)
        self.assertEqual(reward.info_fee_amount, Decimal('49.90'))
        self.assertEqual(reward.reward_amount, (reward.info_fee_amount * reward.commission_rate).quantize(Decimal('0.01')))
        self.assertEqual(reward.status, ReferralReward.Status.FROZEN)
        self.assertIsNotNone(reward.available_at)
        inviter_wallet = Wallet.objects.filter(user=inviter).first()
        self.assertEqual(inviter_wallet.balance if inviter_wallet else Decimal('0.00'), Decimal('0.00'))
        self.assertFalse(WalletLedger.objects.filter(order=order, entry_type=WalletLedger.EntryType.REFERRAL_REWARD).exists())

        reward.available_at = timezone.now() - timedelta(minutes=1)
        reward.save(update_fields=['available_at', 'updated_at'])
        call_command('release_pending_referral_rewards')
        reward.refresh_from_db()
        self.assertEqual(reward.status, ReferralReward.Status.AVAILABLE)
        self.assertEqual(Wallet.objects.get(user=inviter).balance, reward.reward_amount)
        self.assertTrue(WalletLedger.objects.filter(order=order, entry_type=WalletLedger.EntryType.REFERRAL_REWARD, user=inviter).exists())

        second_order, _, teacher_client = self.make_unlocked_order(publisher=second_employer, candidate=teacher)
        second_order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        second_order.has_complaint = False
        second_order.save(update_fields=['protection_deadline_at', 'has_complaint', 'updated_at'])
        auto_complete_protection_orders()

        self.assertEqual(ReferralReward.objects.count(), 1)
        self.assertEqual(Wallet.objects.get(user=inviter).balance, reward.reward_amount)

    def test_fraud_marked_completed_order_does_not_issue_referral_reward(self):
        inviter = self.create_user(205, role='teacher')
        employer = self.create_user(206, role='employer')
        teacher = self.create_user(207, role='teacher')
        teacher.referred_by = inviter
        teacher.referred_at = timezone.now()
        teacher.save(update_fields=['referred_by', 'referred_at'])

        order, _, _ = self.make_unlocked_order(publisher=employer, candidate=teacher)
        order.fraud_confirmed = True
        order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        order.has_complaint = False
        order.save(update_fields=['fraud_confirmed', 'protection_deadline_at', 'has_complaint', 'updated_at'])
        auto_complete_protection_orders()

        self.assertFalse(ReferralReward.objects.exists())
        inviter_wallet = Wallet.objects.filter(user=inviter).first()
        self.assertEqual(inviter_wallet.balance if inviter_wallet else Decimal('0.00'), Decimal('0.00'))

    def test_pending_referral_reward_is_cancelled_if_completed_order_becomes_risky_before_release(self):
        inviter = self.create_user(208, role='teacher')
        employer = self.create_user(209, role='employer')
        teacher = self.create_user(210, role='teacher')
        teacher.referred_by = inviter
        teacher.referred_at = timezone.now()
        teacher.save(update_fields=['referred_by', 'referred_at'])

        order, _, _ = self.make_unlocked_order(publisher=employer, candidate=teacher)
        order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        order.has_complaint = False
        order.save(update_fields=['protection_deadline_at', 'has_complaint', 'updated_at'])
        auto_complete_protection_orders()

        reward = ReferralReward.objects.get()
        reward.available_at = timezone.now() - timedelta(minutes=1)
        reward.save(update_fields=['available_at', 'updated_at'])
        order.fraud_confirmed = True
        order.save(update_fields=['fraud_confirmed', 'updated_at'])

        call_command('release_pending_referral_rewards')

        reward.refresh_from_db()
        self.assertEqual(reward.status, ReferralReward.Status.CANCELLED)
        inviter_wallet = Wallet.objects.filter(user=inviter).first()
        self.assertEqual(inviter_wallet.balance if inviter_wallet else Decimal('0.00'), Decimal('0.00'))
        self.assertFalse(WalletLedger.objects.filter(order=order, entry_type=WalletLedger.EntryType.REFERRAL_REWARD).exists())

    def test_confirm_fail_endpoint_does_not_change_order_during_protection_flow(self):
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

        self.pay_info_fee(order=order, candidate=teacher, candidate_client=teacher_client)

        fail_resp = employer_client.post(reverse('match-orders-confirm-fail', args=[order.id]))
        self.assertEqual(fail_resp.status_code, status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.PROTECTION_ACTIVE)
        self.assertIn('no longer part of the main order flow', str(fail_resp.data.get('detail', '')).lower())

    def test_confirm_fail_endpoint_does_not_refund_or_mutate_order(self):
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

        self.pay_info_fee(order=order, candidate=teacher, candidate_client=teacher_client)

        second_fail = teacher_client.post(reverse('match-orders-confirm-fail', args=[order.id]))
        self.assertEqual(second_fail.status_code, status.HTTP_400_BAD_REQUEST)

        order.refresh_from_db()
        self.assertEqual(order.status, MatchOrder.Status.PROTECTION_ACTIVE)
        self.assertFalse(RefundOrder.objects.filter(payment_order__match_order=order).exists())

    def test_confirmed_report_rewards_innocent_side_and_blacklists_guilty_side(self):
        employer = self.create_user(7, role='employer')
        teacher = self.create_user(8, role='teacher')
        staff = self.create_user(9, role='employer', is_staff=True)
        order, employer_client, _ = self.make_unlocked_order(publisher=employer, candidate=teacher)
        order.report_window_open = True
        order.cooling_off_until = timezone.now() + timedelta(hours=24)
        order.failure_finalized_at = None
        order.status = MatchOrder.Status.PENDING_FAIL_CONFIRMATION
        order.save(update_fields=['report_window_open', 'cooling_off_until', 'failure_finalized_at', 'status', 'updated_at'])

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
        notices = ViolationDecisionNotice.objects.filter(order=order, report_id=report_resp.data['id'])
        self.assertEqual(notices.count(), 2)
        self.assertTrue(all(n.document_no.startswith('MTA-') for n in notices))
        self.assertTrue(all('违规处理决定书' in n.title for n in notices))

    def test_payment_timeout_restores_frozen_candidate_pool(self):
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
        order.payment_deadline_at = timezone.now() - timedelta(minutes=1)
        order.save(update_fields=['payment_deadline_at', 'updated_at'])

        process_payment_timeout_orders()

        intent_b.refresh_from_db()
        self.assertEqual(intent_b.status, HireIntent.Status.PENDING)

    def test_completed_order_restores_other_candidates_without_penalizing_them(self):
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
        self.pay_info_fee(order=order, candidate=teacher_a, candidate_client=teacher_a_client)
        order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        order.has_complaint = False
        order.save(update_fields=['protection_deadline_at', 'has_complaint', 'updated_at'])
        auto_complete_protection_orders()

        frozen_intent.refresh_from_db()
        teacher_b.refresh_from_db()
        post.refresh_from_db()
        self.assertEqual(frozen_intent.status, HireIntent.Status.PENDING)
        self.assertEqual(teacher_b.cancel_or_fail_count, 0)
        self.assertTrue(post.is_active)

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

        self.pay_info_fee(order=order, candidate=teacher, candidate_client=teacher_client)
        order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        order.has_complaint = False
        order.save(update_fields=['protection_deadline_at', 'has_complaint', 'updated_at'])
        auto_complete_protection_orders()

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

    def test_posts_are_filtered_by_role_and_ordered_by_teacher_total_score(self):
        employer_viewer = self.create_user(18, role='employer')
        teacher_viewer = self.create_user(19, role='teacher')
        high_teacher = self.create_user(20, role='teacher', exposure_score='12.00', total_score='88.00')
        low_teacher = self.create_user(21, role='teacher', exposure_score='99.00', total_score='12.00')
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
        self.assertEqual(employer_results[0]['author_total_score'], '88.00')

    def test_public_post_contact_information_is_rejected(self):
        teacher = self.create_user(303, role='teacher')
        client = self.api_client_for(teacher)

        response = client.post(
            reverse('posts-list'),
            {
                'subject': '数学家教',
                'content': '加我微信 wx_demo1234 详聊',
                'unlock_fee': '100.00',
                'selected_location': {'latitude': 22.5431, 'longitude': 114.0579, 'text': '深圳', 'address': '深圳市'},
            },
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @override_settings(POST_LIST_CACHE_TTL=0)
    def test_posts_list_query_count_stays_constant_for_paginated_results(self):
        employer_viewer = self.create_user(25, role='employer')
        for suffix in range(60, 78):
            teacher = self.create_user(suffix, role='teacher', total_score=str(100 - suffix))
            self.create_post(teacher, subject=f'post-{suffix}')

        client = self.api_client_for(employer_viewer)
        with CaptureQueriesContext(connection) as queries:
            response = client.get(reverse('posts-list'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertLessEqual(len(queries), 4)

    def test_payment_timeouts_do_not_freeze_teacher_under_new_flow(self):
        employer_a = self.create_user(30, role='employer')
        employer_b = self.create_user(31, role='employer')
        teacher = self.create_user(32, role='teacher')

        _, order_one, employer_a_client, teacher_client = self.create_selected_order(
            publisher=employer_a,
            candidate=teacher,
        )
        self.pay_both_deposits(
            order=order_one,
            publisher=employer_a,
            candidate=teacher,
            publisher_client=employer_a_client,
            candidate_client=teacher_client,
        )
        order_one.payment_deadline_at = timezone.now() - timedelta(minutes=1)
        order_one.save(update_fields=['payment_deadline_at', 'updated_at'])
        process_payment_timeout_orders()

        _, order_two, employer_b_client, teacher_client = self.create_selected_order(
            publisher=employer_b,
            candidate=teacher,
        )
        self.pay_both_deposits(
            order=order_two,
            publisher=employer_b,
            candidate=teacher,
            publisher_client=employer_b_client,
            candidate_client=teacher_client,
        )
        order_two.payment_deadline_at = timezone.now() - timedelta(minutes=1)
        order_two.save(update_fields=['payment_deadline_at', 'updated_at'])
        process_payment_timeout_orders()

        teacher.refresh_from_db()
        self.assertEqual(teacher.teacher_failure_streak, 0)
        self.assertIsNone(teacher.teacher_freeze_until)

    def test_frozen_teacher_cannot_create_new_hire_intent(self):
        teacher = self.create_user(33, role='teacher')
        teacher.teacher_failure_streak = 2
        teacher.teacher_freeze_until = timezone.now() + timedelta(days=7)
        teacher.teacher_freeze_reason = '连续两次解锁联系方式后协商失败，账号已进入 7 天冻结期。'
        teacher.save(update_fields=['teacher_failure_streak', 'teacher_freeze_until', 'teacher_freeze_reason'])

        employer = self.create_user(34, role='employer')
        post = self.create_post(employer)
        teacher_client = self.api_client_for(teacher)

        response = teacher_client.post(reverse('hire-intents-list'), {'post': post.id}, format='json')

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn('freeze_until', response.data)

    def test_teacher_success_resets_streak_and_unfreezes_account(self):
        employer = self.create_user(35, role='employer')
        teacher = self.create_user(36, role='teacher')
        order, employer_client, teacher_client = self.make_unlocked_order(
            publisher=employer,
            candidate=teacher,
        )
        teacher.teacher_failure_streak = 2
        teacher.teacher_freeze_until = timezone.now() + timedelta(days=7)
        teacher.teacher_freeze_reason = '连续两次解锁联系方式后协商失败，账号已进入 7 天冻结期。'
        teacher.save(update_fields=['teacher_failure_streak', 'teacher_freeze_until', 'teacher_freeze_reason'])

        order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        order.has_complaint = False
        order.save(update_fields=['protection_deadline_at', 'has_complaint', 'updated_at'])
        auto_complete_protection_orders()

        teacher.refresh_from_db()
        self.assertEqual(teacher.teacher_failure_streak, 0)
        self.assertIsNone(teacher.teacher_freeze_until)
        self.assertEqual(teacher.teacher_freeze_reason, '')

    def test_completed_order_clears_existing_teacher_failure_streak(self):
        employer_a = self.create_user(37, role='employer')
        employer_b = self.create_user(38, role='employer')
        employer_c = self.create_user(39, role='employer')
        teacher = self.create_user(40, role='teacher')

        success_order, employer_b_client, teacher_client = self.make_unlocked_order(
            publisher=employer_b,
            candidate=teacher,
        )
        teacher.teacher_failure_streak = 1
        teacher.teacher_freeze_until = timezone.now() + timedelta(days=1)
        teacher.teacher_freeze_reason = 'legacy streak'
        teacher.save(update_fields=['teacher_failure_streak', 'teacher_freeze_until', 'teacher_freeze_reason'])
        success_order.protection_deadline_at = timezone.now() - timedelta(minutes=1)
        success_order.has_complaint = False
        success_order.save(update_fields=['protection_deadline_at', 'has_complaint', 'updated_at'])
        auto_complete_protection_orders()

        teacher.refresh_from_db()
        self.assertEqual(teacher.teacher_failure_streak, 0)
        self.assertIsNone(teacher.teacher_freeze_until)

    def test_failed_order_before_contact_unlock_does_not_count_toward_freeze(self):
        employer = self.create_user(41, role='employer')
        teacher = self.create_user(42, role='teacher')
        _, order, employer_client, teacher_client = self.create_selected_order(publisher=employer, candidate=teacher)

        self.pay_both_deposits(
            order=order,
            publisher=employer,
            candidate=teacher,
            publisher_client=employer_client,
            candidate_client=teacher_client,
        )

        order.payment_deadline_at = timezone.now() - timedelta(minutes=1)
        order.save(update_fields=['payment_deadline_at', 'updated_at'])
        process_payment_timeout_orders()

        teacher.refresh_from_db()
        self.assertEqual(teacher.teacher_failure_streak, 0)
        self.assertIsNone(teacher.teacher_freeze_until)

    def test_employer_failures_do_not_trigger_teacher_freeze_mechanism(self):
        teacher_publisher = self.create_user(43, role='teacher')
        employer_candidate = self.create_user(44, role='employer')

        order, teacher_client, employer_client = self.make_unlocked_order(
            publisher=teacher_publisher,
            candidate=employer_candidate,
        )
        teacher_fail = teacher_client.post(reverse('match-orders-confirm-fail', args=[order.id]))
        employer_fail = employer_client.post(reverse('match-orders-confirm-fail', args=[order.id]))
        self.assertEqual(teacher_fail.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(employer_fail.status_code, status.HTTP_400_BAD_REQUEST)

        employer_candidate.refresh_from_db()
        self.assertFalse(hasattr(employer_candidate, 'teacher_freeze_until') and employer_candidate.teacher_freeze_until)
        self.assertEqual(employer_candidate.teacher_failure_streak, 0)

    def test_timeout_driven_payment_expiry_does_not_count_toward_teacher_freeze(self):
        employer_a = self.create_user(45, role='employer')
        employer_b = self.create_user(46, role='employer')
        teacher = self.create_user(47, role='teacher')

        _, first_order, employer_a_client, teacher_client = self.create_selected_order(
            publisher=employer_a,
            candidate=teacher,
        )
        self.pay_both_deposits(
            order=first_order,
            publisher=employer_a,
            candidate=teacher,
            publisher_client=employer_a_client,
            candidate_client=teacher_client,
        )
        first_order.payment_deadline_at = timezone.now() - timedelta(minutes=1)
        first_order.save(update_fields=['payment_deadline_at', 'updated_at'])
        process_payment_timeout_orders()

        _, second_order, employer_b_client, teacher_client = self.create_selected_order(
            publisher=employer_b,
            candidate=teacher,
        )
        self.pay_both_deposits(
            order=second_order,
            publisher=employer_b,
            candidate=teacher,
            publisher_client=employer_b_client,
            candidate_client=teacher_client,
        )
        second_order.payment_deadline_at = timezone.now() - timedelta(minutes=1)
        second_order.save(update_fields=['payment_deadline_at', 'updated_at'])
        process_payment_timeout_orders()

        teacher.refresh_from_db()
        self.assertEqual(teacher.teacher_failure_streak, 0)
        self.assertIsNone(teacher.teacher_freeze_until)
