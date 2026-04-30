from django.contrib import admin

from .models import PaymentCallbackLog, PaymentOrder, RefundOrder


@admin.register(PaymentOrder)
class PaymentOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'out_trade_no', 'user', 'match_order', 'pay_type', 'amount', 'status', 'paid_at')
    list_filter = ('pay_type', 'status')
    raw_id_fields = ('user', 'match_order')
    readonly_fields = [field.name for field in PaymentOrder._meta.fields]
    search_fields = ('out_trade_no', 'wechat_transaction_id', 'user__phone', 'user__nickname')
    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RefundOrder)
class RefundOrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'out_refund_no', 'payment_order', 'amount', 'status', 'wechat_refund_id', 'created_at')
    list_filter = ('status',)
    raw_id_fields = ('payment_order',)
    readonly_fields = [field.name for field in RefundOrder._meta.fields]
    search_fields = ('out_refund_no', 'wechat_refund_id', 'payment_order__out_trade_no')
    list_per_page = 20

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
