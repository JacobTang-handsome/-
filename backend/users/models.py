from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _


class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        TEACHER = 'teacher', '老师'
        EMPLOYER = 'employer', '雇主方'

    username = models.CharField(_('username'), max_length=150, blank=True, null=True)

    phone = models.CharField(
        _('phone'),
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        help_text=_('Business-facing unique identifier that can be bound to WeChat.'),
    )
    wechat_openid = models.CharField(
        _('WeChat openid'),
        max_length=128,
        unique=True,
        db_index=True,
        help_text=_('Unique WeChat Mini Program identifier used as the login key.'),
    )
    wechat_unionid = models.CharField(max_length=128, null=True, blank=True, db_index=True)
    nickname = models.CharField(max_length=150, blank=True)
    avatar_url = models.URLField(blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.EMPLOYER, db_index=True)
    is_demo = models.BooleanField(default=False, db_index=True)

    is_blacklisted = models.BooleanField(default=False, db_index=True)
    blacklist_reason = models.CharField(max_length=255, blank=True, default='')
    teacher_failure_streak = models.PositiveIntegerField(default=0)
    teacher_freeze_until = models.DateTimeField(null=True, blank=True, db_index=True)
    teacher_freeze_reason = models.CharField(max_length=255, blank=True, default='')
    total_score = models.DecimalField(max_digits=10, decimal_places=2, default=0, db_index=True)
    success_order_count = models.PositiveIntegerField(default=0)
    failed_order_count = models.PositiveIntegerField(default=0)
    rating_score_ratio = models.DecimalField(max_digits=5, decimal_places=4, default=0)
    profile_weight_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    response_weight_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    auth_weight_score = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    completed_order_count = models.PositiveIntegerField(default=0)
    verified_review_count = models.PositiveIntegerField(default=0)
    verified_review_avg_score = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    positive_review_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    recent_active_at = models.DateTimeField(null=True, blank=True, db_index=True)
    report_confirmed_count = models.PositiveIntegerField(default=0)
    cancel_or_fail_count = models.PositiveIntegerField(default=0)
    exposure_score = models.DecimalField(max_digits=8, decimal_places=2, default=0, db_index=True)

    USERNAME_FIELD = 'wechat_openid'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'users_customuser'
        verbose_name = _('user')
        verbose_name_plural = _('users')

    def __str__(self):
        return self.nickname or self.phone or self.wechat_openid


class TeacherScoreRefreshJob(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', '待处理'
        PROCESSING = 'processing', '处理中'
        COMPLETED = 'completed', '已完成'
        FAILED = 'failed', '失败'

    teacher_user = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='teacher_score_refresh_jobs',
        db_index=True,
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    trigger_reason = models.CharField(max_length=50, default='unknown', db_index=True)
    scheduled_at = models.DateTimeField(auto_now_add=True, db_index=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'users_teacher_score_refresh_job'
        ordering = ['scheduled_at', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['teacher_user'],
                condition=Q(status__in=['pending', 'processing']),
                name='uniq_open_teacher_score_job',
            ),
        ]

    def __str__(self):
        return f'teacher-score-job:{self.teacher_user_id}:{self.status}'
