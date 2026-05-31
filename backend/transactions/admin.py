from django import forms
from django.contrib import admin, messages
from django.contrib.admin.helpers import ActionForm
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from users.admin_audit import create_admin_audit_log
from users.models import AdminAuditLog

from .models import AgreementConsentRecord, ContactUnlock, HireIntent, MatchOrder, OrderComplaint, OrderReport, OrderStatusLog, ReferralReward, RiskEvent, VerifiedReview, ViolationDecisionNotice, WalletLedger
from .services import cancel_pending_referral_rewards_for_order, evaluate_order_risk, release_pending_referral_reward, resolve_report


class ReviewActionForm(ActionForm):
    action_note = forms.CharField(required=False, label='处理备注')


class ReadOnlyAdminMixin:
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        fields = [field.name for field in self.model._meta.fields]
        extra = list(getattr(self, 'readonly_fields', ()))
        many_to_many = [field.name for field in self.model._meta.many_to_many]
        return tuple(fields + many_to_many + extra)


@admin.register(HireIntent)
class HireIntentAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ('id', 'post', 'candidate_user', 'publisher_user', 'status', 'created_at')
    list_filter = ('status',)
    raw_id_fields = ('post', 'candidate_user', 'publisher_user')
    list_per_page = 20


@admin.register(MatchOrder)
class MatchOrderAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = (
        'id',
        'post_link',
        'publisher_link',
        'candidate_link',
        'status',
        'publisher_deposit_amount',
        'candidate_deposit_amount',
        'contact_unlocked_at',
        'cooling_off_until',
        'fraud_confirmed',
        'risk_score',
        'risk_level',
        'manual_review_required',
    )
    list_filter = ('status', 'fraud_confirmed', 'report_window_open', 'risk_level', 'manual_review_required')
    actions = ['mark_high_risk', 'mark_manual_review_required', 'mark_order_fraud', 'recalculate_risk']
    raw_id_fields = ('post', 'intent', 'publisher_user', 'candidate_user')
    search_fields = (
        '=id',
        'post__subject',
        'publisher_user__phone',
        'publisher_user__nickname',
        'publisher_user__wechat_openid',
        'candidate_user__phone',
        'candidate_user__nickname',
        'candidate_user__wechat_openid',
    )
    readonly_fields = (
        'post_link',
        'publisher_link',
        'candidate_link',
        'related_contact_unlock',
        'related_reports',
        'related_reviews',
        'related_ledgers',
        'related_payments',
        'related_refunds',
    )
    fields = (
        'post_link',
        'publisher_link',
        'candidate_link',
        'status',
        'publisher_deposit_amount',
        'candidate_deposit_amount',
        'publisher_deposit_paid_at',
        'candidate_deposit_paid_at',
        'publisher_success_confirmed_at',
        'candidate_success_confirmed_at',
        'publisher_fail_confirmed_at',
        'candidate_fail_confirmed_at',
        'cooling_off_until',
        'failure_finalized_at',
        'contact_unlocked_at',
        'report_window_open',
        'fraud_confirmed',
        'risk_score',
        'risk_level',
        'risk_flags',
        'manual_review_required',
        'created_at',
        'updated_at',
        'related_contact_unlock',
        'related_reports',
        'related_reviews',
        'related_ledgers',
        'related_payments',
        'related_refunds',
    )
    list_per_page = 20

    @admin.display(description='帖子')
    def post_link(self, obj):
        return format_html('<a href="{}">{}</a>', reverse('admin:posts_post_change', args=[obj.post_id]), obj.post)

    @admin.display(description='发布方')
    def publisher_link(self, obj):
        return format_html('<a href="{}">{}</a>', reverse('admin:users_customuser_change', args=[obj.publisher_user_id]), obj.publisher_user)

    @admin.display(description='接单方')
    def candidate_link(self, obj):
        return format_html('<a href="{}">{}</a>', reverse('admin:users_customuser_change', args=[obj.candidate_user_id]), obj.candidate_user)

    @admin.display(description='联系方式解锁')
    def related_contact_unlock(self, obj):
        unlock = getattr(obj, 'contact_unlock', None)
        if not unlock:
            return '未解锁'
        url = reverse('admin:transactions_contactunlock_change', args=[unlock.id])
        return format_html('<a href="{}">查看解锁记录</a>', url)

    @admin.display(description='关联举报')
    def related_reports(self, obj):
        reports = obj.reports.all()
        if not reports:
            return '无'
        links = [
            format_html('<a href="{}">举报 #{}</a>', reverse('admin:transactions_orderreport_change', args=[report.id]), report.id)
            for report in reports
        ]
        return format_html('<br>'.join(str(link) for link in links))

    @admin.display(description='关联评价')
    def related_reviews(self, obj):
        reviews = obj.reviews.all()
        if not reviews:
            return '无'
        links = [
            format_html('<a href="{}">评价 #{}</a>', reverse('admin:transactions_verifiedreview_change', args=[review.id]), review.id)
            for review in reviews
        ]
        return format_html('<br>'.join(str(link) for link in links))

    @admin.display(description='关联流水')
    def related_ledgers(self, obj):
        ledgers = obj.wallet_ledgers.all()
        if not ledgers:
            return '无'
        links = [
            format_html('<a href="{}">流水 #{}</a>', reverse('admin:transactions_walletledger_change', args=[ledger.id]), ledger.id)
            for ledger in ledgers
        ]
        return format_html('<br>'.join(str(link) for link in links))

    @admin.action(description='标记为需要人工审核')
    def mark_manual_review_required(self, request, queryset):
        count = queryset.update(manual_review_required=True, risk_level='high')
        for order in queryset:
            create_admin_audit_log(actor=request.user, obj=order, action_type='mark_order_manual_review', note='后台标记订单需要人工审核')
        self.message_user(request, f'已标记 {count} 个订单需要人工审核。', level=messages.SUCCESS)

    @admin.action(description='标记为高风险')
    def mark_high_risk(self, request, queryset):
        count = queryset.update(risk_level='high', manual_review_required=True)
        for order in queryset:
            create_admin_audit_log(actor=request.user, obj=order, action_type='mark_order_high_risk', note='后台标记为高风险')
        self.message_user(request, f'已标记 {count} 个订单为高风险。', level=messages.SUCCESS)

    @admin.action(description='标记订单欺诈并取消待解冻奖励')
    def mark_order_fraud(self, request, queryset):
        count = 0
        for order in queryset:
            order.fraud_confirmed = True
            order.manual_review_required = True
            order.risk_level = 'high'
            order.save(update_fields=['fraud_confirmed', 'manual_review_required', 'risk_level', 'updated_at'])
            cancel_pending_referral_rewards_for_order(order, reason='admin_marked_fraud')
            create_admin_audit_log(actor=request.user, obj=order, action_type='mark_order_fraud', note='后台标记订单欺诈')
            count += 1
        self.message_user(request, f'已标记 {count} 个订单为欺诈。', level=messages.SUCCESS)

    @admin.action(description='重新计算订单风险')
    def recalculate_risk(self, request, queryset):
        count = 0
        for order in queryset:
            evaluate_order_risk(order, event='admin_recalculate')
            create_admin_audit_log(actor=request.user, obj=order, action_type='recalculate_order_risk', note='后台重新计算风险')
            count += 1
        self.message_user(request, f'已重新计算 {count} 个订单风险。', level=messages.SUCCESS)

    @admin.display(description='支付单')
    def related_payments(self, obj):
        payments = obj.payment_orders.all()
        if not payments:
            return '无'
        links = [
            format_html('<a href="{}">支付单 #{}</a>', reverse('admin:payments_paymentorder_change', args=[payment.id]), payment.id)
            for payment in payments
        ]
        return format_html('<br>'.join(str(link) for link in links))

    @admin.display(description='退款单')
    def related_refunds(self, obj):
        refunds = []
        for payment in obj.payment_orders.all():
            refunds.extend(payment.refund_orders.all())
        if not refunds:
            return '无'
        links = [
            format_html('<a href="{}">退款单 #{}</a>', reverse('admin:payments_refundorder_change', args=[refund.id]), refund.id)
            for refund in refunds
        ]
        return format_html('<br>'.join(str(link) for link in links))


