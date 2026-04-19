from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import AdminAuditLog, CustomUser, TeacherScoreRefreshJob


@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin):
    ordering = ('-date_joined',)
    list_display = ('wechat_openid', 'phone', 'nickname', 'role', 'total_score', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active', 'is_blacklisted')
    search_fields = ('wechat_openid', 'phone', 'nickname', 'wechat_unionid')
    fieldsets = (
        (None, {'fields': ('wechat_openid', 'password')}),
        (_('个人信息'), {'fields': ('username', 'phone', 'nickname', 'avatar_url', 'wechat_unionid')}),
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
                'fields': ('wechat_openid', 'password1', 'password2'),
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
