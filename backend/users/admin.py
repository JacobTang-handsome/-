from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from .admin_audit import create_admin_audit_log
from .models import (
    AdminAuditLog,
    CustomUser,
    InvitationBinding,
    PhoneVerificationCode,
    PlatformSettings,
    ReferralProfile,
    TeacherScoreRefreshJob,
    UserLoginBinding,
    UserCoupon,
)


class UserLoginBindingInline(admin.TabularInline):
    model = UserLoginBinding
    extra = 0
    fields = ('provider', 'identifier', 'metadata', 'created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin):
    actions = ['mark_manual_review_required', 'clear_manual_review_required', 'blacklist_users']
    ordering = ('-date_joined',)
    list_display = ('wechat_openid', 'phone', 'nickname', 'role', 'invite_code', 'referred_by', 'total_score', 'manual_review_required', 'is_blacklisted', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active', 'is_blacklisted', 'manual_review_required')
    search_fields = (
        'wechat_openid',
        'phone',
        'nickname',
        'wechat_unionid',
        'invite_code',
        'referred_by__wechat_openid',
        'referred_by__phone',
        'referred_by__nickname',
        'referred_by__invite_code',
    )
    inlines = [UserLoginBindingInline]
    fieldsets = (
        (None, {'fields': ('wechat_openid', 'password')}),
        (_('个人信息'), {'fields': ('username', 'phone', 'nickname', 'avatar_url', 'wechat_unionid', 'is_demo')}),
        (_('推荐关系'), {'fields': ('invite_code', 'referred_by', 'referred_at')}),
        (
            _('排序与风控'),
            {
                'fields': (
                    'role',
                    'total_score',
                    'success_order_count',
                    'failed_order_count',
                    'rating_score_ratio',
                    'auth_weight_score',
                    'response_weight_score',
                    'profile_weight_score',
                    'teacher_failure_streak',
                    'teacher_freeze_until',
                    'teacher_freeze_reason',
                    'manual_review_required',
                    'manual_review_reason',
                    'is_blacklisted',
                    'blacklist_reason',
                )
            },
        ),
        (_('权限设置'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('时间信息'), {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': ('wechat_openid', 'phone', 'password1', 'password2'),
            },
        ),
    )

    @admin.action(description='设为人工审核')
    def mark_manual_review_required(self, request, queryset):
        count = 0
        for user in queryset:
            user.manual_review_required = True
            user.manual_review_reason = '后台标记需要人工审核'
            user.save(update_fields=['manual_review_required', 'manual_review_reason'])
            create_admin_audit_log(actor=request.user, obj=user, action_type='mark_user_manual_review', note=user.manual_review_reason)
            count += 1
        self.message_user(request, f'已标记 {count} 个用户需要人工审核。')

    @admin.action(description='解除人工审核')
    def clear_manual_review_required(self, request, queryset):
        count = 0
        for user in queryset:
            user.manual_review_required = False
            user.manual_review_reason = ''
            user.save(update_fields=['manual_review_required', 'manual_review_reason'])
            create_admin_audit_log(actor=request.user, obj=user, action_type='clear_user_manual_review', note='后台解除人工审核')
            count += 1
        self.message_user(request, f'已解除 {count} 个用户的人工审核标记。')

    @admin.action(description='拉黑用户')
    def blacklist_users(self, request, queryset):
        count = 0
        for user in queryset:
            user.is_blacklisted = True
            user.blacklist_reason = user.blacklist_reason or '后台拉黑'
            user.save(update_fields=['is_blacklisted', 'blacklist_reason'])
            create_admin_audit_log(actor=request.user, obj=user, action_type='blacklist_user', note=user.blacklist_reason)
            count += 1
        self.message_user(request, f'已拉黑 {count} 个用户。')


@admin.register(TeacherScoreRefreshJob)
class TeacherScoreRefreshJobAdmin(admin.ModelAdmin):
    list_display = ('id', 'teacher_user', 'status', 'trigger_reason', 'scheduled_at', 'attempts')
    list_filter = ('status', 'trigger_reason')
    search_fields = ('teacher_user__nickname', 'teacher_user__phone', 'teacher_user__wechat_openid')
    ordering = ('-scheduled_at', '-id')
    list_per_page = 20


@admin.register(ReferralProfile)
class ReferralProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'invite_code', 'commission_rate', 'is_referral_enabled', 'qrcode_url', 'updated_at')
    list_filter = ('is_referral_enabled',)
    search_fields = ('invite_code', 'user__phone', 'user__nickname', 'user__wechat_openid')
    raw_id_fields = ('user',)
    readonly_fields = ('invite_code', 'qrcode_url', 'created_at', 'updated_at')
    fields = ('user', 'invite_code', 'qrcode_url', 'commission_rate', 'is_referral_enabled', 'created_at', 'updated_at')
    list_per_page = 20

    def save_model(self, request, obj, form, change):
        old = None
        if change and obj.pk:
            old = ReferralProfile.objects.filter(pk=obj.pk).first()
        super().save_model(request, obj, form, change)
        if not change or not old:
            return
        metadata = {}
        if old.commission_rate != obj.commission_rate:
            metadata['commission_rate'] = {'from': str(old.commission_rate), 'to': str(obj.commission_rate)}
        if old.is_referral_enabled != obj.is_referral_enabled:
            metadata['is_referral_enabled'] = {'from': old.is_referral_enabled, 'to': obj.is_referral_enabled}
        if metadata:
            create_admin_audit_log(
                actor=request.user,
                obj=obj,
                action_type='update_referral_profile',
                note='后台更新邀请资料。',
                metadata=metadata,
            )


@admin.register(InvitationBinding)
class InvitationBindingAdmin(admin.ModelAdmin):
    list_display = ('id', 'inviter', 'invitee', 'invite_code', 'source', 'created_at')
    list_filter = ('source',)
    search_fields = (
        'invite_code',
        'inviter__phone',
        'inviter__nickname',
        'inviter__wechat_openid',
        'invitee__phone',
        'invitee__nickname',
        'invitee__wechat_openid',
    )
    raw_id_fields = ('inviter', 'invitee')
    readonly_fields = ('inviter', 'invitee', 'invite_code', 'source', 'created_at')
    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(UserCoupon)
class UserCouponAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'coupon_kind', 'status', 'source_type', 'expires_at', 'used_at', 'issued_at')
    list_filter = ('coupon_kind', 'status', 'scope', 'source_type')
    search_fields = ('user__phone', 'user__nickname', 'user__wechat_openid', 'source_ref', 'grant_note')
    raw_id_fields = ('user', 'related_inviter', 'related_invitee', 'related_order', 'applied_order', 'applied_payment_order')
    readonly_fields = ('issued_at', 'valid_from', 'expires_at', 'used_at', 'revoked_at', 'locked_at', 'created_at', 'updated_at')
    list_per_page = 20


@admin.register(AdminAuditLog)
class AdminAuditLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'actor', 'content_type', 'object_id', 'action_type', 'created_at')
    list_filter = ('action_type', 'content_type')
    search_fields = ('actor__nickname', 'actor__phone', 'note')
    readonly_fields = ('actor', 'content_type', 'object_id', 'action_type', 'note', 'metadata', 'created_at')
    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlatformSettings)
