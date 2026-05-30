from django.contrib import admin

from .models import Resume, SchoolEmailRule, StudentEmailVerificationCode, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'real_name', 'is_student_verified', 'verified_school_name', 'created_at', 'updated_at')
    list_filter = ('is_student_verified', 'student_verified_method')
    search_fields = ('real_name', 'user__wechat_openid', 'user__phone', 'user__nickname', 'verified_school_name', 'verified_school_email', 'student_id')
    raw_id_fields = ('user',)
    readonly_fields = ('created_at', 'updated_at', 'student_verified_at')
    exclude = ('chsi_code', 'is_chsi_verified', 'chsi_verified_at', 'chsi_result_payload')
    list_per_page = 20


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'education', 'school', 'major', 'updated_at')
    list_filter = ('education',)
    search_fields = ('user__wechat_openid', 'user__phone', 'user__nickname', 'school', 'major')
    raw_id_fields = ('user',)
    exclude = (
        'education_verification_materials',
        'cuhksz_identifier',
        'chsi_verification_status',
        'chsi_verification_note',
        'chsi_last_verified_at',
        'chsi_payload',
    )
    list_per_page = 20


@admin.register(SchoolEmailRule)
class SchoolEmailRuleAdmin(admin.ModelAdmin):
    list_display = ('id', 'school_code', 'school_name', 'school_type', 'is_active', 'updated_at')
    list_filter = ('school_type', 'is_active')
    search_fields = ('school_code', 'school_name', 'domains')
    readonly_fields = ('created_at', 'updated_at')
    list_per_page = 20


@admin.register(StudentEmailVerificationCode)
class StudentEmailVerificationCodeAdmin(admin.ModelAdmin):
    list_display = ('id', 'email', 'school_code', 'school_name', 'expires_at', 'used_at', 'request_ip', 'created_at')
    list_filter = ('school_code', 'used_at')
    search_fields = ('email', 'school_code', 'school_name')
    readonly_fields = ('email', 'code_hash', 'school_code', 'school_name', 'expires_at', 'used_at', 'request_ip', 'created_at')
    list_per_page = 20
