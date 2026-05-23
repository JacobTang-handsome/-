import secrets

from django.core.cache import cache
from django.contrib.auth.models import AbstractUser, UserManager
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _


def generate_invite_code():
    return secrets.token_urlsafe(9).replace('-', '').replace('_', '')[:10]


class CustomUserManager(UserManager):
    def _generate_internal_wechat_openid(self, phone=''):
        suffix = ''.join(ch for ch in str(phone or '') if ch.isdigit())[-4:]
        random_part = secrets.token_hex(8)
        if suffix:
            return f'internal_{suffix}_{random_part}'
        return f'internal_{random_part}'

    def _create_user(self, wechat_openid=None, password=None, **extra_fields):
        if not wechat_openid:
            wechat_openid = self._generate_internal_wechat_openid(extra_fields.get('phone'))
        user = self.model(wechat_openid=wechat_openid, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, wechat_openid=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(wechat_openid, password, **extra_fields)

    def create_superuser(self, wechat_openid=None, password=None, **extra_fields):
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
    manual_review_required = models.BooleanField(default=False, db_index=True, verbose_name='需要人工审核')
    manual_review_reason = models.CharField(max_length=255, blank=True, default='', verbose_name='人工审核原因')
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
    invite_code = models.CharField(max_length=24, unique=True, null=True, blank=True, db_index=True, verbose_name='邀请码')
    referred_by = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='referred_users',
        verbose_name='邀请人',
    )
    referred_at = models.DateTimeField(null=True, blank=True, verbose_name='被邀请时间')

    objects = CustomUserManager()

    USERNAME_FIELD = 'wechat_openid'
    REQUIRED_FIELDS = []

    class Meta:
        db_table = 'users_customuser'
        verbose_name = _('用户')
        verbose_name_plural = _('用户')

    def __str__(self):
        return self.nickname or self.phone or self.wechat_openid

    def save(self, *args, **kwargs):
        if not self.invite_code:
            self.invite_code = generate_invite_code()
        return super().save(*args, **kwargs)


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


class PlatformSettings(models.Model):
    class ChsiVerificationMode(models.TextChoices):
        DISABLED = 'disabled', 'Disabled'
        MOCK = 'mock', 'Mock'
        REMOTE = 'remote', 'Remote'

    singleton_key = models.PositiveSmallIntegerField(default=1, unique=True, editable=False)
    enable_phone_login = models.BooleanField(default=False, verbose_name='开放手机号验证码登录')
    enable_wechat_login = models.BooleanField(default=True, verbose_name='开放微信登录')
    enable_guest_mode = models.BooleanField(default=True, verbose_name='允许游客模式')
    enable_example_mode = models.BooleanField(default=False, verbose_name='开放示例/案例模式')
    allow_teacher_publish_without_complete_profile = models.BooleanField(
        default=False,
        verbose_name='老师资料未完成时允许发帖',
    )
    allow_employer_publish_without_complete_profile = models.BooleanField(
        default=False,
        verbose_name='家长/学生资料未完成时允许发帖',
    )
    require_post_review = models.BooleanField(default=True, verbose_name='发帖需要审核')
    demo_accounts_read_only = models.BooleanField(default=True, verbose_name='演示账号/内容只读')
    enable_teacher_freeze_rule = models.BooleanField(default=True, verbose_name='启用老师冻结机制')
    chsi_verification_mode = models.CharField(
        max_length=20,
        choices=ChsiVerificationMode.choices,
        default=ChsiVerificationMode.DISABLED,
        verbose_name='学信网校验模式',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users_platform_settings'
        verbose_name = '平台配置'
        verbose_name_plural = '平台配置'

    def save(self, *args, **kwargs):
        self.singleton_key = 1
        result = super().save(*args, **kwargs)
        cache.delete('users:platform-settings:singleton')
        return result

    def __str__(self):
        return '平台配置'


class UserLoginBinding(models.Model):
    class Provider(models.TextChoices):
        PHONE = 'phone', 'Phone'
        WECHAT_MP = 'wechat_mp', 'WeChat Mini Program'

    user = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='login_bindings',
    )
    provider = models.CharField(max_length=20, choices=Provider.choices, db_index=True)
    identifier = models.CharField(max_length=191, db_index=True)
    metadata = models.JSONField(blank=True, default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users_login_binding'
        verbose_name = '登录绑定'
        verbose_name_plural = '登录绑定'
        constraints = [
            models.UniqueConstraint(fields=['provider', 'identifier'], name='uniq_login_binding_provider_identifier'),
        ]
        indexes = [
            models.Index(fields=['user', 'provider'], name='ulogin_user_prov_idx'),
        ]

    def __str__(self):
        return f'{self.provider}:{self.identifier}'


class PhoneVerificationCode(models.Model):
    class Purpose(models.TextChoices):
        LOGIN = 'login', 'Login'
        BIND = 'bind', 'Bind'

    phone = models.CharField(max_length=20, db_index=True)
    purpose = models.CharField(max_length=20, choices=Purpose.choices, db_index=True)
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField(db_index=True)
    consumed_at = models.DateTimeField(null=True, blank=True, db_index=True)
    attempt_count = models.PositiveIntegerField(default=0)
    send_count = models.PositiveIntegerField(default=1)
    last_sent_at = models.DateTimeField(auto_now_add=True, db_index=True)
    metadata = models.JSONField(blank=True, default=dict)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users_phone_verification_code'
        verbose_name = '手机验证码'
        verbose_name_plural = '手机验证码'
        indexes = [
            models.Index(fields=['phone', 'purpose', '-created_at'], name='uphone_code_ppc_idx'),
        ]

    def __str__(self):
        return f'{self.phone}:{self.purpose}:{self.created_at:%Y-%m-%d %H:%M:%S}'


class MediaAuditRecord(models.Model):
    class AuditStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'

    trace_id = models.CharField(max_length=128, unique=True, db_index=True, verbose_name='WeChat trace id')
    media_url = models.URLField(max_length=1000, verbose_name='Media URL')
    openid = models.CharField(max_length=128, db_index=True, verbose_name='Submitter WeChat OpenID')
    scene = models.PositiveIntegerField(default=2, db_index=True, verbose_name='Audit scene')
    target_type = models.CharField(max_length=32, blank=True, default='', db_index=True, verbose_name='Target type')
    target_id = models.CharField(max_length=64, blank=True, default='', db_index=True, verbose_name='Target id')
    audit_status = models.CharField(
        max_length=20,
        choices=AuditStatus.choices,
        default=AuditStatus.PENDING,
        db_index=True,
        verbose_name='Audit status',
    )
    err_msg = models.CharField(max_length=255, blank=True, default='', verbose_name='Audit error message')
    label = models.CharField(max_length=64, blank=True, default='', db_index=True, verbose_name='Hit label')
    callback_payload = models.JSONField(blank=True, default=dict, verbose_name='Latest callback payload')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='Created at')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Updated at')

    class Meta:
        db_table = 'users_media_audit_record'
        verbose_name = 'Media audit record'
        verbose_name_plural = 'Media audit records'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['audit_status', '-created_at'], name='umedia_status_created_idx'),
            models.Index(fields=['openid', '-created_at'], name='umedia_openid_created_idx'),
            models.Index(fields=['target_type', 'target_id'], name='umedia_target_lookup_idx'),
        ]

    def __str__(self):
        return f'{self.trace_id}:{self.audit_status}'
