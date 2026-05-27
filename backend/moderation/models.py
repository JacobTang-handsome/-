from django.conf import settings
from django.db import models


class ModerationRecord(models.Model):
    class Result(models.TextChoices):
        PASS = "pass", "通过"
        REVIEW = "review", "待复核"
        BLOCK = "block", "拦截"

    class RiskLevel(models.TextChoices):
        LOW = "low", "低"
        MEDIUM = "medium", "中"
        HIGH = "high", "高"

    class ManualStatus(models.TextChoices):
        NONE = "none", "无需处理"
        PENDING = "pending", "待处理"
        APPROVED = "approved", "已通过"
        REJECTED = "rejected", "已拒绝"
        FALSE_POSITIVE = "false_positive", "误判"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="moderation_records",
        null=True,
        blank=True,
        db_index=True,
        verbose_name="用户",
    )
    content_type = models.CharField(max_length=64, db_index=True, verbose_name="内容类型")
    object_id = models.CharField(max_length=64, blank=True, default="", db_index=True, verbose_name="业务对象 ID")
    raw_text = models.TextField(blank=True, default="", verbose_name="原始文本")
    normalized_text = models.TextField(blank=True, default="", verbose_name="规范化文本")
    result = models.CharField(max_length=12, choices=Result.choices, db_index=True, verbose_name="审核结果")
    risk_level = models.CharField(max_length=12, choices=RiskLevel.choices, default=RiskLevel.LOW, db_index=True, verbose_name="风险等级")
    risk_score_delta = models.IntegerField(default=0, verbose_name="风险分变化")
    risk_tags = models.JSONField(default=list, blank=True, verbose_name="风险标签")
    matched_rules = models.JSONField(default=list, blank=True, verbose_name="命中规则")
    matched_keywords = models.JSONField(default=list, blank=True, verbose_name="命中关键词")
    contact_type = models.CharField(max_length=32, blank=True, default="", db_index=True, verbose_name="联系方式类型")
    contact_leakage = models.BooleanField(default=False, db_index=True, verbose_name="疑似泄露联系方式")
    content_violation = models.BooleanField(default=False, db_index=True, verbose_name="内容违规")
    reason = models.CharField(max_length=255, blank=True, default="", verbose_name="原因")
    message = models.CharField(max_length=255, blank=True, default="", verbose_name="提示信息")
    pending_payload = models.JSONField(default=dict, blank=True, verbose_name="待审核数据")
    manual_status = models.CharField(
        max_length=20,
        choices=ManualStatus.choices,
        default=ManualStatus.NONE,
        db_index=True,
        verbose_name="人工处理状态",
    )
    manual_reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="moderation_reviews",
        null=True,
        blank=True,
        verbose_name="人工审核人",
    )
    manual_note = models.TextField(blank=True, default="", verbose_name="人工备注")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        db_table = "moderation_record"
        verbose_name = "内容审核记录"
        verbose_name_plural = "内容审核记录"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["result", "manual_status", "-created_at"], name="modrec_result_manual_created"),
            models.Index(fields=["content_type", "object_id"], name="modrec_target_idx"),
            models.Index(fields=["user", "-created_at"], name="modrec_user_created_idx"),
        ]

    def __str__(self):
        return f"{self.content_type}:{self.result}:{self.pk}"


class UserRiskProfile(models.Model):
    class RiskLevel(models.TextChoices):
        NORMAL = "normal", "正常"
        LOW = "low", "低"
        MEDIUM = "medium", "中"
        HIGH = "high", "高"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="risk_profile",
        db_index=True,
        verbose_name="用户",
    )
    score = models.IntegerField(default=0, db_index=True, verbose_name="风险分")
    level = models.CharField(max_length=16, choices=RiskLevel.choices, default=RiskLevel.NORMAL, db_index=True, verbose_name="风险等级")
    violation_count = models.PositiveIntegerField(default=0, verbose_name="违规次数")
    review_count = models.PositiveIntegerField(default=0, verbose_name="审核次数")
    restriction = models.CharField(max_length=64, blank=True, default="", db_index=True, verbose_name="限制状态")
    restriction_reason = models.CharField(max_length=255, blank=True, default="", verbose_name="限制原因")
    restricted_until = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name="限制截止时间")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        db_table = "moderation_user_risk_profile"
        verbose_name = "用户风险档案"
        verbose_name_plural = "用户风险档案"
        ordering = ["-score", "-updated_at"]

    def __str__(self):
        return f"{self.user_id}:{self.score}:{self.level}"


class ModerationWhitelist(models.Model):
    class WhitelistType(models.TextChoices):
        DOMAIN = "domain", "域名"
        URL = "url", "链接"
        KEYWORD = "keyword", "关键词"
        EMAIL_DOMAIN = "email_domain", "邮箱域名"

    whitelist_type = models.CharField(max_length=24, choices=WhitelistType.choices, db_index=True, verbose_name="白名单类型")
    value = models.CharField(max_length=255, db_index=True, verbose_name="内容")
    content_type = models.CharField(max_length=64, blank=True, default="", db_index=True, verbose_name="内容类型")
    note = models.CharField(max_length=255, blank=True, default="", verbose_name="备注")
    is_active = models.BooleanField(default=True, db_index=True, verbose_name="是否启用")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        db_table = "moderation_whitelist"
        verbose_name = "审核白名单"
        verbose_name_plural = "审核白名单"
        constraints = [
            models.UniqueConstraint(fields=["whitelist_type", "value", "content_type"], name="uniq_moderation_whitelist"),
        ]

    def __str__(self):
        return f"{self.whitelist_type}:{self.value}"
