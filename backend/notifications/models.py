from django.conf import settings
from django.db import models


class SubscribeConsent(models.Model):
    class Status(models.TextChoices):
        ACCEPT = "accept", "已接受"
        REJECT = "reject", "已拒绝"
        BAN = "ban", "长期拒绝"
        FAIL = "fail", "请求失败"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="subscribe_consents",
        db_index=True,
        verbose_name="用户",
    )
    openid = models.CharField(max_length=128, db_index=True, verbose_name="OpenID")
    template_id = models.CharField(max_length=128, db_index=True, verbose_name="模板ID")
    status = models.CharField(max_length=16, choices=Status.choices, db_index=True, verbose_name="授权状态")
    scene = models.CharField(max_length=64, db_index=True, verbose_name="场景")
    result_payload = models.JSONField(blank=True, default=dict, verbose_name="原始结果")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="创建时间")

    class Meta:
        db_table = "notifications_subscribe_consent"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["user", "template_id", "-created_at"], name="subcons_user_tpl_created_idx"),
            models.Index(fields=["scene", "-created_at"], name="subcons_scene_created_idx"),
        ]
        verbose_name = "订阅消息授权记录"
        verbose_name_plural = "订阅消息授权记录"

    def __str__(self):
        return f"consent:{self.user_id}:{self.template_id}:{self.status}"


class NotificationLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="notification_logs",
        null=True,
        blank=True,
        db_index=True,
        verbose_name="用户",
    )
    template_id = models.CharField(max_length=128, db_index=True, verbose_name="模板ID")
    scene = models.CharField(max_length=64, db_index=True, verbose_name="场景")
    payload = models.JSONField(blank=True, default=dict, verbose_name="发送载荷")
    errcode = models.IntegerField(null=True, blank=True, db_index=True, verbose_name="错误码")
    errmsg = models.CharField(max_length=255, blank=True, default="", verbose_name="错误信息")
    sent_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="发送时间")

    class Meta:
        db_table = "notifications_notification_log"
        ordering = ["-sent_at", "-id"]
        indexes = [
            models.Index(fields=["scene", "-sent_at"], name="notilog_scene_sent_idx"),
            models.Index(fields=["template_id", "-sent_at"], name="notilog_tpl_sent_idx"),
            models.Index(fields=["user", "-sent_at"], name="notilog_user_sent_idx"),
        ]
        verbose_name = "订阅消息发送日志"
        verbose_name_plural = "订阅消息发送日志"

    def __str__(self):
        return f"notify:{self.template_id}:{self.scene}:{self.errcode}"

