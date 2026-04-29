from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.shortcuts import redirect
from django.utils.translation import gettext_lazy as _

from .models import (
    AdminAuditLog,
    CustomUser,
    PhoneVerificationCode,
    PlatformSettings,
    TeacherScoreRefreshJob,
    UserLoginBinding,
)


class UserLoginBindingInline(admin.TabularInline):
    model = UserLoginBinding
    extra = 0
    fields = ('provider', 'identifier', 'metadata', 'created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin):
    ordering = ('-date_joined',)
    list_display = ('wechat_openid', 'phone', 'nickname', 'role', 'invite_code', 'referred_by', 'total_score', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active', 'is_blacklisted')
    search_fields = ('wechat_openid', 'phone', 'nickname', 'wechat_unionid', 'invite_code')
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


@admin.register(TeacherScoreRefreshJob)
class TeacherScoreRefreshJobAdmin(admin.ModelAdmin):
    list_display = ('id', 'teacher_user', 'status', 'trigger_reason', 'scheduled_at', 'attempts')
    list_filter = ('status', 'trigger_reason')
    search_fields = ('teacher_user__nickname', 'teacher_user__phone', 'teacher_user__wechat_openid')
    ordering = ('-scheduled_at', '-id')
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
        'chsi_verification_mode',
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
                    'chsi_verification_mode',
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
            return redirect(f'/admin/users/platformsettings/{obj.id}/change/')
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
