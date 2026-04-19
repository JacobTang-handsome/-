from django.contrib.auth.models import AbstractUser, UserManager
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _


class CustomUserManager(UserManager):
    def _create_user(self, wechat_openid, password, **extra_fields):
        if not wechat_openid:
            raise ValueError('The given wechat_openid must be set')
        user = self.model(wechat_openid=wechat_openid, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, wechat_openid, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(wechat_openid, password, **extra_fields)

    def create_superuser(self, wechat_openid, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self._create_user(wechat_openid, password, **extra_fields)


class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        TEACHER = 'teacher', '老师'
        EMPLOYER = 'employer', '雇主方'

    username = models.CharField(_('用户名'), max_length=150, blank=True, null=True)

    phone = models.CharField(
        _('手机号'),
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        help_text=_('Business-facing unique identifier that can be bound to WeChat.'),
    )
    wechat_openid = models.CharField(
        _('微信 OpenID'),
        max_length=128,
        unique=True,
        db_index=True,
        help_text=_('Unique WeChat Mini Program identifier used as the login key.'),
    )
    wechat_unionid = models.CharField(max_length=128, null=True, blank=True, db_index=True, verbose_name='微信 UnionID')
    nickname = models.CharField(max_length=150, blank=True, verbose_name='昵称')
    avatar_url = models.URLField(blank=True, verbose_name='头像地址')
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.EMPLOYER, db_index=True, verbose_name='角色')
    is_demo = models.BooleanField(default=False, db_index=True, verbose_name='是否演示账号')

    is_blacklisted = models.BooleanField(default=False, db_index=True, verbose_name='是否拉黑')
    blacklist_reason = models.CharField(max_length=255, blank=True, default='', verbose_name='拉黑原因')
    teacher_failure_streak = models.PositiveIntegerField(default=0, verbose_name='老师连续失败次数')
    teacher_freeze_until = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='冻结截止时间')
    teacher_freeze_reason = models.CharField(max_length=255, blank=True, default='', verbose_name='冻结原因')
    total_score = models.DecimalField(max_digits=10, decimal_places=2, default=0, db_index=True, verbose_name='总分')
    success_order_count = models.PositiveIntegerField(default=0, verbose_name='成功订单数')
    failed_order_count = models.PositiveIntegerField(default=0, verbose_name='失败订单数')
    rating_score_ratio = models.DecimalField(max_digits=5, decimal_places=4, default=0, verbose_name='评分得分系数')
    profile_weight_score = models.DecimalField(max_digits=6, decimal_places=2, default=0, verbose_name='资料权重分')
    response_weight_score = models.DecimalField(max_digits=6, decimal_places=2, default=0, verbose_name='响应权重分')
    auth_weight_score = models.DecimalField(max_digits=6, decimal_places=2, default=0, verbose_name='认证权重分')
    completed_order_count = models.PositiveIntegerField(default=0, verbose_name='完成订单数')
    verified_review_count = models.PositiveIntegerField(default=0, verbose_name='有效评价数')
    verified_review_avg_score = models.DecimalField(max_digits=4, decimal_places=2, default=0, verbose_name='有效评价均分')
    positive_review_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name='好评率')
    recent_active_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='最近活跃时间')
    report_confirmed_count = models.PositiveIntegerField(default=0, verbose_name='举报成立次数')
    cancel_or_fail_count = models.PositiveIntegerField(default=0, verbose_name='取消或失败次数')
    exposure_score = models.DecimalField(max_digits=8, decimal_places=2, default=0, db_index=True, verbose_name='曝光分')

    objects = CustomUserManager()

    USERNAME_FIELD = 'wechat_openid'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'users_customuser'
        verbose_name = _('用户')
        verbose_name_plural = _('用户')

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


class AdminAuditLog(models.Model):
    actor = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='admin_audit_logs',
    )
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name='admin_audit_logs')
    object_id = models.PositiveBigIntegerField(db_index=True)
    action_type = models.CharField(max_length=50, db_index=True)
    note = models.TextField(blank=True, default='')
    metadata = models.JSONField(blank=True, default=dict)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'users_admin_audit_log'
        ordering = ['-created_at', '-id']

    def __str__(self):
        return f'admin-audit:{self.action_type}:{self.content_type_id}:{self.object_id}'
