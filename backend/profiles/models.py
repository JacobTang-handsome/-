from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
        db_index=True,
        verbose_name='用户',
    )
    real_name = models.CharField(max_length=64, blank=True, default='', verbose_name='真实姓名')
    chsi_code = models.CharField(max_length=50, blank=True, default='', verbose_name='学信网验证码')
    is_chsi_verified = models.BooleanField(default=False, db_index=True, verbose_name='学信网已认证')
    location_text = models.CharField(max_length=120, blank=True, default='', verbose_name='地区文本')
    employer_student_grade = models.CharField(max_length=120, blank=True, default='', verbose_name='学生年级')
    employer_target_subject = models.CharField(max_length=120, blank=True, default='', verbose_name='目标科目')
    employer_budget_note = models.CharField(max_length=120, blank=True, default='', verbose_name='预算说明')
    employer_requirements = models.TextField(blank=True, default='', verbose_name='补充要求')
    chsi_verified_at = models.DateTimeField(null=True, blank=True, verbose_name='认证时间')
    chsi_result_payload = models.JSONField(blank=True, default=dict, verbose_name='认证结果原始数据')
    location = gis_models.PointField(geography=True, null=True, blank=True, verbose_name='位置')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'user_profile'
        verbose_name = '用户资料'
        verbose_name_plural = '用户资料'

    def __str__(self):
        return self.real_name or f'资料#{self.user_id}'


class Resume(models.Model):
    class ChsiStatus(models.TextChoices):
        NOT_SUBMITTED = 'not_submitted', '未提交'
        PENDING = 'pending', '审核中'
        VERIFIED = 'verified', '已认证'
        REJECTED = 'rejected', '未通过'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='resume',
        db_index=True,
        verbose_name='用户',
    )
    education = models.CharField(max_length=100, blank=True, default='', verbose_name='学历')
    school = models.CharField(max_length=100, blank=True, default='', verbose_name='学校')
    major = models.CharField(max_length=100, blank=True, default='', verbose_name='专业')
    graduation_year = models.PositiveIntegerField(null=True, blank=True, verbose_name='毕业年份')
    expected_subject = models.CharField(max_length=100, blank=True, default='', verbose_name='擅长科目')
    subject_tags = models.JSONField(blank=True, default=list, verbose_name='科目标签')
    intro = models.TextField(blank=True, default='', verbose_name='个人简介')
    experience = models.TextField(blank=True, default='', verbose_name='教学经历')
    teaching_cases = models.TextField(blank=True, default='', verbose_name='教学案例')
    teaching_years = models.PositiveIntegerField(null=True, blank=True, verbose_name='教学年限')
    personality_traits = models.CharField(max_length=255, blank=True, default='', verbose_name='性格特点')
    hobbies = models.CharField(max_length=255, blank=True, default='', verbose_name='兴趣爱好')
    education_proof_url = models.URLField(blank=True, default='', verbose_name='学历证明链接')
    chsi_verification_status = models.CharField(
        max_length=20,
        choices=ChsiStatus.choices,
        default=ChsiStatus.NOT_SUBMITTED,
        db_index=True,
        verbose_name='学信认证状态',
    )
    chsi_verification_note = models.CharField(max_length=255, blank=True, default='', verbose_name='认证备注')
    chsi_last_verified_at = models.DateTimeField(null=True, blank=True, verbose_name='最近认证时间')
    chsi_payload = models.JSONField(blank=True, default=dict, verbose_name='认证原始数据')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'resume'
        verbose_name = '老师简历'
        verbose_name_plural = '老师简历'

    def __str__(self):
        return f'简历#{self.user_id}'
