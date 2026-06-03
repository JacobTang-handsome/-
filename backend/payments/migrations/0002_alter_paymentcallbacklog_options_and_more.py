import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("payments", "0001_initial"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="paymentcallbacklog",
            options={"ordering": ["-created_at"], "verbose_name": "支付回调日志", "verbose_name_plural": "支付回调日志"},
        ),
        migrations.AlterModelOptions(
            name="paymentorder",
            options={"ordering": ["-created_at"], "verbose_name": "支付订单", "verbose_name_plural": "支付订单"},
        ),
        migrations.AlterModelOptions(
            name="refundorder",
            options={"ordering": ["-created_at"], "verbose_name": "退款订单", "verbose_name_plural": "退款订单"},
        ),
        migrations.AlterField(
            model_name="paymentcallbacklog",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="paymentcallbacklog",
            name="error_message",
            field=models.TextField(blank=True, default="", verbose_name="错误信息"),
        ),
        migrations.AlterField(
            model_name="paymentcallbacklog",
            name="event_type",
            field=models.CharField(choices=[("payment_notify", "支付回调"), ("refund_notify", "退款回调")], db_index=True, max_length=32, verbose_name="事件类型"),
        ),
        migrations.AlterField(
            model_name="paymentcallbacklog",
            name="headers",
            field=models.JSONField(blank=True, default=dict, verbose_name="请求头"),
        ),
        migrations.AlterField(
            model_name="paymentcallbacklog",
            name="out_refund_no",
            field=models.CharField(blank=True, db_index=True, default="", max_length=64, verbose_name="商户退款单号"),
        ),
        migrations.AlterField(
            model_name="paymentcallbacklog",
            name="out_trade_no",
            field=models.CharField(blank=True, db_index=True, default="", max_length=64, verbose_name="商户订单号"),
        ),
        migrations.AlterField(
            model_name="paymentcallbacklog",
            name="processed",
            field=models.BooleanField(db_index=True, default=False, verbose_name="是否已处理"),
        ),
        migrations.AlterField(
            model_name="paymentcallbacklog",
            name="raw_body",
            field=models.TextField(blank=True, default="", verbose_name="原始请求体"),
        ),
        migrations.AlterField(
            model_name="paymentorder",
            name="amount",
            field=models.DecimalField(decimal_places=2, max_digits=10, verbose_name="金额"),
        ),
        migrations.AlterField(
            model_name="paymentorder",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="paymentorder",
            name="match_order",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="payment_orders", to="transactions.matchorder", verbose_name="订单"),
        ),
        migrations.AlterField(
            model_name="paymentorder",
            name="out_trade_no",
            field=models.CharField(db_index=True, max_length=64, unique=True, verbose_name="商户订单号"),
        ),
        migrations.AlterField(
            model_name="paymentorder",
            name="paid_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="支付时间"),
        ),
        migrations.AlterField(
            model_name="paymentorder",
            name="pay_type",
            field=models.CharField(choices=[("publisher_deposit", "发布方押金"), ("candidate_deposit", "接单方押金"), ("info_fee", "信息费")], db_index=True, max_length=32, verbose_name="支付类型"),
        ),
        migrations.AlterField(
            model_name="paymentorder",
            name="raw_notify",
            field=models.JSONField(blank=True, default=dict, verbose_name="原始回调"),
        ),
        migrations.AlterField(
            model_name="paymentorder",
            name="status",
            field=models.CharField(choices=[("pending", "待支付"), ("paid", "已支付"), ("closed", "已关闭"), ("failed", "支付失败")], db_index=True, default="pending", max_length=20, verbose_name="支付状态"),
        ),
        migrations.AlterField(
            model_name="paymentorder",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, verbose_name="更新时间"),
        ),
        migrations.AlterField(
            model_name="paymentorder",
            name="user",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="payment_orders", to=settings.AUTH_USER_MODEL, verbose_name="用户"),
        ),
        migrations.AlterField(
            model_name="paymentorder",
            name="wechat_transaction_id",
            field=models.CharField(blank=True, default="", max_length=128, verbose_name="微信支付订单号"),
        ),
        migrations.AlterField(
            model_name="refundorder",
            name="amount",
            field=models.DecimalField(decimal_places=2, max_digits=10, verbose_name="退款金额"),
        ),
        migrations.AlterField(
            model_name="refundorder",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="refundorder",
            name="out_refund_no",
            field=models.CharField(db_index=True, max_length=64, unique=True, verbose_name="商户退款单号"),
        ),
        migrations.AlterField(
            model_name="refundorder",
            name="payment_order",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="refund_orders", to="payments.paymentorder", verbose_name="支付订单"),
        ),
        migrations.AlterField(
            model_name="refundorder",
            name="raw_notify",
            field=models.JSONField(blank=True, default=dict, verbose_name="原始回调"),
        ),
        migrations.AlterField(
            model_name="refundorder",
            name="status",
            field=models.CharField(choices=[("pending", "待退款"), ("processing", "退款中"), ("success", "退款成功"), ("failed", "退款失败")], db_index=True, default="pending", max_length=20, verbose_name="退款状态"),
        ),
        migrations.AlterField(
            model_name="refundorder",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, verbose_name="更新时间"),
        ),
        migrations.AlterField(
            model_name="refundorder",
            name="wechat_refund_id",
            field=models.CharField(blank=True, default="", max_length=128, verbose_name="微信退款单号"),
        ),
    ]

