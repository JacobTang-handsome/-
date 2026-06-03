from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from posts.models import Post
from transactions.models import HireIntent, MatchOrder
from users.coupons import (
    grant_first_100_free_coupons,
    issue_launch_first_100_free_coupon_for_new_user,
    issue_referral_coupon_for_completed_order,
)
from users.models import UserCoupon
from users.referrals import bind_referral_code, ensure_referral_profile


User = get_user_model()


class CouponIssuanceTests(TestCase):
    def create_user(self, suffix, *, role='employer', **extra):
        return User.objects.create_user(
            username=f'coupon_user_{suffix}',
            wechat_openid=f'coupon_openid_{suffix}',
            phone=f'1390000{suffix:04d}',
            nickname=f'Coupon User {suffix}',
            role=role,
            **extra,
        )

    def create_completed_order(self, *, publisher, candidate):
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
        return MatchOrder.objects.create(
            post=post,
            intent=intent,
            publisher_user=publisher,
            candidate_user=candidate,
            status=MatchOrder.Status.COMPLETED,
            info_fee_amount=Decimal('49.90'),
            info_fee_amount_fen=4990,
            completed_at=timezone.now(),
        )

    def test_binding_grants_inviter_and_invitee_coupons_once(self):
        inviter = self.create_user(1)
        invitee = self.create_user(2, role='teacher')
        profile = ensure_referral_profile(inviter)

        bind_referral_code(user=invitee, invite_code=profile.invite_code, source='test')
        bind_referral_code(user=invitee, invite_code=profile.invite_code, source='test')

        self.assertEqual(
            UserCoupon.objects.filter(
                user=inviter,
                source_type=UserCoupon.SourceType.REFERRAL_BIND_INVITER_20OFF,
            ).count(),
            1,
        )
        self.assertEqual(
            UserCoupon.objects.filter(
                user=invitee,
                source_type=UserCoupon.SourceType.REFERRAL_BIND_INVITEE_50OFF,
            ).count(),
            1,
        )

    def test_first_completed_order_grants_inviter_half_coupon_once(self):
        inviter = self.create_user(3)
        invitee = self.create_user(4, role='teacher')
        publisher = self.create_user(5)
        profile = ensure_referral_profile(inviter)
        bind_referral_code(user=invitee, invite_code=profile.invite_code, source='test')

        first_order = self.create_completed_order(publisher=publisher, candidate=invitee)
        second_order = self.create_completed_order(publisher=publisher, candidate=invitee)

        first_coupon = issue_referral_coupon_for_completed_order(first_order)
        second_coupon = issue_referral_coupon_for_completed_order(second_order)

        self.assertIsNotNone(first_coupon)
        self.assertIsNone(second_coupon)
        self.assertEqual(first_coupon.user_id, inviter.id)
        self.assertEqual(first_coupon.coupon_kind, UserCoupon.CouponKind.HALF)

    def test_grant_first_100_excludes_non_real_users(self):
        for index in range(1, 103):
            self.create_user(index)
        self.create_user(201, is_demo=True)
        self.create_user(202, is_staff=True)
        self.create_user(203, is_active=False)
        self.create_user(204, is_blacklisted=True)

        result = grant_first_100_free_coupons()

        self.assertEqual(result['granted'], 100)
        self.assertEqual(
            UserCoupon.objects.filter(source_type=UserCoupon.SourceType.SYSTEM_FIRST_100_FREE).count(),
            100,
        )

    def test_launch_first_100_free_stops_after_one_hundred_users(self):
        users = [self.create_user(index) for index in range(301, 402)]

        granted = [issue_launch_first_100_free_coupon_for_new_user(user=user) for user in users]

        self.assertEqual(sum(1 for item in granted if item is not None), 100)
        self.assertEqual(
            UserCoupon.objects.filter(source_type=UserCoupon.SourceType.LAUNCH_FIRST_100_FREE).count(),
            100,
        )
        self.assertFalse(
            UserCoupon.objects.filter(
                user=users[-1],
                source_type=UserCoupon.SourceType.LAUNCH_FIRST_100_FREE,
            ).exists()
        )
