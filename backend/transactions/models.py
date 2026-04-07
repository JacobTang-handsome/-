from django.conf import settings
from django.db import models

from posts.models import Post


class HireIntent(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ACCEPTED = 'accepted', 'Accepted'
        REJECTED = 'rejected', 'Rejected'
        WITHDRAWN = 'withdrawn', 'Withdrawn'

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='hire_intents', db_index=True)
    applicant_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_hire_intents',
        db_index=True,
    )
    post_owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_hire_intents',
        db_index=True,
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'transactions_hire_intent'
        ordering = ['-created_at']


class MatchOrder(models.Model):
    class Status(models.TextChoices):
        AWAITING_TEACHER_DEPOSIT = 'awaiting_teacher_deposit', 'Awaiting teacher deposit'
        CONTACT_UNLOCKED = 'contact_unlocked', 'Contact unlocked'
        NEGOTIATING = 'negotiating', 'Negotiating'
        DEAL_CONFIRM_PENDING = 'deal_confirm_pending', 'Deal confirmation pending'
        COMPLETED = 'completed', 'Completed'
        NOT_DEAL_DECLARED = 'not_deal_declared', 'Not-deal declared'
        DEPOSIT_REFUNDED = 'deposit_refunded', 'Deposit refunded'
        DEPOSIT_RESERVED = 'deposit_reserved', 'Deposit reserved'
        REPORTED = 'reported', 'Reported'
        CLOSED = 'closed', 'Closed'

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='match_orders', db_index=True)
    intent = models.OneToOneField(HireIntent, on_delete=models.CASCADE, related_name='order')
    teacher_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='teacher_orders',
        db_index=True,
    )
    parent_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='parent_orders',
        db_index=True,
    )
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.AWAITING_TEACHER_DEPOSIT, db_index=True)
    teacher_deposit_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    parent_info_fee_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    teacher_deposit_paid_at = models.DateTimeField(null=True, blank=True)
    parent_info_fee_paid_at = models.DateTimeField(null=True, blank=True)
    teacher_deal_declared_at = models.DateTimeField(null=True, blank=True)
    parent_deal_declared_at = models.DateTimeField(null=True, blank=True)
    no_deal_declared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='declared_no_deal_orders',
    )
    contact_unlocked_at = models.DateTimeField(null=True, blank=True)
    fraud_confirmed = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'transactions_match_order'
        ordering = ['-created_at']


class WalletLedger(models.Model):
    class EntryType(models.TextChoices):
        TEACHER_DEPOSIT_LOCK = 'teacher_deposit_lock', 'Teacher deposit lock'
        TEACHER_DEPOSIT_REFUND = 'teacher_deposit_refund', 'Teacher deposit refund'
        TEACHER_DEPOSIT_BURN = 'teacher_deposit_burn', 'Teacher deposit burn'
        PARENT_INFO_FEE_PAY = 'parent_info_fee_pay', 'Parent info fee pay'
        PLATFORM_FEE_INCOME = 'platform_fee_income', 'Platform fee income'
        BOUNTY_REWARD = 'bounty_reward', 'Bounty reward'
        MANUAL_ADJUSTMENT = 'manual_adjustment', 'Manual adjustment'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wallet_ledgers',
        null=True,
        blank=True,
    )
    order = models.ForeignKey(
        MatchOrder,
        on_delete=models.CASCADE,
        related_name='wallet_ledgers',
        null=True,
        blank=True,
    )
    entry_type = models.CharField(max_length=40, choices=EntryType.choices, db_index=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.CharField(max_length=255, blank=True, default='')
    metadata = models.JSONField(blank=True, default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'transactions_wallet_ledger'
        ordering = ['-created_at']


class ContactUnlock(models.Model):
    order = models.OneToOneField(MatchOrder, on_delete=models.CASCADE, related_name='contact_unlock')
    unlock_by_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='contact_unlocks',
    )
    unlock_reason = models.CharField(max_length=120, blank=True, default='')
    unlocked_contact_phone = models.CharField(max_length=20, blank=True, default='')
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'transactions_contact_unlock'


class VerifiedReview(models.Model):
    order = models.ForeignKey(MatchOrder, on_delete=models.CASCADE, related_name='reviews')
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='written_reviews',
    )
    reviewee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_reviews',
    )
    score = models.PositiveSmallIntegerField()
    tags = models.JSONField(blank=True, default=list)
    content = models.TextField(blank=True, default='')
    is_verified = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'transactions_verified_review'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['order', 'reviewer'], name='uniq_review_per_order_reviewer'),
        ]


class OrderReport(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        CONFIRMED = 'confirmed', 'Confirmed'
        REJECTED = 'rejected', 'Rejected'

    order = models.ForeignKey(MatchOrder, on_delete=models.CASCADE, related_name='reports')
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submitted_reports',
    )
    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports_against_me',
    )
    reason_type = models.CharField(max_length=50)
    evidence_urls = models.JSONField(blank=True, default=list)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    decision = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'transactions_order_report'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['order', 'reporter'], name='uniq_report_per_order_reporter'),
        ]
