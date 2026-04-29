from decimal import Decimal

from django.conf import settings
from django.db import models

from posts.models import Post


class HireIntent(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', '待处理'
        SELECTED = 'selected', '已选中'
        REJECTED = 'rejected', '已拒绝'
        WITHDRAWN = 'withdrawn', '已撤回'
        FROZEN = 'frozen', '冻结中'
        CLOSED_DUE_TO_OTHER_SUCCESS = 'closed_due_to_other_success', '因其他订单成功而关闭'

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='hire_intents', db_index=True, verbose_name='帖子')
    candidate_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_hire_intents',
        db_index=True,
        verbose_name='接单方用户',
    )
    publisher_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_hire_intents',
        db_index=True,
        verbose_name='发布方用户',
    )
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.PENDING, db_index=True, verbose_name='状态')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'transactions_hire_intent'
        indexes = [
            models.Index(
                fields=['post', 'candidate_user', 'status'],
                name='hireintent_post_user_status',
            ),
        ]
        ordering = ['-created_at']
        verbose_name = '联系意向'
        verbose_name_plural = '联系意向'

    def __str__(self):
        return f'联系意向#{self.pk}'


class MatchOrder(models.Model):
    class Status(models.TextChoices):
        AWAITING_PUBLISHER_DEPOSIT = 'awaiting_publisher_deposit', '待发布方支付押金'
        AWAITING_CANDIDATE_DEPOSIT = 'awaiting_candidate_deposit', '待接单方支付押金'
        NEGOTIATING = 'negotiating', '协商中'
        PENDING_SUCCESS_CONFIRMATION = 'pending_success_confirmation', '待双方确认成功'
        PENDING_FAIL_CONFIRMATION = 'pending_fail_confirmation', '待双方确认失败'
        COOLING_OFF = 'cooling_off', '冷静期'
        COMPLETED = 'completed', '已完成'
        FAILED_REFUNDED = 'failed_refunded', '失败并退款'
        REPORTED = 'reported', '举报处理中'
        CLOSED = 'closed', '已关闭'

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='match_orders', db_index=True, verbose_name='帖子')
    intent = models.OneToOneField(HireIntent, on_delete=models.CASCADE, related_name='order', verbose_name='联系意向')
    publisher_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='published_orders',
        db_index=True,
        verbose_name='发布方用户',
    )
    candidate_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='candidate_orders',
        db_index=True,
        verbose_name='接单方用户',
    )
    status = models.CharField(
        max_length=40,
        choices=Status.choices,
        default=Status.AWAITING_PUBLISHER_DEPOSIT,
        db_index=True,
        verbose_name='订单状态',
    )
    publisher_deposit_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0, verbose_name='发布方押金')
    candidate_deposit_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0, verbose_name='接单方押金')
    publisher_deposit_paid_at = models.DateTimeField(null=True, blank=True, verbose_name='发布方押金支付时间')
    candidate_deposit_paid_at = models.DateTimeField(null=True, blank=True, verbose_name='接单方押金支付时间')
    publisher_success_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='发布方成功确认时间')
    candidate_success_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='接单方成功确认时间')
    publisher_fail_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='发布方失败确认时间')
    candidate_fail_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='接单方失败确认时间')
    cooling_off_until = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='冷静期截止时间')
    failure_finalized_at = models.DateTimeField(null=True, blank=True, verbose_name='失败结案时间')
    contact_unlocked_at = models.DateTimeField(null=True, blank=True, verbose_name='联系方式解锁时间')
    report_window_open = models.BooleanField(default=False, db_index=True, verbose_name='举报窗口开启')
    fraud_confirmed = models.BooleanField(default=False, db_index=True, verbose_name='是否确认违规')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'transactions_match_order'
        indexes = [
            models.Index(fields=['post', 'status'], name='matchord_post_status_idx'),
            models.Index(fields=['publisher_user', 'status'], name='matchord_pub_status_idx'),
            models.Index(fields=['candidate_user', 'status'], name='matchord_cand_status_idx'),
        ]
        ordering = ['-created_at']
        verbose_name = '订单'
        verbose_name_plural = '订单'

    def __str__(self):
        return f'订单#{self.pk}'


