from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from users.models import InvitationBinding, ReferralProfile
from users.referrals import bind_referral_code, ensure_referral_profile


User = get_user_model()


class ReferralBindingTests(TestCase):
    def create_user(self, suffix):
        return User.objects.create_user(
            username=f'ref_user_{suffix}',
            wechat_openid=f'ref_openid_{suffix}',
            phone=f'1370000{suffix:04d}',
            nickname=f'Ref User {suffix}',
        )

    def test_ensure_referral_profile_is_idempotent(self):
        user = self.create_user(1)

        first = ensure_referral_profile(user)
        second = ensure_referral_profile(user)

        self.assertEqual(first.id, second.id)
        self.assertEqual(first.invite_code, user.invite_code)
        self.assertEqual(first.commission_rate, Decimal('0.2000'))

    def test_bind_referral_code_creates_single_binding(self):
        inviter = self.create_user(2)
        invitee = self.create_user(3)
        profile = ensure_referral_profile(inviter)

        binding, created, bind_status = bind_referral_code(
            user=invitee,
            invite_code=profile.invite_code,
            source='test',
        )
        repeated, repeated_created, repeated_status = bind_referral_code(
            user=invitee,
            invite_code=profile.invite_code,
            source='test_again',
        )

        self.assertTrue(created)
        self.assertEqual(bind_status, 'bound')
        self.assertEqual(binding.inviter_id, inviter.id)
        self.assertEqual(repeated.id, binding.id)
        self.assertFalse(repeated_created)
        self.assertEqual(repeated_status, 'already_bound')
        self.assertEqual(InvitationBinding.objects.filter(invitee=invitee).count(), 1)
        invitee.refresh_from_db()
        self.assertEqual(invitee.referred_by_id, inviter.id)

    def test_bind_referral_code_rejects_self_and_disabled_inviter(self):
        inviter = self.create_user(4)
        profile = ensure_referral_profile(inviter)

        with self.assertRaises(ValueError):
            bind_referral_code(user=inviter, invite_code=profile.invite_code)

        invitee = self.create_user(5)
        profile.is_referral_enabled = False
        profile.save(update_fields=['is_referral_enabled', 'updated_at'])

        with self.assertRaises(ValueError):
            bind_referral_code(user=invitee, invite_code=profile.invite_code)
