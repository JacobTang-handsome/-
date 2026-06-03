from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models


class UserProfile(models.Model):
    class EmployerIdentity(models.TextChoices):
        PARENT = "parent", "家长"
        STUDENT = "student", "学生"

    class GenderChoices(models.TextChoices):
        FEMALE = "female", "女"
        MALE = "male", "男"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        db_index=True,
        verbose_name="用户",
    )
    real_name = models.CharField(max_length=64, blank=True, default="", verbose_name="真实姓名")
    chsi_code = models.CharField(max_length=50, blank=True, default="", verbose_name="旧认证验证码")
    is_chsi_verified = models.BooleanField(default=False, db_index=True, verbose_name="旧认证状态")
    location_province = models.CharField(max_length=60, blank=True, default="", verbose_name="省份")
    location_city = models.CharField(max_length=60, blank=True, default="", verbose_name="城市")
    location_district = models.CharField(max_length=60, blank=True, default="", verbose_name="区县")
    location_street = models.CharField(max_length=120, blank=True, default="", verbose_name="街道")
    location_subway_station = models.CharField(max_length=120, blank=True, default="", verbose_name="地铁站")
    location_subway_line = models.CharField(max_length=120, blank=True, default="", verbose_name="地铁线")
    location_text = models.CharField(max_length=120, blank=True, default="", verbose_name="详细位置描述")
    gender = models.CharField(
        max_length=16,
        choices=GenderChoices.choices,
        blank=True,
        default="",
        verbose_name="性别",
    )
    employer_identity = models.CharField(
        max_length=20,
        choices=EmployerIdentity.choices,
        blank=True,
        default="",
        verbose_name="家长/学生身份",
    )
    employer_student_grade = models.CharField(max_length=120, blank=True, default="", verbose_name="学生年级")
    employer_target_subject = models.CharField(max_length=120, blank=True, default="", verbose_name="目标科目")
    employer_budget_note = models.CharField(max_length=120, blank=True, default="", verbose_name="预算说明")
    employer_requirements = models.TextField(blank=True, default="", verbose_name="补充要求")
    chsi_verified_at = models.DateTimeField(null=True, blank=True, verbose_name="认证时间")
    chsi_result_payload = models.JSONField(blank=True, default=dict, verbose_name="认证结果原始数据")
    is_student_verified = models.BooleanField(default=False, db_index=True, verbose_name="学生身份已认证")
    verified_school_code = models.CharField(max_length=64, blank=True, default="", db_index=True, verbose_name="认证学校编码")
    verified_school_name = models.CharField(max_length=120, blank=True, default="", verbose_name="认证学校")
    verified_school_email = models.EmailField(blank=True, default="", db_index=True, verbose_name="认证学校邮箱")
    student_id = models.CharField(max_length=64, blank=True, default="", db_index=True, verbose_name="学号")
    student_verified_at = models.DateTimeField(null=True, blank=True, verbose_name="学生认证时间")
    student_verified_method = models.CharField(max_length=32, blank=True, default="", verbose_name="学生认证方式")
    location = gis_models.PointField(geography=True, null=True, blank=True, verbose_name="位置")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        db_table = "user_profile"
        indexes = [
            models.Index(fields=["user"], name="profile_user_idx"),
            models.Index(fields=["gender"], name="profile_gender_idx"),
            models.Index(fields=["employer_target_subject"], name="profile_subject_idx"),
            models.Index(fields=["location_city"], name="profile_city_idx"),
            models.Index(fields=["location_district"], name="profile_district_idx"),
            models.Index(fields=["location_text"], name="profile_area_idx"),
            models.Index(fields=["updated_at"], name="profile_updated_idx"),
        ]
        verbose_name = "用户资料"
        verbose_name_plural = "用户资料"

    def __str__(self):
        return self.real_name or f"资料#{self.user_id}"


class SchoolEmailRule(models.Model):
    school_code = models.CharField(max_length=64, unique=True, db_index=True)
    school_name = models.CharField(max_length=120)
    school_type = models.CharField(max_length=40, default="university", blank=True)
    domains = models.JSONField(default=list)
    local_part_regex = models.CharField(max_length=255, blank=True, default="")
    student_id_extract_regex = models.CharField(max_length=255, blank=True, default="")
    education_level = models.CharField(max_length=32, blank=True, null=True)
    example = models.EmailField(blank=True, default="")
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "school_email_rule"
        indexes = [
            models.Index(fields=["school_code"], name="school_email_code_idx"),
            models.Index(fields=["is_active"], name="school_email_active_idx"),
        ]
        verbose_name = "学校邮箱规则"
        verbose_name_plural = "学校邮箱规则"

    def __str__(self):
        return f"{self.school_name}({self.school_code})"


