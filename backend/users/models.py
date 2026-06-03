import secrets
from decimal import Decimal

from django.conf import settings
from django.core.cache import cache
from django.contrib.auth.models import AbstractUser, UserManager
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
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
        help_text=_('可绑定微信的业务唯一标识。'),
    )
    wechat_openid = models.CharField(
        _('微信 OpenID'),
        max_length=128,
        unique=True,
        db_index=True,
        help_text=_('用于登录的小程序 OpenID。'),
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


def default_referral_commission_rate():
    return Decimal(str(getattr(settings, 'REFERRAL_DEFAULT_COMMISSION_RATE', '0.20')))


class ReferralProfile(models.Model):
    user = models.OneToOneField(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='referral_profile',
        verbose_name='用户',
    )
    invite_code = models.CharField(max_length=24, unique=True, db_index=True, verbose_name='邀请码')
    qrcode_url = models.URLField(blank=True, default='', verbose_name='小程序码地址')
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=default_referral_commission_rate,
        verbose_name='奖励比例',
    )
    is_referral_enabled = models.BooleanField(default=True, db_index=True, verbose_name='启用邀请奖励')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'users_referral_profile'
        ordering = ['-created_at']
        verbose_name = '邀请资料'
        verbose_name_plural = '邀请资料'

    def clean(self):
        max_rate = Decimal(str(getattr(settings, 'REFERRAL_MAX_COMMISSION_RATE', '0.50')))
        if self.commission_rate < Decimal('0') or self.commission_rate > max_rate:
            raise ValidationError({'commission_rate': f'commission_rate must be between 0 and {max_rate}.'})

    def save(self, *args, **kwargs):
        if not self.invite_code:
            self.invite_code = self.user.invite_code or generate_invite_code()
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'referral-profile:{self.user_id}:{self.invite_code}'


class InvitationBinding(models.Model):
    inviter = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='invitation_bindings_sent',
        db_index=True,
        verbose_name='邀请人',
    )
    invitee = models.OneToOneField(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='invitation_binding',
        verbose_name='被邀请人',
    )
    invite_code = models.CharField(max_length=24, db_index=True, verbose_name='邀请码')
    source = models.CharField(max_length=40, blank=True, default='mini_program', db_index=True, verbose_name='来源')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='绑定时间')

    class Meta:
        db_table = 'users_invitation_binding'
        ordering = ['-created_at']
        verbose_name = '邀请绑定'
        verbose_name_plural = '邀请绑定'
        constraints = [
            models.CheckConstraint(
                check=~Q(inviter=models.F('invitee')),
                name='invitation_no_self_invite',
            ),
        ]

    def clean(self):
        if self.inviter_id and self.invitee_id and self.inviter_id == self.invitee_id:
            raise ValidationError('A user cannot invite themselves.')

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f'invitation:{self.inviter_id}->{self.invitee_id}'