@admin.register(WalletLedger)
class WalletLedgerAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ('id', 'user_link', 'order_link', 'entry_type', 'amount', 'created_at')
    list_filter = ('entry_type',)
    raw_id_fields = ('user', 'order')
    search_fields = ('user__phone', 'user__nickname', 'user__wechat_openid', '=order__id', 'description')
    readonly_fields = ('user_link', 'order_link')
    fields = ('user_link', 'order_link', 'entry_type', 'amount', 'description', 'metadata', 'created_at')
    list_per_page = 20

    @admin.display(description='用户')
    def user_link(self, obj):
        if not obj.user_id:
            return '平台'
        return format_html('<a href="{}">{}</a>', reverse('admin:users_customuser_change', args=[obj.user_id]), obj.user)

    @admin.display(description='订单')
    def order_link(self, obj):
        if not obj.order_id:
            return '无'
        return format_html('<a href="{}">订单 #{}</a>', reverse('admin:transactions_matchorder_change', args=[obj.order_id]), obj.order_id)


@admin.register(ReferralReward)
class ReferralRewardAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    action_form = ReviewActionForm
    actions = ['release_rewards', 'mark_rewards_frozen', 'mark_rewards_available', 'mark_rewards_paid', 'cancel_referral_reward']
    list_display = ('id', 'inviter', 'invitee', 'order', 'info_fee_amount', 'commission_rate', 'reward_amount', 'status', 'available_at', 'settled_at', 'issued_at', 'cancelled_at')
    list_filter = ('status',)
    raw_id_fields = ('inviter', 'invitee', 'order')
    readonly_fields = ('inviter', 'invitee', 'order', 'info_fee_amount', 'reward_base_amount', 'reward_rate', 'commission_rate', 'reward_amount', 'created_at', 'updated_at')
    search_fields = (
        'inviter__phone',
        'inviter__nickname',
        'inviter__wechat_openid',
        'invitee__phone',
        'invitee__nickname',
        'invitee__wechat_openid',
        '=order__id',
    )
    list_per_page = 20

    def _action_note(self, request):
        return (request.POST.get('action_note') or '').strip()

    @admin.action(description='释放待解冻推荐奖励')
    def release_rewards(self, request, queryset):
        count = 0
        for reward in queryset.filter(status__in=[ReferralReward.Status.PENDING, ReferralReward.Status.FROZEN]):
            if release_pending_referral_reward(reward):
                create_admin_audit_log(actor=request.user, obj=reward, action_type='release_referral_reward', note='后台释放推荐奖励')
                count += 1
        self.message_user(request, f'已释放 {count} 条推荐奖励。', level=messages.SUCCESS)

    def _manual_status_update(self, request, queryset, *, target_status, action_type):
        note = self._action_note(request)
        if not note:
            self.message_user(request, '修改奖励状态前请填写处理备注。', level=messages.ERROR)
            return
        now = timezone.now()
        count = 0
        for reward in queryset:
            reward.status = target_status
            reward.reason = note
            update_fields = ['status', 'reason', 'updated_at']
            if target_status == ReferralReward.Status.AVAILABLE:
                reward.settled_at = reward.settled_at or now
                update_fields.append('settled_at')
            elif target_status == ReferralReward.Status.PAID:
                reward.issued_at = reward.issued_at or now
                reward.settled_at = reward.settled_at or now
                update_fields.extend(['issued_at', 'settled_at'])
            elif target_status == ReferralReward.Status.CANCELLED:
                reward.cancelled_at = reward.cancelled_at or now
                reward.risk_flags = sorted(set(list(reward.risk_flags or []) + ['admin_cancelled']))
                update_fields.extend(['cancelled_at', 'risk_flags'])
            reward.save(update_fields=list(dict.fromkeys(update_fields)))
            create_admin_audit_log(actor=request.user, obj=reward, action_type=action_type, note=note)
            count += 1
        self.message_user(request, f'已更新 {count} 条推荐奖励。', level=messages.SUCCESS)

    @admin.action(description='标记为冻结')
    def mark_rewards_frozen(self, request, queryset):
        self._manual_status_update(request, queryset, target_status=ReferralReward.Status.FROZEN, action_type='mark_referral_reward_frozen')

    @admin.action(description='标记为可用')
    def mark_rewards_available(self, request, queryset):
        self._manual_status_update(request, queryset, target_status=ReferralReward.Status.AVAILABLE, action_type='mark_referral_reward_available')

    @admin.action(description='标记为已发放')
    def mark_rewards_paid(self, request, queryset):
        self._manual_status_update(request, queryset, target_status=ReferralReward.Status.PAID, action_type='mark_referral_reward_paid')

    def cancel_referral_reward(self, request, queryset):
        count = 0
        for reward in queryset.filter(status__in=[ReferralReward.Status.PENDING, ReferralReward.Status.FROZEN]):
            reward.status = ReferralReward.Status.CANCELLED
            reward.cancelled_at = timezone.now()
            reward.risk_flags = sorted(set(list(reward.risk_flags or []) + ['admin_cancelled']))
            reward.reason = self._action_note(request) or 'admin_cancelled'
            reward.save(update_fields=['status', 'cancelled_at', 'risk_flags', 'reason', 'updated_at'])
            create_admin_audit_log(actor=request.user, obj=reward, action_type='cancel_referral_reward', note=reward.reason)
            count += 1
        self.message_user(request, f'已取消 {count} 条推荐奖励。', level=messages.SUCCESS)


