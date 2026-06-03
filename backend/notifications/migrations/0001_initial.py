from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="NotificationLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("template_id", models.CharField(db_index=True, max_length=128, verbose_name="模板ID")),
                ("scene", models.CharField(db_index=True, max_length=64, verbose_name="场景")),
                ("payload", models.JSONField(blank=True, default=dict, verbose_name="发送载荷")),
                ("errcode", models.IntegerField(blank=True, db_index=True, null=True, verbose_name="错误码")),
                ("errmsg", models.CharField(blank=True, default="", max_length=255, verbose_name="错误信息")),
                ("sent_at", models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="发送时间")),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="notification_logs",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="用户",
                    ),
                ),
            ],
            options={
                "verbose_name": "订阅消息发送日志",
                "verbose_name_plural": "订阅消息发送日志",
                "db_table": "notifications_notification_log",
                "ordering": ["-sent_at", "-id"],
            },
        ),
        migrations.CreateModel(
            name="SubscribeConsent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("openid", models.CharField(db_index=True, max_length=128, verbose_name="OpenID")),
                ("template_id", models.CharField(db_index=True, max_length=128, verbose_name="模板ID")),
                ("status", models.CharField(choices=[("accept", "已接受"), ("reject", "已拒绝"), ("ban", "长期拒绝"), ("fail", "请求失败")], db_index=True, max_length=16, verbose_name="授权状态")),
                ("scene", models.CharField(db_index=True, max_length=64, verbose_name="场景")),
                ("result_payload", models.JSONField(blank=True, default=dict, verbose_name="原始结果")),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="创建时间")),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="subscribe_consents",
                        to=settings.AUTH_USER_MODEL,
                        verbose_name="用户",
                    ),
                ),
            ],
            options={
                "verbose_name": "订阅消息授权记录",
                "verbose_name_plural": "订阅消息授权记录",
                "db_table": "notifications_subscribe_consent",
                "ordering": ["-created_at", "-id"],
            },
        ),
        migrations.AddIndex(
            model_name="notificationlog",
            index=models.Index(fields=["scene", "-sent_at"], name="notilog_scene_sent_idx"),
        ),
        migrations.AddIndex(
            model_name="notificationlog",
            index=models.Index(fields=["template_id", "-sent_at"], name="notilog_tpl_sent_idx"),
        ),
        migrations.AddIndex(
            model_name="notificationlog",
            index=models.Index(fields=["user", "-sent_at"], name="notilog_user_sent_idx"),
        ),
        migrations.AddIndex(
            model_name="subscribeconsent",
            index=models.Index(fields=["user", "template_id", "-created_at"], name="subcons_user_tpl_created_idx"),
        ),
        migrations.AddIndex(
            model_name="subscribeconsent",
            index=models.Index(fields=["scene", "-created_at"], name="subcons_scene_created_idx"),
        ),
    ]