class PlatformSettingsAdmin(admin.ModelAdmin):
    list_display = (
        'enable_phone_login',
        'enable_wechat_login',
        'enable_guest_mode',
        'enable_example_mode',
        'require_post_review',
        'demo_accounts_read_only',
        'enable_teacher_freeze_rule',
        'updated_at',
    )
    readonly_fields = ('singleton_key', 'created_at', 'updated_at')
    fieldsets = (
        (
            '登录与展示',
            {
                'fields': (
                    'enable_phone_login',
                    'enable_wechat_login',
                    'enable_guest_mode',
                    'enable_example_mode',
                )
            },
        ),
        (
            '发帖与风控',
            {
                'fields': (
                    'allow_teacher_publish_without_complete_profile',
                    'allow_employer_publish_without_complete_profile',
                    'require_post_review',
                    'demo_accounts_read_only',
                    'enable_teacher_freeze_rule',
                )
            },
        ),
        ('元数据', {'fields': ('singleton_key', 'created_at', 'updated_at')}),
    )

    def has_add_permission(self, request):
        return not PlatformSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj = PlatformSettings.objects.order_by('singleton_key').first()
        if obj:
            return redirect(reverse('admin:users_platformsettings_change', args=[obj.id]))
        return super().changelist_view(request, extra_context=extra_context)


@admin.register(PhoneVerificationCode)
class PhoneVerificationCodeAdmin(admin.ModelAdmin):
    list_display = ('phone', 'purpose', 'expires_at', 'consumed_at', 'attempt_count', 'send_count', 'created_at')
    list_filter = ('purpose', 'consumed_at')
    search_fields = ('phone',)
    readonly_fields = (
        'phone',
        'purpose',
        'code_hash',
        'expires_at',
        'consumed_at',
        'attempt_count',
        'send_count',
        'last_sent_at',
        'metadata',
        'created_at',
        'updated_at',
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(UserLoginBinding)
class UserLoginBindingAdmin(admin.ModelAdmin):
    list_display = ('provider', 'identifier', 'user', 'updated_at')
    list_filter = ('provider',)
    search_fields = ('identifier', 'user__phone', 'user__nickname', 'user__wechat_openid')
