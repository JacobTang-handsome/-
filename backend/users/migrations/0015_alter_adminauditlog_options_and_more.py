import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0014_alter_invitationbinding_options_and_more"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="adminauditlog",
            options={"ordering": ["-created_at", "-id"], "verbose_name": "后台操作日志", "verbose_name_plural": "后台操作日志"},
        ),
        migrations.AlterModelOptions(
            name="teacherscorerefreshjob",
            options={"ordering": ["scheduled_at", "id"], "verbose_name": "老师评分刷新任务", "verbose_name_plural": "老师评分刷新任务"},
        ),
        migrations.AlterModelOptions(
            name="mediaauditrecord",
            options={
                "ordering": ["-created_at"],
                "verbose_name": "媒体审核记录",
                "verbose_name_plural": "媒体审核记录",
            },
        ),
        migrations.AlterField(
            model_name="adminauditlog",
            name="action_type",
            field=models.CharField(db_index=True, max_length=50, verbose_name="操作类型"),
        ),
        migrations.AlterField(
            model_name="adminauditlog",
            name="actor",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="admin_audit_logs", to=settings.AUTH_USER_MODEL, verbose_name="操作人"),
        ),
        migrations.AlterField(
            model_name="adminauditlog",
            name="content_type",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="admin_audit_logs", to="contenttypes.contenttype", verbose_name="对象类型"),
        ),
        migrations.AlterField(
            model_name="adminauditlog",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="adminauditlog",
            name="metadata",
            field=models.JSONField(blank=True, default=dict, verbose_name="附加数据"),
        ),
        migrations.AlterField(
            model_name="adminauditlog",
            name="note",
            field=models.TextField(blank=True, default="", verbose_name="备注"),
        ),
        migrations.AlterField(
            model_name="adminauditlog",
            name="object_id",
            field=models.PositiveBigIntegerField(db_index=True, verbose_name="对象 ID"),
        ),
        migrations.AlterField(
            model_name="customuser",
            name="phone",
            field=models.CharField(blank=True, db_index=True, help_text="可绑定微信的业务唯一标识。", max_length=20, null=True, unique=True, verbose_name="手机号"),
        ),
        migrations.AlterField(
            model_name="customuser",
            name="wechat_openid",
            field=models.CharField(db_index=True, help_text="用于登录的小程序 OpenID。", max_length=128, unique=True, verbose_name="微信 OpenID"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="audit_status",
            field=models.CharField(choices=[("pending", "待处理"), ("approved", "已通过"), ("rejected", "已拒绝")], db_index=True, default="pending", max_length=20, verbose_name="审核状态"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="callback_payload",
            field=models.JSONField(blank=True, default=dict, verbose_name="最新回调数据"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="err_msg",
            field=models.CharField(blank=True, default="", max_length=255, verbose_name="审核错误信息"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="label",
            field=models.CharField(blank=True, db_index=True, default="", max_length=64, verbose_name="命中标签"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="media_url",
            field=models.URLField(max_length=1000, verbose_name="媒体地址"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="openid",
            field=models.CharField(db_index=True, max_length=128, verbose_name="提交人微信 OpenID"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="scene",
            field=models.PositiveIntegerField(db_index=True, default=2, verbose_name="审核场景"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="target_id",
            field=models.CharField(blank=True, db_index=True, default="", max_length=64, verbose_name="业务 ID"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="target_type",
            field=models.CharField(blank=True, db_index=True, default="", max_length=32, verbose_name="业务类型"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="trace_id",
            field=models.CharField(db_index=True, max_length=128, unique=True, verbose_name="微信 trace id"),
        ),
        migrations.AlterField(
            model_name="mediaauditrecord",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, verbose_name="更新时间"),
        ),
        migrations.AlterField(
            model_name="phoneverificationcode",
            name="attempt_count",
            field=models.PositiveIntegerField(default=0, verbose_name="尝试次数"),
        ),
        migrations.AlterField(
            model_name="phoneverificationcode",
            name="code_hash",
            field=models.CharField(max_length=128, verbose_name="验证码哈希"),
        ),
        migrations.AlterField(
            model_name="phoneverificationcode",
            name="consumed_at",
            field=models.DateTimeField(blank=True, db_index=True, null=True, verbose_name="使用时间"),
        ),
        migrations.AlterField(
            model_name="phoneverificationcode",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="phoneverificationcode",
            name="expires_at",
            field=models.DateTimeField(db_index=True, verbose_name="过期时间"),
        ),
        migrations.AlterField(
            model_name="phoneverificationcode",
            name="last_sent_at",
            field=models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="最近发送时间"),
        ),
        migrations.AlterField(
            model_name="phoneverificationcode",
            name="metadata",
            field=models.JSONField(blank=True, default=dict, verbose_name="附加数据"),
        ),
        migrations.AlterField(
            model_name="phoneverificationcode",
            name="phone",
            field=models.CharField(db_index=True, max_length=20, verbose_name="手机号"),
        ),
        migrations.AlterField(
            model_name="phoneverificationcode",
            name="purpose",
            field=models.CharField(choices=[("login", "登录"), ("bind", "绑定")], db_index=True, max_length=20, verbose_name="用途"),
        ),
        migrations.AlterField(
            model_name="phoneverificationcode",
            name="send_count",
            field=models.PositiveIntegerField(default=1, verbose_name="发送次数"),
        ),
        migrations.AlterField(
            model_name="phoneverificationcode",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, verbose_name="更新时间"),
        ),
        migrations.AlterField(
            model_name="platformsettings",
            name="chsi_verification_mode",
            field=models.CharField(choices=[("disabled", "关闭"), ("mock", "模拟校验"), ("remote", "远程校验")], default="disabled", max_length=20, verbose_name="学信网校验模式"),
        ),
        migrations.AlterField(
            model_name="platformsettings",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="platformsettings",
            name="singleton_key",
            field=models.PositiveSmallIntegerField(default=1, editable=False, unique=True, verbose_name="单例键"),
        ),
        migrations.AlterField(
            model_name="platformsettings",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, verbose_name="更新时间"),
        ),
        migrations.AlterField(
            model_name="teacherscorerefreshjob",
            name="attempts",
            field=models.PositiveIntegerField(default=0, verbose_name="尝试次数"),
        ),
        migrations.AlterField(
            model_name="teacherscorerefreshjob",
            name="finished_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="结束时间"),
        ),
        migrations.AlterField(
            model_name="teacherscorerefreshjob",
            name="scheduled_at",
            field=models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="计划时间"),
        ),
        migrations.AlterField(
            model_name="teacherscorerefreshjob",
            name="started_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="开始时间"),
        ),
        migrations.AlterField(
            model_name="teacherscorerefreshjob",
            name="status",
            field=models.CharField(choices=[("pending", "待处理"), ("processing", "处理中"), ("completed", "已完成"), ("failed", "失败")], db_index=True, default="pending", max_length=20, verbose_name="状态"),
        ),
        migrations.AlterField(
            model_name="teacherscorerefreshjob",
            name="teacher_user",
            field=models.ForeignKey(db_index=True, on_delete=django.db.models.deletion.CASCADE, related_name="teacher_score_refresh_jobs", to=settings.AUTH_USER_MODEL, verbose_name="老师用户"),
        ),
        migrations.AlterField(
            model_name="teacherscorerefreshjob",
            name="trigger_reason",
            field=models.CharField(db_index=True, default="unknown", max_length=50, verbose_name="触发原因"),
        ),
        migrations.AlterField(
            model_name="userloginbinding",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="userloginbinding",
            name="identifier",
            field=models.CharField(db_index=True, max_length=191, verbose_name="登录标识"),
        ),
        migrations.AlterField(
            model_name="userloginbinding",
            name="metadata",
            field=models.JSONField(blank=True, default=dict, verbose_name="附加数据"),
        ),
        migrations.AlterField(
            model_name="userloginbinding",
            name="provider",
            field=models.CharField(choices=[("phone", "手机号"), ("wechat_mp", "微信小程序")], db_index=True, max_length=20, verbose_name="登录方式"),
        ),
        migrations.AlterField(
            model_name="userloginbinding",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, verbose_name="更新时间"),
        ),
        migrations.AlterField(
            model_name="userloginbinding",
            name="user",
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="login_bindings", to=settings.AUTH_USER_MODEL, verbose_name="用户"),
        ),
    ]
