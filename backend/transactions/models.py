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
        INTENT_SENT = 'intent_sent', '浏览者已发送意向'
        PUBLISHER_SELECTED = 'publisher_selected', '发布者已选择浏览者'
        VIEWER_CONFIRM_PENDING = 'viewer_confirm_pending', '待浏览者确认继续'
        PAYMENT_PENDING = 'payment_pending', '48小时付款期'
        PUBLISHER_DEPOSIT_PAID = 'publisher_deposit_paid', '发布者防欺诈保证金已付'
        VIEWER_DEPOSIT_PAID = 'viewer_deposit_paid', '浏览者防欺诈保证金已付'
        DEPOSITS_PAID = 'deposits_paid', '双方防欺诈保证金已付'
        INFO_FEE_PENDING = 'info_fee_pending', '待支付信息服务费'
        INFO_FEE_PAID = 'info_fee_paid', '信息服务费已付'
        CONTACT_RELEASED = 'contact_released', '联系方式已释放'
        PROTECTION_ACTIVE = 'protection_active', '72小时保障期中'
        COMPLAINT_OPENED = 'complaint_opened', '投诉已提交'
        COMPLAINT_UNDER_REVIEW = 'complaint_under_review', '投诉审核中'
        COMPLAINT_EXTENDED = 'complaint_extended', '投诉延期审核中'
        COMPLAINT_RESOLVED_VALID = 'complaint_resolved_valid', '投诉成立'
        COMPLAINT_RESOLVED_INVALID = 'complaint_resolved_invalid', '投诉不成立'
        COMPLAINT_RESOLVED_BOTH_FAULT = 'complaint_resolved_both_fault', '双方均违规'
        COMPLAINT_RESOLVED_UNABLE_TO_DETERMINE = 'complaint_resolved_unable_to_determine', '无法认定'
        CANCELLED_BEFORE_RELEASE = 'cancelled_before_release', '释放前取消'
        EXPIRED_BEFORE_PAYMENT = 'expired_before_payment', '付款超时取消'
        REFUNDING = 'refunding', '退款中'
        REFUNDED = 'refunded', '已退款'
        PARTIALLY_REFUNDED = 'partially_refunded', '部分退款'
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
        default=Status.VIEWER_CONFIRM_PENDING,
        db_index=True,
        verbose_name='订单状态',
    )
    publisher_deposit_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0, verbose_name='发布方押金')
    candidate_deposit_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0, verbose_name='接单方押金')
    info_fee_amount = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal('49.90'), verbose_name='信息服务费')
    publisher_deposit_amount_fen = models.PositiveIntegerField(default=0, verbose_name='发布方防欺诈保证金（分）')
    candidate_deposit_amount_fen = models.PositiveIntegerField(default=0, verbose_name='浏览方防欺诈保证金（分）')
    info_fee_amount_fen = models.PositiveIntegerField(default=4990, verbose_name='信息服务费（分）')
    publisher_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='发布者确认时间')
    viewer_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='浏览者确认继续时间')
    payment_deadline_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='付款截止时间')
    publisher_deposit_paid_at = models.DateTimeField(null=True, blank=True, verbose_name='发布方押金支付时间')
    candidate_deposit_paid_at = models.DateTimeField(null=True, blank=True, verbose_name='接单方押金支付时间')
    info_fee_paid_at = models.DateTimeField(null=True, blank=True, verbose_name='信息服务费支付时间')
    publisher_success_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='发布方成功确认时间')
    candidate_success_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='接单方成功确认时间')
    publisher_fail_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='发布方失败确认时间')
    candidate_fail_confirmed_at = models.DateTimeField(null=True, blank=True, verbose_name='接单方失败确认时间')
    cooling_off_until = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='冷静期截止时间')
    failure_finalized_at = models.DateTimeField(null=True, blank=True, verbose_name='失败结案时间')
    contact_unlocked_at = models.DateTimeField(null=True, blank=True, verbose_name='联系方式解锁时间')
    protection_started_at = models.DateTimeField(null=True, blank=True, verbose_name='保障期开始时间')
    protection_deadline_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='保障期截止时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')
    cancelled_at = models.DateTimeField(null=True, blank=True, verbose_name='取消时间')
    cancel_reason = models.CharField(max_length=255, blank=True, default='', verbose_name='取消原因')
    has_complaint = models.BooleanField(default=False, db_index=True, verbose_name='是否有投诉')
    complaint_freeze_at = models.DateTimeField(null=True, blank=True, verbose_name='投诉冻结时间')
    report_window_open = models.BooleanField(default=False, db_index=True, verbose_name='举报窗口开启')
    fraud_confirmed = models.BooleanField(default=False, db_index=True, verbose_name='是否确认违规')
    risk_score = models.IntegerField(default=0, db_index=True, verbose_name='风险分')
    risk_flags = models.JSONField(default=list, blank=True, verbose_name='风险标签')
    risk_level = models.CharField(max_length=20, default='normal', db_index=True, verbose_name='风险等级')
    manual_review_required = models.BooleanField(default=False, db_index=True, verbose_name='需要人工审核')
    publisher_result_feedback = models.CharField(max_length=20, blank=True, default='', db_index=True, verbose_name='发布方结果反馈')
    candidate_result_feedback = models.CharField(max_length=20, blank=True, default='', db_index=True, verbose_name='浏览方结果反馈')
    publisher_result_feedback_at = models.DateTimeField(null=True, blank=True, verbose_name='发布方结果反馈时间')
    candidate_result_feedback_at = models.DateTimeField(null=True, blank=True, verbose_name='浏览方结果反馈时间')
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

    def save(self, *args, **kwargs):
        self.publisher_deposit_amount_fen, self.publisher_deposit_amount = _sync_amount_pair(
            self.publisher_deposit_amount_fen,
            self.publisher_deposit_amount,
        )
        self.candidate_deposit_amount_fen, self.candidate_deposit_amount = _sync_amount_pair(
            self.candidate_deposit_amount_fen,
            self.candidate_deposit_amount,
        )
        self.info_fee_amount_fen, self.info_fee_amount = _sync_amount_pair(
            self.info_fee_amount_fen,
            self.info_fee_amount,
        )
        super().save(*args, **kwargs)