@admin.register(RiskEvent)
class RiskEventAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ('id', 'event_type', 'user', 'order', 'ip_hash', 'device_hash', 'created_at')
    list_filter = ('event_type',)
    raw_id_fields = ('user', 'order')
    search_fields = ('ip_hash', 'device_hash', 'user__phone', 'user__nickname')
    list_per_page = 30


@admin.register(ContactUnlock)
class ContactUnlockAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ('id', 'order', 'publisher_contact_phone', 'candidate_contact_phone', 'unlocked_at')
    raw_id_fields = ('order',)
    list_per_page = 20


@admin.register(VerifiedReview)
class VerifiedReviewAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ('id', 'order', 'reviewer', 'reviewee', 'score', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'score')
    raw_id_fields = ('order', 'reviewer', 'reviewee')
    list_per_page = 20


@admin.register(OrderReport)
class OrderReportAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    action_form = ReviewActionForm
    actions = ['approve_reports', 'reject_reports']
    list_display = (
        'id',
        'order_link',
        'reporter_link',
        'reported_user_link',
        'reason_type',
        'status',
        'created_at',
        'resolved_at',
    )
    list_filter = ('status', 'reason_type')
    raw_id_fields = ('order', 'reporter', 'reported_user')
    search_fields = (
        '=order__id',
        'reporter__phone',
        'reporter__nickname',
        'reporter__wechat_openid',
        'reported_user__phone',
        'reported_user__nickname',
        'reported_user__wechat_openid',
        'reason_type',
        'decision',
    )
    readonly_fields = (
        'order_link',
        'reporter_link',
        'reported_user_link',
        'evidence_link_list',
        'order_snapshot',
        'audit_trail',
    )
    fields = (
        'order_link',
        'reporter_link',
        'reported_user_link',
        'reason_type',
        'evidence_link_list',
        'status',
        'decision',
        'created_at',
        'resolved_at',
        'order_snapshot',
        'audit_trail',
    )
    list_per_page = 20

    @admin.display(description='订单')
    def order_link(self, obj):
        return format_html('<a href="{}">订单 #{}</a>', reverse('admin:transactions_matchorder_change', args=[obj.order_id]), obj.order_id)

    @admin.display(description='举报人')
    def reporter_link(self, obj):
        return format_html('<a href="{}">{}</a>', reverse('admin:users_customuser_change', args=[obj.reporter_id]), obj.reporter)

    @admin.display(description='被举报人')
    def reported_user_link(self, obj):
        return format_html('<a href="{}">{}</a>', reverse('admin:users_customuser_change', args=[obj.reported_user_id]), obj.reported_user)

    @admin.display(description='证据链接')
    def evidence_link_list(self, obj):
        if not obj.evidence_urls:
            return '无'
        return format_html('<br>'.join(f'<a href="{url}" target="_blank">{url}</a>' for url in obj.evidence_urls))

    @admin.display(description='订单快照')
    def order_snapshot(self, obj):
        order = obj.order
        parts = [
            f'状态：{order.get_status_display()}',
            f'发布方押金：{order.publisher_deposit_amount}',
            f'接单方押金：{order.candidate_deposit_amount}',
            f'发布方已支付：{"是" if order.publisher_deposit_paid_at else "否"}',
            f'接单方已支付：{"是" if order.candidate_deposit_paid_at else "否"}',
            f'联系方式已解锁：{"是" if order.contact_unlocked_at else "否"}',
        ]
        return format_html('<br>'.join(parts))

    @admin.display(description='后台处理记录')
    def audit_trail(self, obj):
        logs = AdminAuditLog.objects.filter(
            content_type__app_label='transactions',
            content_type__model='orderreport',
            object_id=obj.pk,
        )[:5]
        if not logs:
            return '暂无处理记录'
        lines = []
        for log in logs:
            actor = log.actor.nickname if log.actor else '系统'
            lines.append(f'{log.created_at:%Y-%m-%d %H:%M} | {actor} | {log.action_type} | {log.note or "无备注"}')
        return format_html('<br>'.join(lines))

    def _action_note(self, request):
        return (request.POST.get('action_note') or '').strip()

    @admin.action(description='审核通过举报')
    def approve_reports(self, request, queryset):
        note = self._action_note(request)
        count = 0
        for report in queryset.filter(status=OrderReport.Status.PENDING):
            resolve_report(report=report, actor=request.user, approved=True, decision=note or '后台审核通过举报')
            create_admin_audit_log(actor=request.user, obj=report, action_type='approve_report', note=note)
            count += 1
        self.message_user(request, f'已通过 {count} 条举报。', level=messages.SUCCESS)

    @admin.action(description='驳回举报')
    def reject_reports(self, request, queryset):
        note = self._action_note(request)
        if not note:
            self.message_user(request, '驳回举报时必须填写处理备注。', level=messages.ERROR)
            return
        count = 0
        for report in queryset.filter(status=OrderReport.Status.PENDING):
            resolve_report(report=report, actor=request.user, approved=False, decision=note)
            create_admin_audit_log(actor=request.user, obj=report, action_type='reject_report', note=note)
            count += 1
        self.message_user(request, f'已驳回 {count} 条举报。', level=messages.SUCCESS)


