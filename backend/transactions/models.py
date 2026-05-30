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
    risk_score = models.IntegerField(default=0, db_index=True, verbose_name='风险分')
    risk_flags = models.JSONField(default=list, blank=True, verbose_name='风险标签')
    risk_level = models.CharField(max_length=20, default='normal', db_index=True, verbose_name='风险等级')
    manual_review_required = models.BooleanField(default=False, db_index=True, verbose_name='需要人工审核')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'transactions_match_order'
        indexes = [
            models.Index(fields=['post', 'status'], name='matchord_post_status_idx'),
            models.Index(fields=['publisher_user', 'status'], name='matchord_pub_status_idx'),
            models.Index(fields=['candidate_user', 'status'], name='matchord_cand_status_idx'),
            models.Index(fields=['publisher_user', '-created_at'], name='matchord_pub_created_idx'),
            models.Index(fields=['candidate_user', '-created_at'], name='matchord_cand_created_idx'),
            models.Index(fields=['post', '-created_at'], name='matchord_post_created_idx'),
            models.Index(fields=['created_at'], name='matchord_created_idx'),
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
        PENDING = 'pending', '待解冻'
        FROZEN = 'frozen', '冻结中'
        AVAILABLE = 'available', '可用'
        CANCELLED = 'cancelled', '已取消'
        PAID = 'paid', '已发放'
        REVERSED = 'reversed', '已冲正'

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
    reward_base_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='奖励计算基数')
    reward_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.30'), verbose_name='奖励比例')
    commission_rate = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.20'), verbose_name='固化奖励比例')
    reward_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='奖励金额')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True, verbose_name='状态')
    issued_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='发放时间')
    available_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='可用时间')
    settled_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='结算时间')
    cancelled_at = models.DateTimeField(null=True, blank=True, verbose_name='取消时间')
    reason = models.TextField(blank=True, default='', verbose_name='状态原因')
    risk_flags = models.JSONField(default=list, blank=True, verbose_name='风险标签')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'transactions_referral_reward'
        indexes = [
            models.Index(fields=['inviter'], name='refreward_inviter_idx'),
            models.Index(fields=['status', '-created_at'], name='refreward_status_created_idx'),
        ]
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


class RiskEvent(models.Model):
    class EventType(models.TextChoices):
        REGISTER = 'register', '注册'
        LOGIN = 'login', '登录'
        POST_CREATE = 'post_create', '发帖'
        POST_UPDATE = 'post_update', '更新帖子'
        HIRE_INTENT_CREATE = 'hire_intent_create', '接单意向'
        ORDER_SELECTED = 'order_selected', '选中候选人'
        PAY_PUBLISHER_DEPOSIT = 'pay_publisher_deposit', '发布方付押金'
        PAY_CANDIDATE_DEPOSIT = 'pay_candidate_deposit', '接单方付押金'
        CONFIRM_SUCCESS = 'confirm_success', '确认成功'
        CONFIRM_FAIL = 'confirm_fail', '确认失败'
        REPORT_CREATE = 'report_create', '举报'
        REFERRAL_REWARD_CREATED = 'referral_reward_created', '推荐奖励创建'
        REFERRAL_REWARD_RELEASED = 'referral_reward_released', '推荐奖励释放'
        REFERRAL_REWARD_CANCELLED = 'referral_reward_cancelled', '推荐奖励取消'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='risk_events',
        null=True,
        blank=True,
        db_index=True,
        verbose_name='用户',
    )
    order = models.ForeignKey(
        MatchOrder,
        on_delete=models.SET_NULL,
        related_name='risk_events',
        null=True,
        blank=True,
        verbose_name='订单',
    )
    event_type = models.CharField(max_length=40, choices=EventType.choices, db_index=True, verbose_name='事件类型')
    ip_hash = models.CharField(max_length=64, blank=True, default='', db_index=True, verbose_name='IP 哈希')
    device_hash = models.CharField(max_length=64, blank=True, default='', db_index=True, verbose_name='设备哈希')
    user_agent = models.CharField(max_length=255, blank=True, default='', verbose_name='User-Agent')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='附加数据')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='创建时间')

    class Meta:
        db_table = 'transactions_risk_event'
        indexes = [
            models.Index(fields=['event_type', '-created_at'], name='riskevent_type_created_idx'),
            models.Index(fields=['ip_hash', 'event_type', '-created_at'], name='riskevent_ip_type_idx'),
            models.Index(fields=['device_hash', 'event_type', '-created_at'], name='riskevent_dev_type_idx'),
        ]
        ordering = ['-created_at']
        verbose_name = '风控事件'
        verbose_name_plural = '风控事件'

    def __str__(self):
        return f'{self.event_type}#{self.pk}'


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


class OrderComplaint(models.Model):
    class ComplaintType(models.TextChoices):
        NO_SHOW = 'no_show', '爽约或迟到'
        SERVICE_QUALITY = 'service_quality', '服务质量'
        INACCURATE_INFO = 'inaccurate_info', '信息不准确'
        COMMUNICATION = 'communication', '沟通态度'
        PAYMENT_DEPOSIT = 'payment_deposit', '支付或押金'
        CONTACT_ISSUE = 'contact_issue', '联系问题'
        BYPASS_OR_FRAUD = 'bypass_or_fraud', '绕开平台或欺诈'
        SAFETY_PRIVACY = 'safety_privacy', '安全或隐私'
        PLATFORM_ISSUE = 'platform_issue', '平台问题'
        OTHER = 'other', '其他'

    class Status(models.TextChoices):
        PENDING = 'pending', '待处理'
        PROCESSING = 'processing', '处理中'
        RESOLVED = 'resolved', '已解决'
        REJECTED = 'rejected', '已驳回'

    order = models.ForeignKey(MatchOrder, on_delete=models.CASCADE, related_name='complaints', verbose_name='订单')
    submitter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submitted_order_complaints',
        verbose_name='提交人',
    )
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='order_complaints_against_me',
        null=True,
        blank=True,
        verbose_name='被投诉人',
    )
    complaint_type = models.CharField(max_length=40, choices=ComplaintType.choices, db_index=True, verbose_name='投诉类型')
    reason = models.TextField(verbose_name='投诉原因')
    evidence_urls = models.JSONField(blank=True, default=list, verbose_name='证据链接')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True, verbose_name='处理状态')
    admin_reply = models.TextField(blank=True, default='', verbose_name='处理回复')
    internal_note = models.TextField(blank=True, default='', verbose_name='内部备注')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'transactions_order_complaint'
        indexes = [
            models.Index(fields=['order', 'status'], name='ordcompl_order_status_idx'),
            models.Index(fields=['submitter', 'status'], name='ordcompl_sub_status_idx'),
            models.Index(fields=['target_user', 'status'], name='ordcompl_target_status_idx'),
        ]
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['order', 'submitter'], name='uniq_order_complaint_per_submitter'),
        ]
        verbose_name = '订单投诉'
        verbose_name_plural = '订单投诉'

    def __str__(self):
        return f'订单投诉#{self.pk}'
