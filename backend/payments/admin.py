from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from .models import PaymentCallbackLog, PaymentOrder, RefundOrder


@admin.register(PaymentOrder)
class PaymentOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'out_trade_no', 'user', 'match_order', 'pay_type', 'amount', 'status', 'paid_at', 'callback_status')
    list_filter = ('pay_type', 'status')
    raw_id_fields = ('user', 'match_order')
    readonly_fields = [field.name for field in PaymentOrder._meta.fields] + ['callback_logs']
    search_fields = ('out_trade_no', 'wechat_transaction_id', 'user__phone', 'user__nickname')
    list_per_page = 20

    @admin.display(description='回调状态')
    def callback_status(self, obj):
        latest_log = PaymentCallbackLog.objects.filter(out_trade_no=obj.out_trade_no).first()
        if not latest_log:
            return '无回调'
        return '已处理' if latest_log.processed else '处理失败'

    @admin.display(description='回调记录')
    def callback_logs(self, obj):
        logs = PaymentCallbackLog.objects.filter(out_trade_no=obj.out_trade_no)[:5]
        if not logs:
            return '无'
        links = [
            format_html('<a href="{}">回调 #{}</a>', reverse('admin:payments_paymentcallbacklog_change', args=[log.id]), log.id)
            for log in logs
        ]
        return format_html('<br>'.join(str(link) for link in links))

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RefundOrder)
class RefundOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'out_refund_no', 'payment_order', 'amount', 'status', 'wechat_refund_id', 'callback_status', 'created_at')
    list_filter = ('status',)
    raw_id_fields = ('payment_order',)
    readonly_fields = [field.name for field in RefundOrder._meta.fields] + ['callback_logs']
    search_fields = ('out_refund_no', 'wechat_refund_id', 'payment_order__out_trade_no')
    list_per_page = 20

    @admin.display(description='回调状态')
    def callback_status(self, obj):
        latest_log = PaymentCallbackLog.objects.filter(out_refund_no=obj.out_refund_no).first()
        if not latest_log:
            return '无回调'
        return '已处理' if latest_log.processed else '处理失败'

    @admin.display(description='回调记录')
    def callback_logs(self, obj):
        logs = PaymentCallbackLog.objects.filter(out_refund_no=obj.out_refund_no)[:5]
        if not logs:
            return '无'
        links = [
            format_html('<a href="{}">回调 #{}</a>', reverse('admin:payments_paymentcallbacklog_change', args=[log.id]), log.id)
            for log in logs
        ]
        return format_html('<br>'.join(str(link) for link in links))

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PaymentCallbackLog)
class PaymentCallbackLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'event_type', 'out_trade_no', 'out_refund_no', 'processed', 'created_at')
    list_filter = ('event_type', 'processed')
    readonly_fields = [field.name for field in PaymentCallbackLog._meta.fields]
    search_fields = ('out_trade_no', 'out_refund_no', 'error_message')
    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
