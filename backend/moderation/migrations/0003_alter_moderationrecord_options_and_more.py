import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("moderation", "0002_moderationrecord_pending_payload"),
    ]
    operations = [
        migrations.AlterModelOptions(
            name="moderationrecord",
            options={"ordering": ["-created_at", "-id"], "verbose_name": "内容审核记录", "verbose_name_plural": "内容审核记录"},
        ),
        migrations.AlterModelOptions(
            name="moderationwhitelist",
            options={"verbose_name": "审核白名单", "verbose_name_plural": "审核白名单"},
        ),
        migrations.AlterModelOptions(
            name="userriskprofile",
            options={"ordering": ["-score", "-updated_at"], "verbose_name": "用户风险档案", "verbose_name_plural": "用户风险档案"},
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="contact_leakage",
            field=models.BooleanField(db_index=True, default=False, verbose_name="疑似泄露联系方式"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="contact_type",
            field=models.CharField(blank=True, db_index=True, default="", max_length=32, verbose_name="联系方式类型"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="content_type",
            field=models.CharField(db_index=True, max_length=64, verbose_name="内容类型"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="content_violation",
            field=models.BooleanField(db_index=True, default=False, verbose_name="内容违规"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="manual_note",
            field=models.TextField(blank=True, default="", verbose_name="人工备注"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="manual_reviewer",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="moderation_reviews", to=settings.AUTH_USER_MODEL, verbose_name="人工审核人"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="manual_status",
            field=models.CharField(choices=[("none", "无需处理"), ("pending", "待处理"), ("approved", "已通过"), ("rejected", "已拒绝"), ("false_positive", "误判")], db_index=True, default="none", max_length=20, verbose_name="人工处理状态"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="matched_keywords",
            field=models.JSONField(blank=True, default=list, verbose_name="命中关键词"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="matched_rules",
            field=models.JSONField(blank=True, default=list, verbose_name="命中规则"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="message",
            field=models.CharField(blank=True, default="", max_length=255, verbose_name="提示信息"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="normalized_text",
            field=models.TextField(blank=True, default="", verbose_name="规范化文本"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="object_id",
            field=models.CharField(blank=True, db_index=True, default="", max_length=64, verbose_name="业务对象 ID"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="pending_payload",
            field=models.JSONField(blank=True, default=dict, verbose_name="待审核数据"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="raw_text",
            field=models.TextField(blank=True, default="", verbose_name="原始文本"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="reason",
            field=models.CharField(blank=True, default="", max_length=255, verbose_name="原因"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="result",
            field=models.CharField(choices=[("pass", "通过"), ("review", "待复核"), ("block", "拦截")], db_index=True, max_length=12, verbose_name="审核结果"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="risk_level",
            field=models.CharField(choices=[("low", "低"), ("medium", "中"), ("high", "高")], db_index=True, default="low", max_length=12, verbose_name="风险等级"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="risk_score_delta",
            field=models.IntegerField(default=0, verbose_name="风险分变化"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="risk_tags",
            field=models.JSONField(blank=True, default=list, verbose_name="风险标签"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, verbose_name="更新时间"),
        ),
        migrations.AlterField(
            model_name="moderationrecord",
            name="user",
            field=models.ForeignKey(blank=True, db_index=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="moderation_records", to=settings.AUTH_USER_MODEL, verbose_name="用户"),
        ),
        migrations.AlterField(
            model_name="moderationwhitelist",
            name="content_type",
            field=models.CharField(blank=True, db_index=True, default="", max_length=64, verbose_name="内容类型"),
        ),
        migrations.AlterField(
            model_name="moderationwhitelist",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="moderationwhitelist",
            name="is_active",
            field=models.BooleanField(db_index=True, default=True, verbose_name="是否启用"),
        ),
        migrations.AlterField(
            model_name="moderationwhitelist",
            name="note",
            field=models.CharField(blank=True, default="", max_length=255, verbose_name="备注"),
        ),
        migrations.AlterField(
            model_name="moderationwhitelist",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, verbose_name="更新时间"),
        ),
        migrations.AlterField(
            model_name="moderationwhitelist",
            name="value",
            field=models.CharField(db_index=True, max_length=255, verbose_name="内容"),
        ),
        migrations.AlterField(
            model_name="moderationwhitelist",
            name="whitelist_type",
            field=models.CharField(choices=[("domain", "域名"), ("url", "链接"), ("keyword", "关键词"), ("email_domain", "邮箱域名")], db_index=True, max_length=24, verbose_name="白名单类型"),
        ),
        migrations.AlterField(
            model_name="userriskprofile",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="userriskprofile",
            name="level",
            field=models.CharField(choices=[("normal", "正常"), ("low", "低"), ("medium", "中"), ("high", "高")], db_index=True, default="normal", max_length=16, verbose_name="风险等级"),
        ),
        migrations.AlterField(
            model_name="userriskprofile",
            name="restricted_until",
            field=models.DateTimeField(blank=True, db_index=True, null=True, verbose_name="限制截止时间"),
        ),
        migrations.AlterField(
            model_name="userriskprofile",
            name="restriction",
            field=models.CharField(blank=True, db_index=True, default="", max_length=64, verbose_name="限制状态"),
        ),
        migrations.AlterField(
            model_name="userriskprofile",
            name="restriction_reason",
            field=models.CharField(blank=True, default="", max_length=255, verbose_name="限制原因"),
        ),
        migrations.AlterField(
            model_name="userriskprofile",
            name="review_count",
            field=models.PositiveIntegerField(default=0, verbose_name="审核次数"),
        ),
        migrations.AlterField(
            model_name="userriskprofile",
            name="score",
            field=models.IntegerField(db_index=True, default=0, verbose_name="风险分"),
        ),
        migrations.AlterField(
            model_name="userriskprofile",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, verbose_name="更新时间"),
        ),
        migrations.AlterField(
            model_name="userriskprofile",
            name="user",
            field=models.OneToOneField(db_index=True, on_delete=django.db.models.deletion.CASCADE, related_name="risk_profile", to=settings.AUTH_USER_MODEL, verbose_name="用户"),
        ),
        migrations.AlterField(
            model_name="userriskprofile",
            name="violation_count",
            field=models.PositiveIntegerField(default=0, verbose_name="违规次数"),
        ),
    ]
