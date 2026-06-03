from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from posts.models import Post
from transactions.models import HireIntent, MatchOrder, ReferralReward
from transactions.services import issue_referral_reward_for_order
from users.referrals import bind_referral_code, ensure_referral_profile


User = get_user_model()


class ReferralRewardTests(TestCase):
    def create_user(self, suffix, role='employer'):
        return User.objects.create_user(
            username=f'reward_user_{suffix}',
            wechat_openid=f'reward_openid_{suffix}',
            phone=f'1360000{suffix:04d}',
            nickname=f'Reward User {suffix}',
            role=role,
        )

    def create_order(self, *, publisher, candidate, amount='120.00'):
        post = Post.objects.create(
            author=publisher,
            post_type=Post.PostType.PARENT,
            subject='Math',
            content='Need a tutor',
            unlock_fee=Decimal(amount),
            review_status=Post.ReviewStatus.APPROVED,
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
            candidate_deposit_amount=Decimal(amount),
        )

    @override_settings(REFERRAL_FIRST_ORDER_ONLY=True, REFERRAL_REWARD_HOLD_DAYS=3)
    def test_reward_uses_inviter_profile_rate_and_is_idempotent(self):
        inviter = self.create_user(1)
        invitee = self.create_user(2, role='teacher')
        publisher = self.create_user(3)
        profile = ensure_referral_profile(inviter)
        profile.commission_rate = Decimal('0.3000')
        profile.save(update_fields=['commission_rate', 'updated_at'])
        bind_referral_code(user=invitee, invite_code=profile.invite_code, source='test')
        order = self.create_order(publisher=publisher, candidate=invitee, amount='120.00')

        reward = issue_referral_reward_for_order(order)
        repeated = issue_referral_reward_for_order(order)

        self.assertIsNotNone(reward)
        self.assertIsNone(repeated)
        self.assertEqual(reward.reward_base_amount, Decimal('120.00'))
        self.assertEqual(reward.commission_rate, Decimal('0.3000'))
        self.assertEqual(reward.reward_amount, Decimal('36.00'))
        self.assertEqual(reward.status, ReferralReward.Status.FROZEN)

    def test_disabled_inviter_profile_does_not_create_reward(self):
        inviter = self.create_user(4)
        invitee = self.create_user(5, role='teacher')
        publisher = self.create_user(6)
        profile = ensure_referral_profile(inviter)
        bind_referral_code(user=invitee, invite_code=profile.invite_code, source='test')
        profile.is_referral_enabled = False
        profile.save(update_fields=['is_referral_enabled', 'updated_at'])
        order = self.create_order(publisher=publisher, candidate=invitee, amount='100.00')

        self.assertIsNone(issue_referral_reward_for_order(order))
        self.assertFalse(ReferralReward.objects.exists())
