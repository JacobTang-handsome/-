from django.conf import settings
from django.db import models


class Tutor_Profile(models.Model):
    class AuditStatus(models.TextChoices):
        PENDING = 'pending', '待审核'
        APPROVED = 'approved', '已通过'
        REJECTED = 'rejected', '未通过'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tutor_profile',
        db_index=True,
    )
    display_name = models.CharField(max_length=64, blank=True)

    # 学生证（用于审核老师/家教身份等；后续可替换成“教师资格证”等）
    student_card_image = models.ImageField(
        upload_to='tutor/student_cards/',
        blank=True,
        null=True,
    )

    audit_status = models.CharField(
        max_length=20,
        choices=AuditStatus.choices,
        default=AuditStatus.PENDING,
        db_index=True,
    )
    audit_comment = models.TextField(blank=True)
    audited_at = models.DateTimeField(blank=True, null=True)

    # 擅长科目（可先用文本，后续再迁移到规范化的 Subject 表）
    specialties = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    experience_years = models.PositiveIntegerField(default=0)
    location = models.CharField(max_length=100, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tutor_profile'
        indexes = [
            models.Index(fields=['audit_status']),
        ]

    def __str__(self):
        return self.display_name or f'tutor:{self.user_id}'


class Job_Post(models.Model):
    class JobStatus(models.TextChoices):
        DRAFT = 'draft', '草稿'
        PUBLISHED = 'published', '发布中'
        CLOSED = 'closed', '已关闭'

    publisher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='job_posts',
        db_index=True,
    )

    grade = models.CharField(max_length=50, db_index=True, help_text='年级/学段，例如：小学四年级、初三等')
    subject = models.CharField(max_length=50, db_index=True, help_text='科目，例如：数学、英语')

    salary_amount = models.DecimalField(max_digits=10, decimal_places=2, help_text='薪资数额')
    salary_unit = models.CharField(max_length=20, default='元/小时', help_text='薪资单位')

    status = models.CharField(
        max_length=20,
        choices=JobStatus.choices,
        default=JobStatus.PUBLISHED,
        db_index=True,
    )
    content = models.TextField(help_text='家长需求详情')

    # 软删除：不做物理删除，查询时需要过滤 is_deleted=False
    is_deleted = models.BooleanField(default=False, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'job_post'
        indexes = [
            models.Index(fields=['is_deleted', 'status']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f'job:{self.id} {self.grade}/{self.subject}'

