# Generated manually for first-pass risk controls.

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("transactions", "0008_ordercomplaint_and_more"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="matchorder",
            name="manual_review_required",
            field=models.BooleanField(default=False, db_index=True, verbose_name="需要人工审核"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="risk_flags",
            field=models.JSONField(blank=True, default=list, verbose_name="风险标签"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="risk_level",
            field=models.CharField(default="normal", max_length=20, db_index=True, verbose_name="风险等级"),
        ),
        migrations.AddField(
            model_name="matchorder",
            name="risk_score",
            field=models.IntegerField(default=0, db_index=True, verbose_name="风险分"),
        ),
        migrations.RunSQL(
            "UPDATE transactions_referral_reward SET status = 'available' WHERE status = 'issued'",
            reverse_sql="UPDATE transactions_referral_reward SET status = 'issued' WHERE status = 'available'",
        ),
        migrations.AlterField(
            model_name="referralreward",
            name="status",
            field=models.CharField(
                choices=[("pending", "待解冻"), ("available", "可用"), ("cancelled", "已取消")],
                default="pending",
                max_length=20,
                db_index=True,
                verbose_name="状态",
            ),
        ),
        migrations.AddField(
            model_name="referralreward",
            name="available_at",
            field=models.DateTimeField(null=True, blank=True, db_index=True, verbose_name="可用时间"),
        ),
        migrations.AddField(
            model_name="referralreward",
            name="cancelled_at",
            field=models.DateTimeField(null=True, blank=True, verbose_name="取消时间"),
        ),
        migrations.AddField(
            model_name="referralreward",
            name="risk_flags",
            field=models.JSONField(blank=True, default=list, verbose_name="风险标签"),
        ),
        migrations.CreateModel(
            name="RiskEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("event_type", models.CharField(choices=[
                    ("register", "注册"),
                    ("login", "登录"),
                    ("post_create", "发帖"),
                    ("post_update", "更新帖子"),
                    ("hire_intent_create", "接单意向"),
                    ("order_selected", "选中候选人"),
                    ("pay_publisher_deposit", "发布方付押金"),
                    ("pay_candidate_deposit", "接单方付押金"),
                    ("confirm_success", "确认成功"),
                    ("confirm_fail", "确认失败"),
                    ("report_create", "举报"),
                    ("referral_reward_created", "推荐奖励创建"),
                    ("referral_reward_released", "推荐奖励释放"),
                    ("referral_reward_cancelled", "推荐奖励取消"),
                ], db_index=True, max_length=40, verbose_name="事件类型")),
                ("ip_hash", models.CharField(blank=True, default="", max_length=64, db_index=True, verbose_name="IP 哈希")),
                ("device_hash", models.CharField(blank=True, default="", max_length=64, db_index=True, verbose_name="设备哈希")),
                ("user_agent", models.CharField(blank=True, default="", max_length=255, verbose_name="User-Agent")),
                ("metadata", models.JSONField(blank=True, default=dict, verbose_name="附加数据")),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="创建时间")),
                ("order", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="risk_events", to="transactions.matchorder", verbose_name="订单")),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="risk_events", to=settings.AUTH_USER_MODEL, verbose_name="用户")),
            ],
            options={
                "verbose_name": "风控事件",
                "verbose_name_plural": "风控事件",
                "db_table": "transactions_risk_event",
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(fields=["event_type", "-created_at"], name="riskevent_type_created_idx"),
                    models.Index(fields=["ip_hash", "event_type", "-created_at"], name="riskevent_ip_type_idx"),
                    models.Index(fields=["device_hash", "event_type", "-created_at"], name="riskevent_dev_type_idx"),
                ],
            },
        ),
    ]
