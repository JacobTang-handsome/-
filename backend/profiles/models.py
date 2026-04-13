from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
        db_index=True,
    )
    real_name = models.CharField(max_length=64, blank=True, default='')
    chsi_code = models.CharField(max_length=50, blank=True, default='')
    is_chsi_verified = models.BooleanField(default=False, db_index=True)
    location_text = models.CharField(max_length=120, blank=True, default='')
    employer_student_grade = models.CharField(max_length=120, blank=True, default='')
    employer_target_subject = models.CharField(max_length=120, blank=True, default='')
    employer_budget_note = models.CharField(max_length=120, blank=True, default='')
    employer_requirements = models.TextField(blank=True, default='')
    chsi_verified_at = models.DateTimeField(null=True, blank=True)
    chsi_result_payload = models.JSONField(blank=True, default=dict)
    location = gis_models.PointField(geography=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_profile'

    def __str__(self):
        return self.real_name or f'profile:{self.user_id}'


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
    )
    education = models.CharField(max_length=100, blank=True, default='')
    school = models.CharField(max_length=100, blank=True, default='')
    major = models.CharField(max_length=100, blank=True, default='')
    graduation_year = models.PositiveIntegerField(null=True, blank=True)
    expected_subject = models.CharField(max_length=100, blank=True, default='')
    subject_tags = models.JSONField(blank=True, default=list)
    intro = models.TextField(blank=True, default='')
    experience = models.TextField(blank=True, default='')
    teaching_cases = models.TextField(blank=True, default='')
    teaching_years = models.PositiveIntegerField(null=True, blank=True)
    personality_traits = models.CharField(max_length=255, blank=True, default='')
    hobbies = models.CharField(max_length=255, blank=True, default='')
    education_proof_url = models.URLField(blank=True, default='')
    chsi_verification_status = models.CharField(
        max_length=20,
        choices=ChsiStatus.choices,
        default=ChsiStatus.NOT_SUBMITTED,
        db_index=True,
    )
    chsi_verification_note = models.CharField(max_length=255, blank=True, default='')
    chsi_last_verified_at = models.DateTimeField(null=True, blank=True)
    chsi_payload = models.JSONField(blank=True, default=dict)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'resume'

    def __str__(self):
        return f'resume:{self.user_id}'