def _sync_amount_pair(fen_value, yuan_value):
    fen_int = int(fen_value or 0)
    yuan_decimal = Decimal(str(yuan_value or 0)).quantize(Decimal('0.01'))
    if fen_int > 0 and yuan_decimal <= Decimal('0'):
        yuan_decimal = (Decimal(fen_int) / Decimal('100')).quantize(Decimal('0.01'))
    else:
        fen_int = int((yuan_decimal * Decimal('100')).quantize(Decimal('1')))
    return fen_int, yuan_decimal


class OrderStatusLog(models.Model):
    class ActorType(models.TextChoices):
        USER = 'user', '用户'
        SYSTEM = 'system', '系统'
        ADMIN = 'admin', '管理员'

    order = models.ForeignKey(
        MatchOrder,
        on_delete=models.CASCADE,
        related_name='status_logs',
        db_index=True,
        verbose_name='订单',
    )
    from_status = models.CharField(max_length=40, blank=True, default='', db_index=True, verbose_name='原状态')
    to_status = models.CharField(max_length=40, db_index=True, verbose_name='新状态')
    actor_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='order_status_logs',
        null=True,
        blank=True,
        verbose_name='操作人',
    )
    actor_type = models.CharField(max_length=20, choices=ActorType.choices, default=ActorType.SYSTEM, verbose_name='操作人类型')
    reason = models.CharField(max_length=255, blank=True, default='', verbose_name='变更原因')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='附加数据')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='创建时间')

    class Meta:
        db_table = 'transactions_order_status_log'
        indexes = [
            models.Index(fields=['order', '-created_at'], name='ordstatuslog_order_created_idx'),
            models.Index(fields=['to_status', '-created_at'], name='ordstatuslog_to_created_idx'),
        ]
        ordering = ['-created_at']
        verbose_name = '订单状态日志'
        verbose_name_plural = '订单状态日志'

    def __str__(self):
        return f'状态日志#{self.pk}:{self.from_status}->{self.to_status}'