class WalletLedger(models.Model):
    class EntryType(models.TextChoices):
        PUBLISHER_DEPOSIT_LOCK = 'publisher_deposit_lock', '发布方押金锁定'
        CANDIDATE_DEPOSIT_LOCK = 'candidate_deposit_lock', '接单方押金锁定'
        PUBLISHER_DEPOSIT_REFUND = 'publisher_deposit_refund', '发布方押金退回'
        CANDIDATE_DEPOSIT_REFUND = 'candidate_deposit_refund', '接单方押金退回'
        CANDIDATE_DEPOSIT_BURN = 'candidate_deposit_burn', '接单方押金扣除'
        PLATFORM_INFO_FEE_INCOME = 'platform_info_fee_income', '平台信息费收入'
        REPORT_BOUNTY_REWARD = 'report_bounty_reward', '举报奖励'
        REFERRAL_REWARD = 'referral_reward', '推荐奖励'
        PLATFORM_PENALTY_INCOME = 'platform_penalty_income', '平台罚没收入'
        MANUAL_ADJUSTMENT = 'manual_adjustment', '人工调账'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wallet_ledgers',
        null=True,
        blank=True,
        verbose_name='用户',
    )
    order = models.ForeignKey(
        MatchOrder,
        on_delete=models.CASCADE,
        related_name='wallet_ledgers',
        null=True,
        blank=True,
        verbose_name='关联订单',
    )
    entry_type = models.CharField(max_length=40, choices=EntryType.choices, db_index=True, verbose_name='流水类型')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='金额')
    description = models.CharField(max_length=255, blank=True, default='', verbose_name='说明')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='附加数据')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'transactions_wallet_ledger'
        ordering = ['-created_at']
        verbose_name = '钱包流水'
        verbose_name_plural = '钱包流水'

    def __str__(self):
        return f'流水#{self.pk}'


class ReferralReward(models.Model):
    class Status(models.TextChoices):
        ISSUED = 'issued', '已发放'
        CANCELLED = 'cancelled', '已取消'

    inviter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='referral_rewards',
        db_index=True,
        verbose_name='邀请人',
    )
    invitee = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='referral_reward',
        verbose_name='被邀请人',
    )
    order = models.OneToOneField(
        MatchOrder,
        on_delete=models.CASCADE,
        related_name='referral_reward',
        verbose_name='关联订单',
    )
    info_fee_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='信息服务费')
    reward_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.30'), verbose_name='奖励比例')
    reward_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='奖励金额')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ISSUED, db_index=True, verbose_name='状态')
    issued_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='发放时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'transactions_referral_reward'
        ordering = ['-created_at']
        verbose_name = '推荐奖励'
        verbose_name_plural = '推荐奖励'

    def __str__(self):
        return f'推荐奖励#{self.pk}'


class ContactUnlock(models.Model):
    order = models.OneToOneField(MatchOrder, on_delete=models.CASCADE, related_name='contact_unlock', verbose_name='订单')
    unlock_reason = models.CharField(max_length=120, blank=True, default='', verbose_name='解锁原因')
    publisher_contact_phone = models.CharField(max_length=20, blank=True, default='', verbose_name='发布方联系方式')
    candidate_contact_phone = models.CharField(max_length=20, blank=True, default='', verbose_name='接单方联系方式')
    unlocked_at = models.DateTimeField(auto_now_add=True, verbose_name='解锁时间')

    class Meta:
        db_table = 'transactions_contact_unlock'
        verbose_name = '联系方式解锁记录'
        verbose_name_plural = '联系方式解锁记录'

    def __str__(self):
        return f'联系方式解锁#{self.pk}'


class VerifiedReview(models.Model):
    order = models.ForeignKey(MatchOrder, on_delete=models.CASCADE, related_name='reviews', verbose_name='订单')
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='written_reviews',
        verbose_name='评价人',
    )
    reviewee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_reviews',
        verbose_name='被评价人',
    )
    score = models.PositiveSmallIntegerField(verbose_name='评分')
    tags = models.JSONField(blank=True, default=list, verbose_name='标签')
    content = models.TextField(blank=True, default='', verbose_name='评价内容')
    is_verified = models.BooleanField(default=True, db_index=True, verbose_name='是否有效')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'transactions_verified_review'
        indexes = [
            models.Index(fields=['reviewee', 'is_verified'], name='verireview_user_valid_idx'),
        ]
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['order', 'reviewer'], name='uniq_review_per_order_reviewer'),
        ]
        verbose_name = '已验证评价'
        verbose_name_plural = '已验证评价'

    def __str__(self):
        return f'评价#{self.pk}'


class OrderReport(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', '待审核'
        CONFIRMED = 'confirmed', '举报成立'
        REJECTED = 'rejected', '已驳回'

    order = models.ForeignKey(MatchOrder, on_delete=models.CASCADE, related_name='reports', verbose_name='订单')
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submitted_reports',
        verbose_name='举报人',
    )
    reported_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reports_against_me',
        verbose_name='被举报人',
    )
    reason_type = models.CharField(max_length=50, verbose_name='举报类型')
    evidence_urls = models.JSONField(blank=True, default=list, verbose_name='证据链接')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True, verbose_name='处理状态')
    decision = models.TextField(blank=True, default='', verbose_name='处理意见')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='提交时间')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='处理时间')

    class Meta:
        db_table = 'transactions_order_report'
        indexes = [
            models.Index(fields=['reported_user', 'status'], name='ordreport_user_status_idx'),
        ]
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['order', 'reporter'], name='uniq_report_per_order_reporter'),
        ]
        verbose_name = '订单举报'
        verbose_name_plural = '订单举报'

    def __str__(self):
        return f'举报#{self.pk}'
