from datetime import timedelta
from django import forms
from django.contrib import admin, messages
from django.contrib.admin.helpers import ActionForm
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from users.admin_audit import create_admin_audit_log
from users.models import AdminAuditLog

from .models import AccountRestriction, AgreementConsentRecord, ContactUnlock, HireIntent, MatchOrder, OrderComplaint, OrderReport, OrderStatusLog, ReferralReward, RiskEvent, VerifiedReview, ViolationDecisionNotice, WalletLedger
from .decision_dispatch import resend_decision_notice
from .services import cancel_pending_referral_rewards_for_order, create_wallet_ledger, evaluate_order_risk, release_pending_referral_reward, resolve_report
from payments.models import PaymentOrder, RefundOrder
from payments.services import create_deposit_refund, create_payment_refund


class ReviewActionForm(ActionForm):
    action_note = forms.CharField(required=False, label='澶勭悊澶囨敞')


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

    @admin.display(description='甯栧瓙')
    def post_link(self, obj):
        return format_html('<a href="{}">{}</a>', reverse('admin:posts_post_change', args=[obj.post_id]), obj.post)

    @admin.display(description='publisher')
    def publisher_link(self, obj):
        return format_html('<a href="{}">{}</a>', reverse('admin:users_customuser_change', args=[obj.publisher_user_id]), obj.publisher_user)

    @admin.display(description='candidate')
    def candidate_link(self, obj):
        return format_html('<a href="{}">{}</a>', reverse('admin:users_customuser_change', args=[obj.candidate_user_id]), obj.candidate_user)

    @admin.display(description='鑱旂郴鏂瑰紡瑙ｉ攣')
    def related_contact_unlock(self, obj):
        unlock = getattr(obj, 'contact_unlock', None)
        if not unlock:
            return '-'
        url = reverse('admin:transactions_contactunlock_change', args=[unlock.id])
        return format_html('<a href="{}">鏌ョ湅瑙ｉ攣璁板綍</a>', url)

    @admin.display(description='鍏宠仈涓炬姤')
    def related_reports(self, obj):
        reports = obj.reports.all()
        if not reports:
            return '-'
        links = [
            format_html('<a href="{}">涓炬姤 #{}</a>', reverse('admin:transactions_orderreport_change', args=[report.id]), report.id)
            for report in reports
        ]
        return format_html('<br>'.join(str(link) for link in links))

    @admin.display(description='鍏宠仈璇勪环')
    def related_reviews(self, obj):
        reviews = obj.reviews.all()
        if not reviews:
            return '-'
        links = [
            format_html('<a href="{}">璇勪环 #{}</a>', reverse('admin:transactions_verifiedreview_change', args=[review.id]), review.id)
            for review in reviews
        ]
        return format_html('<br>'.join(str(link) for link in links))

    @admin.display(description='鍏宠仈娴佹按')
    def related_ledgers(self, obj):
        ledgers = obj.wallet_ledgers.all()
        if not ledgers:
            return '-'
        links = [
            format_html('<a href="{}">娴佹按 #{}</a>', reverse('admin:transactions_walletledger_change', args=[ledger.id]), ledger.id)
            for ledger in ledgers
        ]
        return format_html('<br>'.join(str(link) for link in links))

    @admin.action(description='mark manual review required')
    def mark_manual_review_required(self, request, queryset):
        count = queryset.update(manual_review_required=True, risk_level='high')
        for order in queryset:
            create_admin_audit_log(actor=request.user, obj=order, action_type='mark_order_manual_review', note='admin mark manual review')
        self.message_user(request, f'marked manual review: {count}', level=messages.SUCCESS)

    @admin.action(description='鏍囪涓洪珮椋庨櫓')
    def mark_high_risk(self, request, queryset):
        count = queryset.update(risk_level='high', manual_review_required=True)
        for order in queryset:
            create_admin_audit_log(actor=request.user, obj=order, action_type='mark_order_high_risk', note='鍚庡彴鏍囪涓洪珮椋庨櫓')
        self.message_user(request, f'marked high risk: {count}', level=messages.SUCCESS)

    @admin.action(description='鏍囪璁㈠崟娆鸿瘓骞跺彇娑堝緟瑙ｅ喕濂栧姳')
    def mark_order_fraud(self, request, queryset):
        count = 0
        for order in queryset:
            order.fraud_confirmed = True
            order.manual_review_required = True
            order.risk_level = 'high'
            order.save(update_fields=['fraud_confirmed', 'manual_review_required', 'risk_level', 'updated_at'])
            cancel_pending_referral_rewards_for_order(order, reason='admin_marked_fraud')
            create_admin_audit_log(actor=request.user, obj=order, action_type='mark_order_fraud', note='鍚庡彴鏍囪璁㈠崟娆鸿瘓')
            count += 1
        self.message_user(request, f'marked fraud: {count}', level=messages.SUCCESS)

    @admin.action(description='閲嶆柊璁＄畻璁㈠崟椋庨櫓')
    def recalculate_risk(self, request, queryset):
        count = 0
        for order in queryset:
            evaluate_order_risk(order, event='admin_recalculate')
            create_admin_audit_log(actor=request.user, obj=order, action_type='recalculate_order_risk', note='鍚庡彴閲嶆柊璁＄畻椋庨櫓')
            count += 1
        self.message_user(request, f'recalculated risk: {count}', level=messages.SUCCESS)

    @admin.display(description='payments')
    def related_payments(self, obj):
        payments = obj.payment_orders.all()
        if not payments:
            return '-'
        links = [
            format_html('<a href="{}">鏀粯鍗?#{}</a>', reverse('admin:payments_paymentorder_change', args=[payment.id]), payment.id)
            for payment in payments
        ]
        return format_html('<br>'.join(str(link) for link in links))

    @admin.display(description='閫€娆惧崟')
    def related_refunds(self, obj):
        refunds = []
        for payment in obj.payment_orders.all():
            refunds.extend(payment.refund_orders.all())
        if not refunds:
            return '-'
        links = [
            format_html('<a href="{}">閫€娆惧崟 #{}</a>', reverse('admin:payments_refundorder_change', args=[refund.id]), refund.id)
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

    @admin.display(description='鐢ㄦ埛')
    def user_link(self, obj):
        if not obj.user_id:
            return '骞冲彴'
        return format_html('<a href="{}">{}</a>', reverse('admin:users_customuser_change', args=[obj.user_id]), obj.user)

    @admin.display(description='璁㈠崟')
    def order_link(self, obj):
        if not obj.order_id:
            return '-'
        return format_html('<a href="{}">璁㈠崟 #{}</a>', reverse('admin:transactions_matchorder_change', args=[obj.order_id]), obj.order_id)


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

    @admin.action(description='release pending rewards')
    def release_rewards(self, request, queryset):
        count = 0
        for reward in queryset.filter(status__in=[ReferralReward.Status.PENDING, ReferralReward.Status.FROZEN]):
            if release_pending_referral_reward(reward):
                create_admin_audit_log(actor=request.user, obj=reward, action_type='release_referral_reward', note='鍚庡彴閲婃斁鎺ㄨ崘濂栧姳')
                count += 1
        self.message_user(request, f'released rewards: {count}', level=messages.SUCCESS)

    def _manual_status_update(self, request, queryset, *, target_status, action_type):
        note = self._action_note(request)
        if not note:
            self.message_user(request, 'action note is required.', level=messages.ERROR)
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
        self.message_user(request, f'updated rewards: {count}', level=messages.SUCCESS)

    @admin.action(description='mark rewards frozen')
    def mark_rewards_frozen(self, request, queryset):
        self._manual_status_update(request, queryset, target_status=ReferralReward.Status.FROZEN, action_type='mark_referral_reward_frozen')

    @admin.action(description='mark rewards available')
    def mark_rewards_available(self, request, queryset):
        self._manual_status_update(request, queryset, target_status=ReferralReward.Status.AVAILABLE, action_type='mark_referral_reward_available')

    @admin.action(description='鏍囪涓哄凡鍙戞斁')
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
        self.message_user(request, f'cancelled rewards: {count}', level=messages.SUCCESS)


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

    @admin.display(description='璁㈠崟')
    def order_link(self, obj):
        return format_html('<a href="{}">璁㈠崟 #{}</a>', reverse('admin:transactions_matchorder_change', args=[obj.order_id]), obj.order_id)

    @admin.display(description='reporter')
    def reporter_link(self, obj):
        return format_html('<a href="{}">{}</a>', reverse('admin:users_customuser_change', args=[obj.reporter_id]), obj.reporter)

    @admin.display(description='琚妇鎶ヤ汉')
    def reported_user_link(self, obj):
        return format_html('<a href="{}">{}</a>', reverse('admin:users_customuser_change', args=[obj.reported_user_id]), obj.reported_user)

    @admin.display(description='璇佹嵁閾炬帴')
    def evidence_link_list(self, obj):
        if not obj.evidence_urls:
            return '-'
        return format_html('<br>'.join(f'<a href="{url}" target="_blank">{url}</a>' for url in obj.evidence_urls))

    @admin.display(description='璁㈠崟蹇収')
    def order_snapshot(self, obj):
        order = obj.order
        parts = [
            f'status: {order.get_status_display()}',
            f'publisher_deposit: {order.publisher_deposit_amount}',
            f'candidate_deposit: {order.candidate_deposit_amount}',
            f'publisher_paid: {"yes" if order.publisher_deposit_paid_at else "no"}',
            f'candidate_paid: {"yes" if order.candidate_deposit_paid_at else "no"}',
            f'contact_released: {"yes" if order.contact_unlocked_at else "no"}',
        ]
        return format_html('<br>'.join(parts))

    @admin.display(description='鍚庡彴澶勭悊璁板綍')
    def audit_trail(self, obj):
        logs = AdminAuditLog.objects.filter(
            content_type__app_label='transactions',
            content_type__model='orderreport',
            object_id=obj.pk,
        )[:5]
        if not logs:
            return '鏆傛棤澶勭悊璁板綍'
        lines = []
        for log in logs:
            actor = log.actor.nickname if log.actor else '绯荤粺'
            lines.append(f"{log.created_at:%Y-%m-%d %H:%M} | {actor} | {log.action_type} | {log.note or 'none'}")
        return format_html('<br>'.join(lines))

    def _action_note(self, request):
        return (request.POST.get('action_note') or '').strip()

    @admin.action(description='瀹℃牳閫氳繃涓炬姤')
    def approve_reports(self, request, queryset):
        note = self._action_note(request)
        count = 0
        for report in queryset.filter(status=OrderReport.Status.PENDING):
            resolve_report(report=report, actor=request.user, approved=True, decision=note or '鍚庡彴瀹℃牳閫氳繃涓炬姤')
            create_admin_audit_log(actor=request.user, obj=report, action_type='approve_report', note=note)
            count += 1
        self.message_user(request, f'approved reports: {count}', level=messages.SUCCESS)

    @admin.action(description='椹冲洖涓炬姤')
    def reject_reports(self, request, queryset):
        note = self._action_note(request)
        if not note:
            self.message_user(request, 'action note is required for rejection.', level=messages.ERROR)
            return
        count = 0
        for report in queryset.filter(status=OrderReport.Status.PENDING):
            resolve_report(report=report, actor=request.user, approved=False, decision=note)
            create_admin_audit_log(actor=request.user, obj=report, action_type='reject_report', note=note)
            count += 1
        self.message_user(request, f'rejected reports: {count}', level=messages.SUCCESS)


@admin.register(OrderComplaint)
class OrderComplaintAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    action_form = ReviewActionForm
    actions = ['start_review', 'extend_review_once', 'resolve_valid', 'resolve_invalid']
    list_display = (
        'id',
        'order',
        'submitter',
        'target_user',
        'complaint_type',
        'status',
        'respondent_deadline_at',
        'review_deadline_at',
        'appeal_status',
        'review_extended_once',
        'created_at',
        'updated_at',
    )
    list_filter = ('status', 'complaint_type', 'appeal_status', 'review_extended_once')
    raw_id_fields = ('order', 'submitter', 'target_user')
    search_fields = ('reason', 'admin_reply', 'submitter__phone', 'submitter__nickname', 'target_user__phone', 'target_user__nickname')
    readonly_fields = ('evidence_link_list', 'appeal_evidence_link_list', 'countdown_hint')
    fields = (
        'order',
        'submitter',
        'target_user',
        'complaint_type',
        'status',
        'reason',
        'evidence_link_list',
        'respondent_reply',
        'respondent_deadline_at',
        'review_started_at',
        'review_deadline_at',
        'review_extended_once',
        'review_extended_until',
        'resolution',
        'admin_reply',
        'appeal_status',
        'appeal_reason',
        'appeal_evidence_link_list',
        'appeal_admin_reply',
        'penalty_finalized_at',
        'countdown_hint',
        'created_at',
        'updated_at',
    )

    @admin.display(description='evidence')
    def evidence_link_list(self, obj):
        if not obj.evidence_urls:
            return '-'
        return format_html('<br>'.join(f'<a href="{url}" target="_blank">{url}</a>' for url in obj.evidence_urls))

    @admin.display(description='appeal_evidence')
    def appeal_evidence_link_list(self, obj):
        if not obj.appeal_evidence_urls:
            return '-'
        return format_html('<br>'.join(f'<a href="{url}" target="_blank">{url}</a>' for url in obj.appeal_evidence_urls))

    @admin.display(description='progress_countdown')
    def countdown_hint(self, obj):
        now = timezone.now()
        segments = []
        if obj.status == OrderComplaint.Status.WAITING_RESPONDENT and obj.respondent_deadline_at:
            remain = obj.respondent_deadline_at - now
            segments.append(f'respond_deadline_in: {int(remain.total_seconds() // 60)}m')
        if obj.status == OrderComplaint.Status.UNDER_REVIEW and obj.review_deadline_at:
            remain = obj.review_deadline_at - now
            segments.append(f'review_deadline_in: {int(remain.total_seconds() // 60)}m')
        if obj.appeal_status == OrderComplaint.AppealStatus.PENDING and obj.appeal_submitted_at:
            segments.append(f'appeal_submitted_at: {obj.appeal_submitted_at:%Y-%m-%d %H:%M}')
        return '<br>'.join(segments) if segments else '-'

    def _action_note(self, request):
        return (request.POST.get('action_note') or '').strip()

    @admin.action(description='start review +48h')
    def start_review(self, request, queryset):
        count = 0
        now = timezone.now()
        for complaint in queryset.filter(status__in=[OrderComplaint.Status.OPENED, OrderComplaint.Status.WAITING_RESPONDENT]):
            complaint.status = OrderComplaint.Status.UNDER_REVIEW
            complaint.review_started_at = now
            complaint.review_deadline_at = now + timedelta(hours=48)
            complaint.save(update_fields=['status', 'review_started_at', 'review_deadline_at', 'updated_at'])
            create_admin_audit_log(actor=request.user, obj=complaint, action_type='complaint_start_review', note=self._action_note(request))
            count += 1
        self.message_user(request, f'started review: {count}', level=messages.SUCCESS)

    @admin.action(description='extend review once +48h')
    def extend_review_once(self, request, queryset):
        count = 0
        for complaint in queryset.filter(status=OrderComplaint.Status.UNDER_REVIEW, review_extended_once=False):
            base = complaint.review_deadline_at or timezone.now()
            complaint.review_extended_once = True
            complaint.review_extended_until = base + timedelta(hours=48)
            complaint.review_deadline_at = complaint.review_extended_until
            complaint.save(update_fields=['review_extended_once', 'review_extended_until', 'review_deadline_at', 'updated_at'])
            create_admin_audit_log(actor=request.user, obj=complaint, action_type='complaint_extend_review_once', note=self._action_note(request))
            count += 1
        self.message_user(request, f'extended review: {count}', level=messages.SUCCESS)

    @admin.action(description='鍒ゅ畾鎶曡瘔鎴愮珛')
    def resolve_valid(self, request, queryset):
        note = self._action_note(request) or '鍚庡彴鍒ゅ畾鎶曡瘔鎴愮珛'
        now = timezone.now()
        count = 0
        for complaint in queryset.filter(status__in=[OrderComplaint.Status.UNDER_REVIEW, OrderComplaint.Status.WAITING_RESPONDENT]):
            complaint.status = OrderComplaint.Status.RESOLVED_VALID
            complaint.resolution = 'valid'
            complaint.resolved_at = now
            complaint.admin_reply = note
            complaint.save(update_fields=['status', 'resolution', 'resolved_at', 'admin_reply', 'updated_at'])
            create_admin_audit_log(actor=request.user, obj=complaint, action_type='complaint_resolve_valid', note=note)
            count += 1
        self.message_user(request, f'resolved valid: {count}', level=messages.SUCCESS)

    @admin.action(description='resolve invalid')
    def resolve_invalid(self, request, queryset):
        note = self._action_note(request) or 'admin resolve complaint invalid'
        now = timezone.now()
        count = 0
        for complaint in queryset.filter(status__in=[OrderComplaint.Status.UNDER_REVIEW, OrderComplaint.Status.WAITING_RESPONDENT]):
            complaint.status = OrderComplaint.Status.RESOLVED_INVALID
            complaint.resolution = 'invalid'
            complaint.resolved_at = now
            complaint.admin_reply = note
            complaint.save(update_fields=['status', 'resolution', 'resolved_at', 'admin_reply', 'updated_at'])
            create_admin_audit_log(actor=request.user, obj=complaint, action_type='complaint_resolve_invalid', note=note)
            count += 1
        self.message_user(request, f'resolved invalid: {count}', level=messages.SUCCESS)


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
    list_filter = ('agreement_type', 'agreement_version', 'scene', 'must_scroll_to_bottom')
    raw_id_fields = ('order', 'user')
    search_fields = ('=order__id', 'user__phone', 'user__nickname', 'ip_address', 'scene', 'agreement_version')
    date_hierarchy = 'agreed_at'
    list_per_page = 20


@admin.register(ViolationDecisionNotice)
class ViolationDecisionNoticeAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    action_form = ReviewActionForm
    actions = ['resend_decision_notices']
    list_display = ('id', 'document_no', 'notice_type', 'order', 'report', 'recipient', 'status', 'sent_at', 'created_at')
    list_filter = ('notice_type', 'status')
    raw_id_fields = ('order', 'report', 'recipient')
    search_fields = ('document_no', '=order__id', '=report__id', 'recipient__phone', 'recipient__nickname')
    readonly_fields = ('decision_template',)
    fields = ('document_no', 'notice_type', 'order', 'report', 'recipient', 'title', 'content', 'status', 'sent_at', 'decision_template', 'metadata', 'created_at')
    list_per_page = 20

    @admin.display(description='decision_template')
    def decision_template(self, obj):
        template = (obj.metadata or {}).get('decision_template')
        if not template:
            return '-'
        return format_html('<pre style="white-space:pre-wrap;max-width:720px;">{}</pre>', str(template))

    @admin.action(description='resend decision notices')
    def resend_decision_notices(self, request, queryset):
        note = (request.POST.get('action_note') or '').strip() or 'manual resend decision notice'
        sent = 0
        failed = 0
        for notice in queryset:
            before = {'status': notice.status, 'sent_at': str(notice.sent_at or '')}
            try:
                resend_decision_notice(notice=notice, actor=request.user, reason='manual_resend')
                sent += 1
                after = {'status': notice.status, 'sent_at': str(notice.sent_at or '')}
                create_admin_audit_log(
                    actor=request.user,
                    obj=notice,
                    action_type='resend_decision_notice',
                    note=f'{note}; before={before}; after={after}',
                )
            except Exception as exc:
                failed += 1
                create_admin_audit_log(
                    actor=request.user,
                    obj=notice,
                    action_type='resend_decision_notice_failed',
                    note=f'{note}; before={before}; error={exc}',
                )
        self.message_user(request, f'resend done: success {sent}, failed {failed}', level=messages.SUCCESS if failed == 0 else messages.WARNING)


@admin.register(AccountRestriction)
class AccountRestrictionAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ('id', 'user', 'restriction_type', 'source_type', 'active', 'starts_at', 'ends_at', 'created_at')
    list_filter = ('restriction_type', 'source_type', 'active')
    search_fields = ('user__phone', 'user__nickname', 'reason')
    raw_id_fields = ('user', 'order', 'complaint')

# ---- Phase 9 runtime extensions (minimal invasive) ----
from payments.models import PaymentOrder, RefundOrder
from payments.services import create_deposit_refund, create_payment_refund


def _phase9_action_note(request, default='manual_admin_operation'):
    note = (request.POST.get('action_note') or '').strip()
    return note or default


def _phase9_audit(request, obj, operation, before, after, reason):
    create_admin_audit_log(
        actor=request.user,
        obj=obj,
        action_type=operation,
        note=reason,
        metadata={
            'admin_user': getattr(request.user, 'id', None),
            'operation': operation,
            'before': before,
            'after': after,
            'reason': reason,
        },
    )


def _phase9_order_payment_summary(self, obj):
    paid_types = set(
        obj.payment_orders.filter(status=PaymentOrder.Status.PAID).values_list('pay_type', flat=True)
    )
    return ' / '.join([
        f'publish_deposit:{"paid" if PaymentOrder.PayType.PUBLISHER_DEPOSIT in paid_types else "pending"}',
        f'candidate_deposit:{"paid" if PaymentOrder.PayType.CANDIDATE_DEPOSIT in paid_types else "pending"}',
        f'info_fee:{"paid" if PaymentOrder.PayType.INFO_FEE in paid_types else "pending"}',
    ])


def _phase9_order_refund_summary(self, obj):
    refunds = RefundOrder.objects.filter(payment_order__match_order=obj)
    if not refunds.exists():
        return 'none'
    status_map = {}
    for refund in refunds.select_related('payment_order'):
        status_map[refund.payment_order.pay_type] = refund.status
    return ' / '.join([
        f'publish_deposit:{status_map.get(PaymentOrder.PayType.PUBLISHER_DEPOSIT, "none")}',
        f'candidate_deposit:{status_map.get(PaymentOrder.PayType.CANDIDATE_DEPOSIT, "none")}',
        f'info_fee:{status_map.get(PaymentOrder.PayType.INFO_FEE, "none")}',
    ])


def _phase9_manual_refund_deposits(self, request, queryset):
    reason = _phase9_action_note(request, default='manual_refund_deposits')
    done = 0
    for order in queryset:
        before = {
            'status': order.status,
            'publisher_deposit_paid_at': str(order.publisher_deposit_paid_at or ''),
            'candidate_deposit_paid_at': str(order.candidate_deposit_paid_at or ''),
        }
        if order.publisher_deposit_paid_at:
            create_deposit_refund(order=order, pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT, reason=reason)
        if order.candidate_deposit_paid_at:
            create_deposit_refund(order=order, pay_type=PaymentOrder.PayType.CANDIDATE_DEPOSIT, reason=reason)
        after = {'refund_triggered': True}
        _phase9_audit(request, order, 'manual_refund_deposits', before, after, reason)
        done += 1
    self.message_user(request, f'manual refund deposits done: {done}', level=messages.SUCCESS)


def _phase9_manual_refund_info_fee(self, request, queryset):
    reason = _phase9_action_note(request, default='manual_refund_info_fee')
    done = 0
    for order in queryset:
        before = {'status': order.status}
        create_payment_refund(order=order, pay_type=PaymentOrder.PayType.INFO_FEE, reason=reason)
        after = {'info_fee_refund_triggered': True}
        _phase9_audit(request, order, 'manual_refund_info_fee', before, after, reason)
        done += 1
    self.message_user(request, f'manual refund info fee done: {done}', level=messages.SUCCESS)


def _phase9_manual_penalty_mark(self, request, queryset):
    reason = _phase9_action_note(request, default='manual_penalty_mark')
    done = 0
    for order in queryset:
        before = {
            'fraud_confirmed': bool(order.fraud_confirmed),
            'manual_review_required': bool(order.manual_review_required),
        }
        order.fraud_confirmed = True
        order.manual_review_required = True
        order.save(update_fields=['fraud_confirmed', 'manual_review_required', 'updated_at'])
        after = {
            'fraud_confirmed': bool(order.fraud_confirmed),
            'manual_review_required': bool(order.manual_review_required),
        }
        _phase9_audit(request, order, 'manual_penalty_mark', before, after, reason)
        done += 1
    self.message_user(request, f'manual penalty mark done: {done}', level=messages.SUCCESS)


MatchOrderAdmin.phase9_payment_summary = _phase9_order_payment_summary
MatchOrderAdmin.phase9_payment_summary.short_description = 'three_payments'
MatchOrderAdmin.phase9_refund_summary = _phase9_order_refund_summary
MatchOrderAdmin.phase9_refund_summary.short_description = 'refund_status'

if 'phase9_payment_summary' not in MatchOrderAdmin.list_display:
    MatchOrderAdmin.list_display = MatchOrderAdmin.list_display + ('phase9_payment_summary', 'phase9_refund_summary', 'protection_deadline_at')

MatchOrderAdmin.manual_refund_deposits = _phase9_manual_refund_deposits
MatchOrderAdmin.manual_refund_deposits.short_description = 'manual refund anti-fraud deposits'
MatchOrderAdmin.manual_refund_info_fee = _phase9_manual_refund_info_fee
MatchOrderAdmin.manual_refund_info_fee.short_description = 'manual refund info fee'
MatchOrderAdmin.manual_penalty_mark = _phase9_manual_penalty_mark
MatchOrderAdmin.manual_penalty_mark.short_description = 'manual penalty deduction mark'

for _action_name in ('manual_refund_deposits', 'manual_refund_info_fee', 'manual_penalty_mark'):
    if _action_name not in MatchOrderAdmin.actions:
        MatchOrderAdmin.actions = list(MatchOrderAdmin.actions) + [_action_name]



# ---- Phase 9 batch-3 runtime extensions ----

def _phase9_order_funding_snapshot(self, obj):
    payments = list(obj.payment_orders.all())
    if not payments:
        return 'payments: none'

    pay_lines = []
    for pay in payments:
        pay_lines.append(f'pay#{pay.id}:{pay.pay_type}:{pay.status}:{pay.amount}')

    refunds = RefundOrder.objects.filter(payment_order__match_order=obj).select_related('payment_order')
    refund_lines = []
    for refund in refunds:
        refund_lines.append(f'refund#{refund.id}:{refund.payment_order.pay_type}:{refund.status}:{refund.amount}')

    if not refund_lines:
        refund_lines.append('refunds: none')

    return format_html('<br>'.join(pay_lines + refund_lines))


def _phase9_notify_respondent(self, request, queryset):
    reason = _phase9_action_note(request, default='complaint_notify_respondent')
    done = 0
    for complaint in queryset.filter(status=OrderComplaint.Status.WAITING_RESPONDENT):
        before = {
            'status': complaint.status,
            'respondent_deadline_at': str(complaint.respondent_deadline_at or ''),
        }
        # lightweight nudge via audit only; actual notify pipeline can consume this action_type.
        after = {'nudged': True}
        _phase9_audit(request, complaint, 'complaint_notify_respondent', before, after, reason)
        done += 1
    self.message_user(request, f'complaint notify respondent: {done}', level=messages.SUCCESS)


def _phase9_start_review_unified(self, request, queryset):
    reason = _phase9_action_note(request, default='complaint_start_review_unified')
    done = 0
    now = timezone.now()
    for complaint in queryset.filter(status__in=[OrderComplaint.Status.OPENED, OrderComplaint.Status.WAITING_RESPONDENT]):
        before = {
            'status': complaint.status,
            'review_deadline_at': str(complaint.review_deadline_at or ''),
        }
        complaint.status = OrderComplaint.Status.UNDER_REVIEW
        complaint.review_started_at = now
        complaint.review_deadline_at = now + timedelta(hours=48)
        complaint.save(update_fields=['status', 'review_started_at', 'review_deadline_at', 'updated_at'])
        after = {
            'status': complaint.status,
            'review_deadline_at': str(complaint.review_deadline_at or ''),
        }
        _phase9_audit(request, complaint, 'complaint_start_review_unified', before, after, reason)
        done += 1
    self.message_user(request, f'complaint start review unified: {done}', level=messages.SUCCESS)


def _phase9_extend_review_once_unified(self, request, queryset):
    reason = _phase9_action_note(request, default='complaint_extend_review_once_unified')
    done = 0
    for complaint in queryset.filter(status=OrderComplaint.Status.UNDER_REVIEW, review_extended_once=False):
        before = {
            'review_extended_once': bool(complaint.review_extended_once),
            'review_deadline_at': str(complaint.review_deadline_at or ''),
        }
        baseline = complaint.review_deadline_at or timezone.now()
        complaint.review_extended_once = True
        complaint.review_extended_until = baseline + timedelta(hours=48)
        complaint.review_deadline_at = complaint.review_extended_until
        complaint.save(update_fields=['review_extended_once', 'review_extended_until', 'review_deadline_at', 'updated_at'])
        after = {
            'review_extended_once': bool(complaint.review_extended_once),
            'review_deadline_at': str(complaint.review_deadline_at or ''),
        }
        _phase9_audit(request, complaint, 'complaint_extend_review_once_unified', before, after, reason)
        done += 1
    self.message_user(request, f'complaint extend review unified: {done}', level=messages.SUCCESS)


def _phase9_resolve_valid_unified(self, request, queryset):
    reason = _phase9_action_note(request, default='complaint_resolve_valid_unified')
    done = 0
    now = timezone.now()
    for complaint in queryset.filter(status__in=[OrderComplaint.Status.UNDER_REVIEW, OrderComplaint.Status.WAITING_RESPONDENT]):
        before = {'status': complaint.status, 'resolution': complaint.resolution}
        complaint.status = OrderComplaint.Status.RESOLVED_VALID
        complaint.resolution = 'valid'
        complaint.resolved_at = now
        complaint.admin_reply = reason
        complaint.save(update_fields=['status', 'resolution', 'resolved_at', 'admin_reply', 'updated_at'])
        after = {'status': complaint.status, 'resolution': complaint.resolution}
        _phase9_audit(request, complaint, 'complaint_resolve_valid_unified', before, after, reason)
        done += 1
    self.message_user(request, f'complaint resolve valid unified: {done}', level=messages.SUCCESS)


def _phase9_resolve_invalid_unified(self, request, queryset):
    reason = _phase9_action_note(request, default='complaint_resolve_invalid_unified')
    done = 0
    now = timezone.now()
    for complaint in queryset.filter(status__in=[OrderComplaint.Status.UNDER_REVIEW, OrderComplaint.Status.WAITING_RESPONDENT]):
        before = {'status': complaint.status, 'resolution': complaint.resolution}
        complaint.status = OrderComplaint.Status.RESOLVED_INVALID
        complaint.resolution = 'invalid'
        complaint.resolved_at = now
        complaint.admin_reply = reason
        complaint.save(update_fields=['status', 'resolution', 'resolved_at', 'admin_reply', 'updated_at'])
        after = {'status': complaint.status, 'resolution': complaint.resolution}
        _phase9_audit(request, complaint, 'complaint_resolve_invalid_unified', before, after, reason)
        done += 1
    self.message_user(request, f'complaint resolve invalid unified: {done}', level=messages.SUCCESS)


MatchOrderAdmin.phase9_funding_snapshot = _phase9_order_funding_snapshot
MatchOrderAdmin.phase9_funding_snapshot.short_description = 'funding_snapshot'
if 'phase9_funding_snapshot' not in MatchOrderAdmin.readonly_fields:
    MatchOrderAdmin.readonly_fields = tuple(list(MatchOrderAdmin.readonly_fields) + ['phase9_funding_snapshot'])
if 'phase9_funding_snapshot' not in MatchOrderAdmin.fields:
    MatchOrderAdmin.fields = tuple(list(MatchOrderAdmin.fields) + ['phase9_funding_snapshot'])

OrderComplaintAdmin.notify_respondent = _phase9_notify_respondent
OrderComplaintAdmin.notify_respondent.short_description = 'notify respondent'
OrderComplaintAdmin.start_review_unified = _phase9_start_review_unified
OrderComplaintAdmin.start_review_unified.short_description = 'start review (unified)'
OrderComplaintAdmin.extend_review_once_unified = _phase9_extend_review_once_unified
OrderComplaintAdmin.extend_review_once_unified.short_description = 'extend review once (unified)'
OrderComplaintAdmin.resolve_valid_unified = _phase9_resolve_valid_unified
OrderComplaintAdmin.resolve_valid_unified.short_description = 'resolve valid (unified)'
OrderComplaintAdmin.resolve_invalid_unified = _phase9_resolve_invalid_unified
OrderComplaintAdmin.resolve_invalid_unified.short_description = 'resolve invalid (unified)'

for _complaint_action in (
    'notify_respondent',
    'start_review_unified',
    'extend_review_once_unified',
    'resolve_valid_unified',
    'resolve_invalid_unified',
):
    if _complaint_action not in OrderComplaintAdmin.actions:
        OrderComplaintAdmin.actions = list(OrderComplaintAdmin.actions) + [_complaint_action]

# phase-9 closure: prefer unified actions, keep legacy handlers but remove them from default action list.
OrderComplaintAdmin.actions = [
    'notify_respondent',
    'start_review_unified',
    'extend_review_once_unified',
    'resolve_valid_unified',
    'resolve_invalid_unified',
]