class AgreementConsentRecord(models.Model):
    class AgreementType(models.TextChoices):
        ANTI_FRAUD_DEPOSIT = 'anti_fraud_deposit_agreement', '防欺诈保证金协议'
        INFO_FEE = 'info_fee_agreement', '信息服务费协议'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='agreement_consents',
        db_index=True,
        verbose_name='用户',
    )
    order = models.ForeignKey(
        MatchOrder,
        on_delete=models.CASCADE,
        related_name='agreement_consents',
        db_index=True,
        verbose_name='订单',
    )
    agreement_type = models.CharField(max_length=64, choices=AgreementType.choices, db_index=True, verbose_name='协议类型')
    agreement_version = models.CharField(max_length=20, db_index=True, verbose_name='协议版本')
    agreed_at = models.DateTimeField(db_index=True, verbose_name='同意时间')
    ip_address = models.CharField(max_length=64, blank=True, default='', verbose_name='IP地址')
    user_agent = models.CharField(max_length=255, blank=True, default='', verbose_name='User-Agent')
    scene = models.CharField(max_length=64, blank=True, default='', verbose_name='场景')
    must_scroll_to_bottom = models.BooleanField(default=True, verbose_name='是否要求滚动到底')
    scrolled_to_bottom_at = models.DateTimeField(null=True, blank=True, verbose_name='滚动到底时间')
    checked_agreement_at = models.DateTimeField(null=True, blank=True, verbose_name='勾选时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'transactions_agreement_consent_record'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['order', 'user', 'agreement_type'], name='agrcon_order_user_type_idx'),
            models.Index(fields=['agreement_type', '-agreed_at'], name='agreeconsent_type_agreed_idx'),
        ]
        verbose_name = '协议同意记录'
        verbose_name_plural = '协议同意记录'

    def __str__(self):
        return f'协议同意#{self.pk}:{self.agreement_type}:{self.agreement_version}'


class ViolationDecisionNotice(models.Model):
    class NoticeType(models.TextChoices):
        REPORT_DECISION = 'report_decision', '举报处理决定书'
        COMPLAINT_DECISION = 'complaint_decision', '投诉处理决定书'

    class Status(models.TextChoices):
        PENDING = 'pending', '待发送'
        SENT = 'sent', '已发送'
        FAILED = 'failed', '发送失败'

    order = models.ForeignKey(
        MatchOrder,
        on_delete=models.CASCADE,
        related_name='decision_notices',
        db_index=True,
        verbose_name='订单',
    )
    report = models.ForeignKey(
        'OrderReport',
        on_delete=models.SET_NULL,
        related_name='decision_notices',
        null=True,
        blank=True,
        verbose_name='关联举报',
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_decision_notices',
        db_index=True,
        verbose_name='接收人',
    )
    notice_type = models.CharField(max_length=40, choices=NoticeType.choices, db_index=True, verbose_name='决定书类型')
    document_no = models.CharField(max_length=40, db_index=True, verbose_name='决定书编号')
    title = models.CharField(max_length=120, verbose_name='标题')
    content = models.TextField(verbose_name='正文')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True, verbose_name='发送状态')
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='发送时间')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='附加数据')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'transactions_violation_decision_notice'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['order', '-created_at'], name='decnotice_order_created_idx'),
            models.Index(fields=['recipient', 'status'], name='decnotice_rec_status_idx'),
            models.Index(fields=['document_no'], name='decnotice_doc_no_idx'),
        ]
        verbose_name = '违规处理决定书派发记录'
        verbose_name_plural = '违规处理决定书派发记录'

    def __str__(self):
        return f'决定书派发#{self.pk}:{self.document_no}:{self.status}'


