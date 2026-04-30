from django.conf import settings
from django.db import models


class PaymentOrder(models.Model):
    class PayType(models.TextChoices):
        PUBLISHER_DEPOSIT = 'publisher_deposit', 'Publisher deposit'
        CANDIDATE_DEPOSIT = 'candidate_deposit', 'Candidate deposit'
        INFO_FEE = 'info_fee', 'Info fee'

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PAID = 'paid', 'Paid'
        CLOSED = 'closed', 'Closed'
        FAILED = 'failed', 'Failed'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='payment_orders',
    )
    match_order = models.ForeignKey(
        'transactions.MatchOrder',
        on_delete=models.CASCADE,
        related_name='payment_orders',
    )
    out_trade_no = models.CharField(max_length=64, unique=True, db_index=True)
    wechat_transaction_id = models.CharField(max_length=128, blank=True, default='')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    pay_type = models.CharField(max_length=32, choices=PayType.choices, db_index=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    raw_notify = models.JSONField(blank=True, default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payments_payment_order'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['match_order', 'pay_type', 'status'], name='payord_order_type_status'),
            models.Index(fields=['user', 'status'], name='payord_user_status'),
        ]

    def __str__(self):
        return f'payment:{self.out_trade_no}:{self.status}'


class RefundOrder(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PROCESSING = 'processing', 'Processing'
        SUCCESS = 'success', 'Success'
        FAILED = 'failed', 'Failed'

    payment_order = models.ForeignKey(
        PaymentOrder,
        on_delete=models.CASCADE,
        related_name='refund_orders',
    )
    out_refund_no = models.CharField(max_length=64, unique=True, db_index=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    wechat_refund_id = models.CharField(max_length=128, blank=True, default='')
    raw_notify = models.JSONField(blank=True, default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'payments_refund_order'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['payment_order', 'status'], name='refund_payment_status'),
        ]

    def __str__(self):
        return f'refund:{self.out_refund_no}:{self.status}'


class PaymentCallbackLog(models.Model):
    class EventType(models.TextChoices):
        PAYMENT_NOTIFY = 'payment_notify', 'Payment notify'
        REFUND_NOTIFY = 'refund_notify', 'Refund notify'

    event_type = models.CharField(max_length=32, choices=EventType.choices, db_index=True)
    out_trade_no = models.CharField(max_length=64, blank=True, default='', db_index=True)
    out_refund_no = models.CharField(max_length=64, blank=True, default='', db_index=True)
    raw_body = models.TextField(blank=True, default='')
    headers = models.JSONField(blank=True, default=dict)
    processed = models.BooleanField(default=False, db_index=True)
    error_message = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'payments_callback_log'
        ordering = ['-created_at']

    def __str__(self):
        key = self.out_trade_no or self.out_refund_no or 'unknown'
        return f'{self.event_type}:{key}:{self.processed}'
