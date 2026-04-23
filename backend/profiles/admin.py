from django.contrib import admin

from .models import Resume, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'real_name', 'is_chsi_verified', 'created_at', 'updated_at')
    list_filter = ('is_chsi_verified',)
    search_fields = ('real_name', 'user__wechat_openid', 'chsi_code')
    list_per_page = 20


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'education', 'school', 'major', 'education_verification_method', 'chsi_verification_status', 'updated_at')
    list_filter = ('education', 'education_verification_method', 'chsi_verification_status')
    search_fields = ('user__wechat_openid', 'school', 'major', 'expected_subject')
    list_per_page = 20