class StudentEmailVerificationCode(models.Model):
    email = models.EmailField(db_index=True)
    code_hash = models.CharField(max_length=128)
    school_code = models.CharField(max_length=64, db_index=True)
    school_name = models.CharField(max_length=120, blank=True, default="")
    expires_at = models.DateTimeField(db_index=True)
    used_at = models.DateTimeField(null=True, blank=True, db_index=True)
    request_ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "student_email_verification_code"
        indexes = [
            models.Index(fields=["email", "-created_at"], name="student_email_code_idx"),
            models.Index(fields=["school_code", "-created_at"], name="student_email_school_idx"),
        ]
        verbose_name = "学生邮箱验证码"
        verbose_name_plural = "学生邮箱验证码"

    def __str__(self):
        return f"{self.email}:{self.school_code}:{self.created_at:%Y-%m-%d %H:%M:%S}"


class Resume(models.Model):
    class EducationLevel(models.TextChoices):
        UNDERGRADUATE_STUDENT = "undergraduate_student", "本科生"
        BACHELOR = "bachelor", "本科"
        MASTER_STUDENT = "master_student", "硕士生"
        MASTER = "master", "硕士"
        PHD_STUDENT = "phd_student", "博士生"
        PHD = "phd", "博士"

    class ChsiStatus(models.TextChoices):
        NOT_SUBMITTED = "not_submitted", "未提交"
        PENDING = "pending", "审核中"
        VERIFIED = "verified", "已认证"
        REJECTED = "rejected", "未通过"

    class EducationVerificationMethod(models.TextChoices):
        SCHOOL_EMAIL = "school_email", "学校邮箱认证"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="resume",
        db_index=True,
        verbose_name="用户",
    )
    education = models.CharField(
        max_length=32,
        choices=EducationLevel.choices,
        blank=True,
        default="",
        verbose_name="学历",
    )
    school = models.CharField(max_length=100, blank=True, default="", verbose_name="学校")
    major = models.CharField(max_length=100, blank=True, default="", verbose_name="专业")
    current_grade = models.CharField(max_length=40, blank=True, default="", verbose_name="就读年级")
    subject_tags = models.JSONField(blank=True, default=list, verbose_name="科目标签")
    intro = models.TextField(blank=True, default="", verbose_name="个人简介")
    experience = models.TextField(blank=True, default="", verbose_name="教学经历")
    teaching_years = models.PositiveIntegerField(null=True, blank=True, verbose_name="教学年限")
    personality_traits = models.CharField(max_length=255, blank=True, default="", verbose_name="性格特点")
    hobbies = models.CharField(max_length=255, blank=True, default="", verbose_name="兴趣爱好")
    education_verification_method = models.CharField(
        max_length=32,
        choices=EducationVerificationMethod.choices,
        blank=True,
        default="",
        verbose_name="学历认证方式",
    )
    education_verification_materials = models.JSONField(blank=True, default=list, verbose_name="学历认证材料")
    cuhksz_identifier = models.CharField(max_length=100, blank=True, default="", verbose_name="港中深认证标识")
    chsi_verification_status = models.CharField(
        max_length=20,
        choices=ChsiStatus.choices,
        default=ChsiStatus.NOT_SUBMITTED,
        db_index=True,
        verbose_name="认证状态",
    )
    chsi_verification_note = models.CharField(max_length=255, blank=True, default="", verbose_name="认证备注")
    chsi_last_verified_at = models.DateTimeField(null=True, blank=True, verbose_name="最近认证时间")
    chsi_payload = models.JSONField(blank=True, default=dict, verbose_name="认证原始数据")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        db_table = "resume"
        indexes = [
            models.Index(fields=["user"], name="resume_user_idx"),
            models.Index(fields=["school"], name="resume_school_idx"),
            models.Index(fields=["chsi_verification_status"], name="resume_status_idx"),
            models.Index(fields=["updated_at"], name="resume_updated_idx"),
        ]
        verbose_name = "老师简历"
        verbose_name_plural = "老师简历"

    def __str__(self):
        return f"简历#{self.user_id}"