class UserCoupon(models.Model):
    class CouponKind(models.TextChoices):
        FREE = 'free', '全免券'
        HALF = 'half', '五折券'
        TWENTY_OFF = 'twenty_off', '八折券'

    class Scope(models.TextChoices):
        INFO_FEE = 'info_fee', '信息服务费'

    class Status(models.TextChoices):
        UNUSED = 'unused', '未使用'
        LOCKED = 'locked', '已锁定'
        USED = 'used', '已使用'
        EXPIRED = 'expired', '已过期'
        REVOKED = 'revoked', '已作废'

    class SourceType(models.TextChoices):
        SYSTEM_FIRST_100_FREE = 'system_first_100_free', '历史前100全免券'
        LAUNCH_FIRST_100_FREE = 'launch_first_100_free', '上线后前100新用户全免券'
        REFERRAL_BIND_INVITER_20OFF = 'referral_bind_inviter_20off', '邀请人绑定八折券'
        REFERRAL_BIND_INVITEE_50OFF = 'referral_bind_invitee_50off', '被邀请人绑定五折券'
        REFERRAL_FIRST_ORDER_INVITER_50OFF = 'referral_first_order_inviter_50off', '邀请人首单成交五折券'
        ADMIN_GRANT = 'admin_grant', '后台派券'

    user = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='coupons',
        db_index=True,
        verbose_name='用户',
    )
    coupon_kind = models.CharField(max_length=24, choices=CouponKind.choices, db_index=True, verbose_name='券种')
    title = models.CharField(max_length=80, default='', verbose_name='券标题')
    discount_rate = models.DecimalField(max_digits=4, decimal_places=2, verbose_name='支付比例')
    scope = models.CharField(max_length=20, choices=Scope.choices, default=Scope.INFO_FEE, db_index=True, verbose_name='适用范围')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UNUSED, db_index=True, verbose_name='状态')
    source_type = models.CharField(max_length=50, choices=SourceType.choices, db_index=True, verbose_name='来源类型')
    source_ref = models.CharField(max_length=80, default='', verbose_name='来源幂等标识')
    grant_note = models.CharField(max_length=255, blank=True, default='', verbose_name='发放备注')
    issued_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='发放时间')
    valid_from = models.DateTimeField(db_index=True, verbose_name='生效时间')
    expires_at = models.DateTimeField(db_index=True, verbose_name='过期时间')
    used_at = models.DateTimeField(null=True, blank=True, verbose_name='使用时间')
    revoked_at = models.DateTimeField(null=True, blank=True, verbose_name='作废时间')
    locked_at = models.DateTimeField(null=True, blank=True, verbose_name='锁定时间')
    related_inviter = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        related_name='coupon_related_inviter_set',
        null=True,
        blank=True,
        verbose_name='关联邀请人',
    )
    related_invitee = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.SET_NULL,
        related_name='coupon_related_invitee_set',
        null=True,
        blank=True,
        verbose_name='关联被邀请人',
    )
    related_order = models.ForeignKey(
        'transactions.MatchOrder',
        on_delete=models.SET_NULL,
        related_name='coupon_records',
        null=True,
        blank=True,
        verbose_name='关联订单',
    )
    applied_order = models.ForeignKey(
        'transactions.MatchOrder',
        on_delete=models.SET_NULL,
        related_name='applied_coupons',
        null=True,
        blank=True,
        verbose_name='使用订单',
    )
    applied_payment_order = models.ForeignKey(
        'payments.PaymentOrder',
        on_delete=models.SET_NULL,
        related_name='applied_coupons',
        null=True,
        blank=True,
        verbose_name='关联支付单',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'users_user_coupon'
        ordering = ['-issued_at', '-id']
        verbose_name = '用户优惠券'
        verbose_name_plural = '用户优惠券'
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'source_type', 'source_ref'],
                name='uniq_user_coupon_source_ref',
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'status', 'expires_at'], name='usercoupon_user_status_exp'),
            models.Index(fields=['scope', 'status', 'expires_at'], name='usercoupon_scope_status_exp'),
        ]

    def __str__(self):
        return f'coupon:{self.user_id}:{self.coupon_kind}:{self.status}'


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
        verbose_name='老师用户',
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True, verbose_name='状态')
    trigger_reason = models.CharField(max_length=50, default='unknown', db_index=True, verbose_name='触发原因')
    scheduled_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='计划时间')
    started_at = models.DateTimeField(null=True, blank=True, verbose_name='开始时间')
    finished_at = models.DateTimeField(null=True, blank=True, verbose_name='结束时间')
    attempts = models.PositiveIntegerField(default=0, verbose_name='尝试次数')

    class Meta:
        db_table = 'users_teacher_score_refresh_job'
        ordering = ['scheduled_at', 'id']
        verbose_name = '老师评分刷新任务'
        verbose_name_plural = '老师评分刷新任务'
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
        verbose_name='操作人',
    )
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name='admin_audit_logs', verbose_name='对象类型')
    object_id = models.PositiveBigIntegerField(db_index=True, verbose_name='对象 ID')
    action_type = models.CharField(max_length=50, db_index=True, verbose_name='操作类型')
    note = models.TextField(blank=True, default='', verbose_name='备注')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='附加数据')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='创建时间')

    class Meta:
        db_table = 'users_admin_audit_log'
        ordering = ['-created_at', '-id']
        verbose_name = '后台操作日志'
        verbose_name_plural = '后台操作日志'

    def __str__(self):
        return f'admin-audit:{self.action_type}:{self.content_type_id}:{self.object_id}'


