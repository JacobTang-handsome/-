from decimal import Decimal

from django.conf import settings
from django.db import models


class PaymentOrder(models.Model):
    class PayType(models.TextChoices):
        PUBLISHER_DEPOSIT = 'publisher_deposit', '发布方防欺诈保证金'
        CANDIDATE_DEPOSIT = 'candidate_deposit', '浏览方防欺诈保证金'
        INFO_FEE = 'info_fee', '信息服务费'

    class Status(models.TextChoices):
        PENDING = 'pending', '待支付'
        PAID = 'paid', '已支付'
        CLOSED = 'closed', '已关闭'
        FAILED = 'failed', '支付失败'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='payment_orders',
        verbose_name='用户',
    )
    match_order = models.ForeignKey(
        'transactions.MatchOrder',
        on_delete=models.CASCADE,
        related_name='payment_orders',
        verbose_name='订单',
    )
    out_trade_no = models.CharField(max_length=64, unique=True, db_index=True, verbose_name='商户订单号')
    wechat_transaction_id = models.CharField(max_length=128, blank=True, default='', verbose_name='微信支付订单号')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='金额（元）')
    amount_fen = models.PositiveIntegerField(default=0, verbose_name='金额（分）')
    original_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='原始金额（元）')
    original_amount_fen = models.PositiveIntegerField(default=0, verbose_name='原始金额（分）')
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='优惠减免金额（元）')
    discount_amount_fen = models.PositiveIntegerField(default=0, verbose_name='优惠减免金额（分）')
    discount_rate = models.DecimalField(max_digits=4, decimal_places=2, default=1, verbose_name='折后支付比例')
    coupon = models.ForeignKey(
        'users.UserCoupon',
        on_delete=models.SET_NULL,
        related_name='payment_orders',
        null=True,
        blank=True,
        verbose_name='优惠券',
    )
    pay_type = models.CharField(max_length=32, choices=PayType.choices, db_index=True, verbose_name='支付类型')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True, verbose_name='支付状态')
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name='支付时间')
    raw_notify = models.JSONField(blank=True, default=dict, verbose_name='原始回调')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'payments_payment_order'
        verbose_name = '支付订单'
        verbose_name_plural = '支付订单'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['match_order', 'pay_type', 'status'], name='payord_order_type_status'),
            models.Index(fields=['user', 'status'], name='payord_user_status'),
        ]

    def __str__(self):
        return f'payment:{self.out_trade_no}:{self.status}'

    def save(self, *args, **kwargs):
        self.amount_fen, self.amount = _sync_amount_pair(self.amount_fen, self.amount)
        self.original_amount_fen, self.original_amount = _sync_amount_pair(self.original_amount_fen, self.original_amount)
        self.discount_amount_fen, self.discount_amount = _sync_amount_pair(self.discount_amount_fen, self.discount_amount)
        super().save(*args, **kwargs)


class RefundOrder(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', '待退款'
        PROCESSING = 'processing', '退款中'
        SUCCESS = 'success', '退款成功'
        FAILED = 'failed', '退款失败'

    payment_order = models.ForeignKey(
        PaymentOrder,
        on_delete=models.CASCADE,
        related_name='refund_orders',
        verbose_name='支付订单',
    )
    out_refund_no = models.CharField(max_length=64, unique=True, db_index=True, verbose_name='商户退款单号')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='退款金额（元）')
    amount_fen = models.PositiveIntegerField(default=0, verbose_name='退款金额（分）')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True, verbose_name='退款状态')
    wechat_refund_id = models.CharField(max_length=128, blank=True, default='', verbose_name='微信退款单号')
    raw_notify = models.JSONField(blank=True, default=dict, verbose_name='原始回调')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'payments_refund_order'
        verbose_name = '退款订单'
        verbose_name_plural = '退款订单'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['payment_order', 'status'], name='refund_payment_status'),
        ]

    def __str__(self):
        return f'refund:{self.out_refund_no}:{self.status}'

    def save(self, *args, **kwargs):
        self.amount_fen, self.amount = _sync_amount_pair(self.amount_fen, self.amount)
        super().save(*args, **kwargs)


def _sync_amount_pair(fen_value, yuan_value):
    fen_int = int(fen_value or 0)
    yuan_decimal = Decimal(str(yuan_value or 0)).quantize(Decimal('0.01'))
    if fen_int > 0 and yuan_decimal <= Decimal('0'):
        yuan_decimal = (Decimal(fen_int) / Decimal('100')).quantize(Decimal('0.01'))
    else:
        fen_int = int((yuan_decimal * Decimal('100')).quantize(Decimal('1')))
    return fen_int, yuan_decimal


class PaymentCallbackLog(models.Model):
    class EventType(models.TextChoices):
        PAYMENT_NOTIFY = 'payment_notify', '支付回调'
        REFUND_NOTIFY = 'refund_notify', '退款回调'

    event_type = models.CharField(max_length=32, choices=EventType.choices, db_index=True, verbose_name='事件类型')
    out_trade_no = models.CharField(max_length=64, blank=True, default='', db_index=True, verbose_name='商户订单号')
    out_refund_no = models.CharField(max_length=64, blank=True, default='', db_index=True, verbose_name='商户退款单号')
    raw_body = models.TextField(blank=True, default='', verbose_name='原始请求体')
    headers = models.JSONField(blank=True, default=dict, verbose_name='请求头')
    processed = models.BooleanField(default=False, db_index=True, verbose_name='是否已处理')
    error_message = models.TextField(blank=True, default='', verbose_name='错误信息')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'payments_callback_log'
        verbose_name = '支付回调日志'
        verbose_name_plural = '支付回调日志'
        ordering = ['-created_at']

    def __str__(self):
        key = self.out_trade_no or self.out_refund_no or 'unknown'
        return f'{self.event_type}:{key}:{self.processed}'