@admin.register(OrderComplaint)
class OrderComplaintAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = (
        'id',
        'order',
        'submitter',
        'target_user',
        'complaint_type',
        'status',
        'created_at',
        'updated_at',
    )
    list_filter = ('status', 'complaint_type')
    raw_id_fields = ('order', 'submitter', 'target_user')
    search_fields = ('reason', 'admin_reply', 'submitter__phone', 'submitter__nickname', 'target_user__phone', 'target_user__nickname')


@admin.register(OrderStatusLog)
class OrderStatusLogAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ('id', 'order', 'from_status', 'to_status', 'actor_type', 'actor_user', 'reason', 'created_at')
    list_filter = ('to_status', 'actor_type')
    raw_id_fields = ('order', 'actor_user')
    search_fields = ('=order__id', 'reason', 'actor_user__phone', 'actor_user__nickname')
    list_per_page = 20


@admin.register(AgreementConsentRecord)
class AgreementConsentRecordAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ('id', 'order', 'user', 'agreement_type', 'agreement_version', 'agreed_at', 'scene')
    list_filter = ('agreement_type', 'agreement_version', 'scene')
    raw_id_fields = ('order', 'user')
    search_fields = ('=order__id', 'user__phone', 'user__nickname', 'ip_address')
    list_per_page = 20


@admin.register(ViolationDecisionNotice)
class ViolationDecisionNoticeAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ('id', 'document_no', 'notice_type', 'order', 'report', 'recipient', 'status', 'sent_at', 'created_at')
    list_filter = ('notice_type', 'status')
    raw_id_fields = ('order', 'report', 'recipient')
    search_fields = ('document_no', '=order__id', '=report__id', 'recipient__phone', 'recipient__nickname')
    list_per_page = 20