class PlatformSettings(models.Model):
    class ChsiVerificationMode(models.TextChoices):
        DISABLED = 'disabled', '关闭'
        MOCK = 'mock', '模拟校验'
        REMOTE = 'remote', '远程校验'

    singleton_key = models.PositiveSmallIntegerField(default=1, unique=True, editable=False, verbose_name='单例键')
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
        verbose_name='旧学历校验模式',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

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
        PHONE = 'phone', '手机号'
        WECHAT_MP = 'wechat_mp', '微信小程序'

    user = models.ForeignKey(
        'users.CustomUser',
        on_delete=models.CASCADE,
        related_name='login_bindings',
        verbose_name='用户',
    )
    provider = models.CharField(max_length=20, choices=Provider.choices, db_index=True, verbose_name='登录方式')
    identifier = models.CharField(max_length=191, db_index=True, verbose_name='登录标识')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='附加数据')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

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
        LOGIN = 'login', '登录'
        BIND = 'bind', '绑定'

    phone = models.CharField(max_length=20, db_index=True, verbose_name='手机号')
    purpose = models.CharField(max_length=20, choices=Purpose.choices, db_index=True, verbose_name='用途')
    code_hash = models.CharField(max_length=128, verbose_name='验证码哈希')
    expires_at = models.DateTimeField(db_index=True, verbose_name='过期时间')
    consumed_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='使用时间')
    attempt_count = models.PositiveIntegerField(default=0, verbose_name='尝试次数')
    send_count = models.PositiveIntegerField(default=1, verbose_name='发送次数')
    last_sent_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='最近发送时间')
    metadata = models.JSONField(blank=True, default=dict, verbose_name='附加数据')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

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
        PENDING = 'pending', '待处理'
        APPROVED = 'approved', '已通过'
        REJECTED = 'rejected', '已拒绝'

    trace_id = models.CharField(max_length=128, unique=True, db_index=True, verbose_name='微信 trace id')
    media_url = models.URLField(max_length=1000, verbose_name='媒体地址')
    openid = models.CharField(max_length=128, db_index=True, verbose_name='提交人微信 OpenID')
    scene = models.PositiveIntegerField(default=2, db_index=True, verbose_name='审核场景')
    target_type = models.CharField(max_length=32, blank=True, default='', db_index=True, verbose_name='业务类型')
    target_id = models.CharField(max_length=64, blank=True, default='', db_index=True, verbose_name='业务 ID')
    audit_status = models.CharField(
        max_length=20,
        choices=AuditStatus.choices,
        default=AuditStatus.PENDING,
        db_index=True,
        verbose_name='审核状态',
    )
    err_msg = models.CharField(max_length=255, blank=True, default='', verbose_name='审核错误信息')
    label = models.CharField(max_length=64, blank=True, default='', db_index=True, verbose_name='命中标签')
    callback_payload = models.JSONField(blank=True, default=dict, verbose_name='最新回调数据')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'users_media_audit_record'
        verbose_name = '媒体审核记录'
        verbose_name_plural = '媒体审核记录'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['audit_status', '-created_at'], name='umedia_status_created_idx'),
            models.Index(fields=['openid', '-created_at'], name='umedia_openid_created_idx'),
            models.Index(fields=['target_type', 'target_id'], name='umedia_target_lookup_idx'),
        ]

    def __str__(self):
        return f'{self.trace_id}:{self.audit_status}'
