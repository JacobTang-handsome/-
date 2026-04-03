from django.contrib import admin

from .models import Job_Post, Tutor_Profile


@admin.register(Tutor_Profile)
class TutorProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'display_name', 'audit_status', 'experience_years', 'created_at', 'updated_at')
    list_filter = ('audit_status',)
    search_fields = ('display_name', 'user__wechat_openid', 'specialties')


@admin.register(Job_Post)
class JobPostAdmin(admin.ModelAdmin):
    list_display = ('id', 'publisher', 'grade', 'subject', 'salary_amount', 'salary_unit', 'status', 'is_deleted', 'created_at')
    list_filter = ('status', 'is_deleted')
    search_fields = ('grade', 'subject', 'content')

