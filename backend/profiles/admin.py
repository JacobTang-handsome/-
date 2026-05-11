from django.contrib import admin, messages
from django.utils import timezone

from users.admin_audit import create_admin_audit_log

from .models import Resume, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    actions = ('approve_chsi_profiles', 'reject_chsi_profiles')
    list_display = ('id', 'user', 'real_name', 'is_chsi_verified', 'created_at', 'updated_at')
    list_filter = ('is_chsi_verified',)
    search_fields = ('real_name', 'user__wechat_openid', 'user__phone', 'user__nickname', 'chsi_code')
    raw_id_fields = ('user',)
    readonly_fields = ('created_at', 'updated_at')
    list_per_page = 20

    @admin.action(description='认证资料审核通过')
    def approve_chsi_profiles(self, request, queryset):
        count = 0
        for profile in queryset:
            profile.is_chsi_verified = True
            profile.chsi_verified_at = timezone.now()
            profile.save(update_fields=['is_chsi_verified', 'chsi_verified_at', 'updated_at'])
            create_admin_audit_log(actor=request.user, obj=profile, action_type='approve_profile_chsi', note='后台审核通过认证资料')
            count += 1
        self.message_user(request, f'已通过 {count} 份认证资料。', level=messages.SUCCESS)

    @admin.action(description='认证资料审核驳回')
    def reject_chsi_profiles(self, request, queryset):
        count = 0
        for profile in queryset:
            profile.is_chsi_verified = False
            profile.chsi_verified_at = None
            profile.save(update_fields=['is_chsi_verified', 'chsi_verified_at', 'updated_at'])
            create_admin_audit_log(actor=request.user, obj=profile, action_type='reject_profile_chsi', note='后台驳回认证资料')
            count += 1
        self.message_user(request, f'已驳回 {count} 份认证资料。', level=messages.SUCCESS)


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    actions = ('approve_education_verification', 'reject_education_verification')
    list_display = ('id', 'user', 'education', 'school', 'major', 'education_verification_method', 'chsi_verification_status', 'updated_at')
    list_filter = ('education', 'education_verification_method', 'chsi_verification_status')
    search_fields = ('user__wechat_openid', 'user__phone', 'user__nickname', 'school', 'major', 'expected_subject', 'cuhksz_identifier')
    raw_id_fields = ('user',)
    list_per_page = 20

    @admin.action(description='学历认证通过')
    def approve_education_verification(self, request, queryset):
        count = 0
        for resume in queryset:
            resume.chsi_verification_status = Resume.ChsiStatus.VERIFIED
            resume.chsi_verification_note = '后台审核通过'
            resume.chsi_last_verified_at = timezone.now()
            resume.save(update_fields=['chsi_verification_status', 'chsi_verification_note', 'chsi_last_verified_at', 'updated_at'])
            create_admin_audit_log(actor=request.user, obj=resume, action_type='approve_resume_education', note=resume.chsi_verification_note)
            count += 1
        self.message_user(request, f'已通过 {count} 份学历认证。', level=messages.SUCCESS)

    @admin.action(description='学历认证驳回')
    def reject_education_verification(self, request, queryset):
        count = 0
        for resume in queryset:
            resume.chsi_verification_status = Resume.ChsiStatus.REJECTED
            resume.chsi_verification_note = '后台审核驳回'
            resume.chsi_last_verified_at = timezone.now()
            resume.save(update_fields=['chsi_verification_status', 'chsi_verification_note', 'chsi_last_verified_at', 'updated_at'])
            create_admin_audit_log(actor=request.user, obj=resume, action_type='reject_resume_education', note=resume.chsi_verification_note)
            count += 1
        self.message_user(request, f'已驳回 {count} 份学历认证。', level=messages.SUCCESS)
