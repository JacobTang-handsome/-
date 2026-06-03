import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("transactions", "0011_referral_reward_audit_fields"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="ordercomplaint",
            options={
                "ordering": ["-created_at"],
                "verbose_name": "订单投诉",
                "verbose_name_plural": "订单投诉",
            },
        ),
        migrations.AlterField(
            model_name="ordercomplaint",
            name="admin_reply",
            field=models.TextField(blank=True, default="", verbose_name="处理回复"),
        ),
        migrations.AlterField(
            model_name="ordercomplaint",
            name="complaint_type",
            field=models.CharField(choices=[("no_show", "爽约或迟到"), ("service_quality", "服务质量"), ("inaccurate_info", "信息不准确"), ("communication", "沟通态度"), ("payment_deposit", "支付或押金"), ("contact_issue", "联系问题"), ("bypass_or_fraud", "绕开平台或欺诈"), ("safety_privacy", "安全或隐私"), ("platform_issue", "平台问题"), ("other", "其他")], db_index=True, max_length=40, verbose_name="投诉类型"),
        ),
        migrations.AlterField(
            model_name="ordercomplaint",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="ordercomplaint",
            name="evidence_urls",
            field=models.JSONField(blank=True, default=list, verbose_name="证据链接"),
        ),
        migrations.AlterField(
            model_name="ordercomplaint",
            name="internal_note",
            field=models.TextField(blank=True, default="", verbose_name="内部备注"),
        ),
        migrations.AlterField(
            model_name="ordercomplaint",
            name="order",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="complaints", to="transactions.matchorder", verbose_name="订单"),
        ),
        migrations.AlterField(
            model_name="ordercomplaint",
            name="reason",
            field=models.TextField(verbose_name="投诉原因"),
        ),
        migrations.AlterField(
            model_name="ordercomplaint",
            name="status",
            field=models.CharField(choices=[("pending", "待处理"), ("processing", "处理中"), ("resolved", "已解决"), ("rejected", "已驳回")], db_index=True, default="pending", max_length=20, verbose_name="处理状态"),
        ),
        migrations.AlterField(
            model_name="ordercomplaint",
            name="submitter",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="submitted_order_complaints", to=settings.AUTH_USER_MODEL, verbose_name="提交人"),
        ),
        migrations.AlterField(
            model_name="ordercomplaint",
            name="target_user",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="order_complaints_against_me", to=settings.AUTH_USER_MODEL, verbose_name="被投诉人"),
        ),
        migrations.AlterField(
            model_name="ordercomplaint",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, verbose_name="更新时间"),
        ),
    ]

