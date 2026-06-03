import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from payments.models import PaymentOrder
from payments.services import create_wechat_prepay, handle_wechat_payment_notify
from posts.models import Post
from transactions.agreement_content import INFO_FEE_AGREEMENT_TYPE, INFO_FEE_AGREEMENT_VERSION
from transactions.models import AgreementConsentRecord, HireIntent, MatchOrder
from users.coupons import issue_coupon, recommend_coupon_for_order
from users.models import UserCoupon


User = get_user_model()


class CouponPaymentTests(TestCase):
    def create_user(self, suffix, *, role='employer'):
        return User.objects.create_user(
            username=f'payment_coupon_{suffix}',
            wechat_openid=f'payment_coupon_openid_{suffix}',
            phone=f'1350000{suffix:04d}',
            nickname=f'Payment Coupon {suffix}',
            role=role,
        )

    def create_info_fee_order(self):
        publisher = self.create_user(1)
        candidate = self.create_user(2, role='teacher')
        post = Post.objects.create(
            author=publisher,
            post_type=Post.PostType.PARENT,
            subject='Math',
            content='Need tutor',
            unlock_fee=Decimal('120.00'),
            review_status=Post.ReviewStatus.APPROVED,
            reviewed_at=timezone.now(),
            is_active=True,
        )
        intent = HireIntent.objects.create(
            post=post,
            candidate_user=candidate,
            publisher_user=publisher,
            status=HireIntent.Status.SELECTED,
        )
        order = MatchOrder.objects.create(
            post=post,
            intent=intent,
            publisher_user=publisher,
            candidate_user=candidate,
            status=MatchOrder.Status.INFO_FEE_PENDING,
            publisher_deposit_amount=Decimal('100.00'),
            candidate_deposit_amount=Decimal('100.00'),
            publisher_deposit_amount_fen=10000,
            candidate_deposit_amount_fen=10000,
            info_fee_amount=Decimal('49.90'),
            info_fee_amount_fen=4990,
            publisher_deposit_paid_at=timezone.now(),
            candidate_deposit_paid_at=timezone.now(),
        )
        AgreementConsentRecord.objects.create(
            user=candidate,
            order=order,
            agreement_type=INFO_FEE_AGREEMENT_TYPE,
            agreement_version=INFO_FEE_AGREEMENT_VERSION,
            agreed_at=timezone.now(),
            scene='tests',
        )
        return order, candidate

    def test_recommendation_prefers_lowest_payable_amount(self):
        order, candidate = self.create_info_fee_order()
        issue_coupon(
            user=candidate,
            coupon_kind=UserCoupon.CouponKind.TWENTY_OFF,
            source_type=UserCoupon.SourceType.ADMIN_GRANT,
            source_ref='admin:r1',
        )
        better_coupon, _ = issue_coupon(
            user=candidate,
            coupon_kind=UserCoupon.CouponKind.HALF,
            source_type=UserCoupon.SourceType.ADMIN_GRANT,
            source_ref='admin:r2',
        )

        recommendation = recommend_coupon_for_order(user=candidate, order=order)

        self.assertEqual(recommendation['recommended_coupon_id'], better_coupon.id)

    def test_info_fee_payment_uses_coupon_discount_and_marks_used(self):
        order, candidate = self.create_info_fee_order()
        coupon, _ = issue_coupon(
            user=candidate,
            coupon_kind=UserCoupon.CouponKind.HALF,
            source_type=UserCoupon.SourceType.ADMIN_GRANT,
            source_ref='admin:r3',
        )

        payload = create_wechat_prepay(
            order_id=order.id,
            actor=candidate,
            pay_type=PaymentOrder.PayType.INFO_FEE,
            coupon_id=coupon.id,
        )
        payment_order = PaymentOrder.objects.get(id=payload['payment_order_id'])

        self.assertEqual(payment_order.original_amount, Decimal('49.90'))
        self.assertEqual(payment_order.amount, Decimal('24.95'))
        self.assertEqual(payment_order.coupon_id, coupon.id)

        handle_wechat_payment_notify(
            body=json.dumps(
                {
                    'out_trade_no': payload['out_trade_no'],
                    'amount': '24.95',
                    'trade_state': 'SUCCESS',
                    'transaction_id': f"mock_txn_{payload['out_trade_no']}",
                }
            ).encode('utf-8'),
            headers={},
        )

        coupon.refresh_from_db()
        payment_order.refresh_from_db()
        self.assertEqual(payment_order.status, PaymentOrder.Status.PAID)
        self.assertEqual(coupon.status, UserCoupon.Status.USED)
