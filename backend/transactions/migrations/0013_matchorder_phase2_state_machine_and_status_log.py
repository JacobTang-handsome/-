from decimal import Decimal

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("transactions", "0012_alter_ordercomplaint_options_and_more"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="matchorder",
            name="cancel_reason",
            field=models.CharField(blank=True, default="", max_length=255, verbose_name="取消原因"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="cancelled_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="取消时间"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="complaint_freeze_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="投诉冻结时间"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="completed_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="完成时间"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="has_complaint",
            field=models.BooleanField(db_index=True, default=False, verbose_name="是否有投诉"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="info_fee_amount",
            field=models.DecimalField(decimal_places=2, default=Decimal("29.90"), max_digits=8, verbose_name="信息服务费"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="info_fee_paid_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="信息服务费支付时间"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="payment_deadline_at",
            field=models.DateTimeField(blank=True, db_index=True, null=True, verbose_name="付款截止时间"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="protection_deadline_at",
            field=models.DateTimeField(blank=True, db_index=True, null=True, verbose_name="保障期截止时间"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="protection_started_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="保障期开始时间"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="publisher_confirmed_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="发布者确认时间"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="viewer_confirmed_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="浏览者确认继续时间"),
        ),
        migrations.CreateModel(
            name="OrderStatusLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("from_status", models.CharField(blank=True, db_index=True, default="", max_length=40, verbose_name="原状态")),
                ("to_status", models.CharField(db_index=True, max_length=40, verbose_name="新状态")),
                (
                    "actor_type",
                    models.CharField(
                        choices=[("user", "用户"), ("system", "系统"), ("admin", "管理员")],
                        default="system",
                        max_length=20,
                        verbose_name="操作人类型",
                    ),
                ),
                ("reason", models.CharField(blank=True, default="", max_length=255, verbose_name="变更原因")),
                ("metadata", models.JSONField(blank=True, default=dict, verbose_name="附加数据")),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="创建时间")),
                (
                    "actor_user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="order_status_logs",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="操作人",
                    ),
                ),
                (
                    "order",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="status_logs",
                        to="transactions.matchorder",
                        verbose_name="订单",
                    ),
                ),
            ],
            options={
                "verbose_name": "订单状态日志",
                "verbose_name_plural": "订单状态日志",
                "db_table": "transactions_order_status_log",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="orderstatuslog",
            index=models.Index(fields=["order", "-created_at"], name="ordstatuslog_order_created_idx"),
        ),
        migrations.AddIndex(
            model_name="orderstatuslog",
            index=models.Index(fields=["to_status", "-created_at"], name="ordstatuslog_to_created_idx"),
        ),
        migrations.AlterField(
            model_name="matchorder",
            name="status",
            field=models.CharField(
                choices=[
                    ("intent_sent", "浏览者已发送意向"),
                    ("publisher_selected", "发布者已选择浏览者"),
                    ("viewer_confirm_pending", "待浏览者确认继续"),
                    ("payment_pending", "48小时付款期"),
                    ("publisher_deposit_paid", "发布者保证金已付"),
                    ("viewer_deposit_paid", "浏览者保证金已付"),
                    ("deposits_paid", "双方保证金已付"),
                    ("info_fee_pending", "待支付信息服务费"),
                    ("info_fee_paid", "信息服务费已付"),
                    ("contact_released", "联系方式已释放"),
                    ("protection_active", "72小时保障期中"),
                    ("complaint_opened", "投诉已提交"),
                    ("complaint_under_review", "投诉审核中"),
                    ("complaint_extended", "投诉延期审核中"),
                    ("complaint_resolved_valid", "投诉成立"),
                    ("complaint_resolved_invalid", "投诉不成立"),
                    ("cancelled_before_release", "释放前取消"),
                    ("expired_before_payment", "付款超时取消"),
                    ("refunding", "退款中"),
                    ("refunded", "已退款"),
                    ("partially_refunded", "部分退款"),
                    ("awaiting_publisher_deposit", "待发布方支付押金"),
                    ("awaiting_candidate_deposit", "待接单方支付押金"),
                    ("negotiating", "协商中"),
                    ("pending_success_confirmation", "待双方确认成功"),
                    ("pending_fail_confirmation", "待双方确认失败"),
                    ("cooling_off", "冷静期"),
                    ("completed", "已完成"),
                    ("failed_refunded", "失败并退款"),
                    ("reported", "举报处理中"),
                    ("closed", "已关闭"),
                ],
                db_index=True,
                default="awaiting_publisher_deposit",
                max_length=40,
                verbose_name="订单状态",
            ),
        ),
    ]