class WalletLedger(models.Model):
    class EntryType(models.TextChoices):
        PUBLISHER_DEPOSIT_LOCK = 'publisher_deposit_lock', '发布方押金锁定'
        CANDIDATE_DEPOSIT_LOCK = 'candidate_deposit_lock', '接单方押金锁定'
        PUBLISHER_DEPOSIT_REFUND = 'publisher_deposit_refund', '发布方押金退回'
        CANDIDATE_DEPOSIT_REFUND = 'candidate_deposit_refund', '接单方押金退回'
        CANDIDATE_DEPOSIT_BURN = 'candidate_deposit_burn', '接单方押金扣除'
        INFO_FEE_PAID = 'info_fee_paid', '信息服务费支付'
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
        PAY_INFO_FEE = 'pay_info_fee', '支付信息服务费'
        CONFIRM_SUCCESS = 'confirm_success', '确认成功'
        CONFIRM_FAIL = 'confirm_fail', '确认失败'
        REPORT_CREATE = 'report_create', '举报'
        REFUND_SYNC_EXCEPTION = 'refund_sync_exception', '退款同步异常'
        REFERRAL_REWARD_CREATED = 'referral_reward_created', '推荐奖励创建'
        REFERRAL_REWARD_RELEASED = 'referral_reward_released', '推荐奖励释放'
        REFERRAL_REWARD_CANCELLED = 'referral_reward_cancelled', '推荐奖励取消'
        COMPLAINT_VALIDATED = 'complaint_validated', '投诉成立'
        COMPLAINT_APPEAL_SUBMITTED = 'complaint_appeal_submitted', '投诉申诉提交'
        COMPLAINT_APPEAL_RESOLVED = 'complaint_appeal_resolved', '投诉申诉结论'
        CONTACT_EXCHANGED_BEFORE_PAY_CONFIRMED = 'contact_exchanged_before_pay_confirmed', '付款前交换联系方式成立'
        ACCOUNT_RESTRICTION_APPLIED = 'account_restriction_applied', '账号限制执行'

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
        CONTACT_INVALID = 'contact_invalid', '联系方式无效'
        NOT_SAME_PERSON = 'not_same_person', '非本人联系'
        NO_RESPONSE_72H = 'no_response_72h', '72小时内完全不回复'
        IDENTITY_FAKE = 'identity_fake', '身份明显不符/虚假'
        DEMAND_FAKE = 'demand_fake', '需求或服务信息严重不实'
        OFF_PLATFORM_TRANSFER = 'off_platform_transfer', '诱导私下转账'
        HARASS_THREAT = 'harass_threat', '骚扰威胁'
        CONTACT_EXCHANGED_BEFORE_PAY = 'contact_exchanged_before_pay', '付款前交换联系方式'
        OTHER_SERIOUS = 'other_serious', '其他严重违规'

    class Status(models.TextChoices):
        OPENED = 'opened', '已创建'
        WAITING_RESPONDENT = 'waiting_respondent', '待被投诉方回应'
        UNDER_REVIEW = 'under_review', '审核中'
        RESOLVED_VALID = 'resolved_valid', '投诉成立'
        RESOLVED_INVALID = 'resolved_invalid', '投诉不成立'
        RESOLVED_BOTH_FAULT = 'resolved_both_fault', '双方均违规'
        RESOLVED_UNABLE_TO_DETERMINE = 'resolved_unable_to_determine', '无法认定'

    class AppealStatus(models.TextChoices):
        NONE = 'none', '无申诉'
        PENDING = 'pending', '申诉待复核'
        RESOLVED_UPHELD = 'resolved_upheld', '申诉驳回'
        RESOLVED_REVERSED = 'resolved_reversed', '申诉改判'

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
    status = models.CharField(max_length=32, choices=Status.choices, default=Status.OPENED, db_index=True, verbose_name='处理状态')
    respondent_reply = models.TextField(blank=True, default='', verbose_name='被投诉方回应')
    respondent_replied_at = models.DateTimeField(null=True, blank=True, verbose_name='被投诉方回应时间')
    respondent_deadline_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='被投诉方回应截止时间')
    review_started_at = models.DateTimeField(null=True, blank=True, verbose_name='审核开始时间')
    review_deadline_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='审核截止时间')
    review_extended_once = models.BooleanField(default=False, verbose_name='是否已延期一次')
    review_extended_until = models.DateTimeField(null=True, blank=True, verbose_name='延期截止时间')
    resolution = models.CharField(max_length=64, blank=True, default='', verbose_name='处理结论')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='结案时间')
    admin_reply = models.TextField(blank=True, default='', verbose_name='处理回复')
    appeal_status = models.CharField(max_length=24, choices=AppealStatus.choices, default=AppealStatus.NONE, db_index=True, verbose_name='申诉状态')
    appeal_count = models.PositiveSmallIntegerField(default=0, verbose_name='申诉次数')
    appeal_reason = models.TextField(blank=True, default='', verbose_name='申诉说明')
    appeal_evidence_urls = models.JSONField(blank=True, default=list, verbose_name='申诉新增证据')
    appeal_submitted_at = models.DateTimeField(null=True, blank=True, verbose_name='申诉提交时间')
    appeal_admin_reply = models.TextField(blank=True, default='', verbose_name='申诉处理回复')
    appeal_resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='申诉处理时间')
    penalty_finalized_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='资金/处罚最终执行时间')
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


