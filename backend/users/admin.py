from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin):
    ordering = ('-date_joined',)
    list_display = ('wechat_openid', 'phone', 'nickname', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('is_staff', 'is_superuser', 'is_active')
    search_fields = ('wechat_openid', 'phone', 'nickname', 'wechat_unionid')
    fieldsets = (
        (None, {'fields': ('wechat_openid', 'password')}),
        (_('个人信息'), {'fields': ('username', 'phone', 'nickname', 'avatar_url', 'wechat_unionid')}),
        (_('权限'), {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('重要日期'), {'fields': ('last_login', 'date_joined')}),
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
