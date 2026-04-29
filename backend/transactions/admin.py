from django import forms
from django.contrib import admin, messages
from django.contrib.admin.helpers import ActionForm
from django.urls import reverse
from django.utils.html import format_html

from users.admin_audit import create_admin_audit_log
from users.models import AdminAuditLog

from .models import ContactUnlock, HireIntent, MatchOrder, OrderReport, ReferralReward, VerifiedReview, WalletLedger
from .services import resolve_report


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
    )
    list_filter = ('status', 'fraud_confirmed', 'report_window_open')
    raw_id_fields = ('post', 'intent', 'publisher_user', 'candidate_user')
    readonly_fields = (
        'post_link',
        'publisher_link',
        'candidate_link',
        'related_contact_unlock',
        'related_reports',
        'related_reviews',
        'related_ledgers',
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
        'created_at',
        'updated_at',
        'related_contact_unlock',
        'related_reports',
        'related_reviews',
        'related_ledgers',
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


@admin.register(WalletLedger)
class WalletLedgerAdmin(ReadOnlyAdminMixin, admin.ModelAdmin):
    list_display = ('id', 'user_link', 'order_link', 'entry_type', 'amount', 'created_at')
    list_filter = ('entry_type',)
    raw_id_fields = ('user', 'order')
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
    list_display = ('id', 'inviter', 'invitee', 'order', 'info_fee_amount', 'reward_amount', 'status', 'issued_at')
    list_filter = ('status',)
    raw_id_fields = ('inviter', 'invitee', 'order')
    search_fields = ('inviter__phone', 'inviter__nickname', 'invitee__phone', 'invitee__nickname')
    list_per_page = 20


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