class AccountRestriction(models.Model):
    class RestrictionType(models.TextChoices):
        WARNING = 'warning', '警告'
        CONTACT_LIMIT = 'contact_limit', '限制联系'
        PUBLISH_LIMIT = 'publish_limit', '限制发布'
        EXPOSURE_DOWNGRADE = 'exposure_downgrade', '降曝光'
        SUSPENDED = 'suspended', '暂停'
        BANNED = 'banned', '封禁'

    class SourceType(models.TextChoices):
        COMPLAINT = 'complaint', '投诉'
        REPORT = 'report', '举报'
        MANUAL = 'manual', '人工'
        SYSTEM = 'system', '系统'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='account_restrictions',
        verbose_name='用户',
    )
    order = models.ForeignKey(
        MatchOrder,
        on_delete=models.SET_NULL,
        related_name='account_restrictions',
        null=True,
        blank=True,
        verbose_name='关联订单',
    )
    complaint = models.ForeignKey(
        OrderComplaint,
        on_delete=models.SET_NULL,
        related_name='account_restrictions',
        null=True,
        blank=True,
        verbose_name='关联投诉',
    )
    restriction_type = models.CharField(max_length=32, choices=RestrictionType.choices, db_index=True, verbose_name='限制类型')
    source_type = models.CharField(max_length=20, choices=SourceType.choices, default=SourceType.SYSTEM, db_index=True, verbose_name='来源类型')
    reason = models.CharField(max_length=255, blank=True, default='', verbose_name='原因')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='附加信息')
    active = models.BooleanField(default=True, db_index=True, verbose_name='是否生效')
    starts_at = models.DateTimeField(auto_now_add=True, verbose_name='生效时间')
    ends_at = models.DateTimeField(null=True, blank=True, verbose_name='失效时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'transactions_account_restriction'
        indexes = [
            models.Index(fields=['user', 'active'], name='acctrestr_user_active_idx'),
            models.Index(fields=['restriction_type', 'active'], name='acctrestr_type_active_idx'),
        ]
        ordering = ['-created_at']
        verbose_name = '账号限制记录'
        verbose_name_plural = '账号限制记录'

    def __str__(self):
        return f'账号限制#{self.pk}'
