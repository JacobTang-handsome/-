from django.conf import settings
from django.db import models

from posts.models import Post


class HireIntent(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        SELECTED = 'selected', 'Selected'
        REJECTED = 'rejected', 'Rejected'
        WITHDRAWN = 'withdrawn', 'Withdrawn'
        FROZEN = 'frozen', 'Frozen'
        CLOSED_DUE_TO_OTHER_SUCCESS = 'closed_due_to_other_success', 'Closed due to other success'

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='hire_intents', db_index=True)
    candidate_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_hire_intents',
        db_index=True,
    )
    publisher_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_hire_intents',
        db_index=True,
    )
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'transactions_hire_intent'
        ordering = ['-created_at']


class MatchOrder(models.Model):
    class Status(models.TextChoices):
        AWAITING_PUBLISHER_DEPOSIT = 'awaiting_publisher_deposit', 'Awaiting publisher deposit'
        AWAITING_CANDIDATE_DEPOSIT = 'awaiting_candidate_deposit', 'Awaiting candidate deposit'
        NEGOTIATING = 'negotiating', 'Negotiating'
        PENDING_SUCCESS_CONFIRMATION = 'pending_success_confirmation', 'Pending success confirmation'
        PENDING_FAIL_CONFIRMATION = 'pending_fail_confirmation', 'Pending fail confirmation'
        COOLING_OFF = 'cooling_off', 'Cooling off'
        COMPLETED = 'completed', 'Completed'
        FAILED_REFUNDED = 'failed_refunded', 'Failed and refunded'
        REPORTED = 'reported', 'Reported'
        CLOSED = 'closed', 'Closed'

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='match_orders', db_index=True)
    intent = models.OneToOneField(HireIntent, on_delete=models.CASCADE, related_name='order')
    publisher_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='published_orders',
        db_index=True,
    )
    candidate_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='candidate_orders',
        db_index=True,
    )
    status = models.CharField(
        max_length=40,
        choices=Status.choices,
        default=Status.AWAITING_PUBLISHER_DEPOSIT,
        db_index=True,
    )
    publisher_deposit_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    candidate_deposit_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    publisher_deposit_paid_at = models.DateTimeField(null=True, blank=True)
    candidate_deposit_paid_at = models.DateTimeField(null=True, blank=True)
    publisher_success_confirmed_at = models.DateTimeField(null=True, blank=True)
    candidate_success_confirmed_at = models.DateTimeField(null=True, blank=True)
    publisher_fail_confirmed_at = models.DateTimeField(null=True, blank=True)
    candidate_fail_confirmed_at = models.DateTimeField(null=True, blank=True)
    cooling_off_until = models.DateTimeField(null=True, blank=True, db_index=True)
    failure_finalized_at = models.DateTimeField(null=True, blank=True)
    contact_unlocked_at = models.DateTimeField(null=True, blank=True)
    report_window_open = models.BooleanField(default=False, db_index=True)
    fraud_confirmed = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'transactions_match_order'
        ordering = ['-created_at']


class WalletLedger(models.Model):
    class EntryType(models.TextChoices):
        PUBLISHER_DEPOSIT_LOCK = 'publisher_deposit_lock', 'Publisher deposit lock'
        CANDIDATE_DEPOSIT_LOCK = 'candidate_deposit_lock', 'Candidate deposit lock'
        PUBLISHER_DEPOSIT_REFUND = 'publisher_deposit_refund', 'Publisher deposit refund'
        CANDIDATE_DEPOSIT_REFUND = 'candidate_deposit_refund', 'Candidate deposit refund'
        CANDIDATE_DEPOSIT_BURN = 'candidate_deposit_burn', 'Candidate deposit burn'
        PLATFORM_INFO_FEE_INCOME = 'platform_info_fee_income', 'Platform info fee income'
        REPORT_BOUNTY_REWARD = 'report_bounty_reward', 'Report bounty reward'
        PLATFORM_PENALTY_INCOME = 'platform_penalty_income', 'Platform penalty income'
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
    unlock_reason = models.CharField(max_length=120, blank=True, default='')
    publisher_contact_phone = models.CharField(max_length=20, blank=True, default='')
    candidate_contact_phone = models.CharField(max_length=20, blank=True, default='')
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
