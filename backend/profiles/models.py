from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        db_index=True,
        verbose_name="用户",
    )
    real_name = models.CharField(max_length=64, blank=True, default="", verbose_name="真实姓名")
    chsi_code = models.CharField(max_length=50, blank=True, default="", verbose_name="学信网验证码")
    is_chsi_verified = models.BooleanField(default=False, db_index=True, verbose_name="学信网已认证")
    location_province = models.CharField(max_length=60, blank=True, default="", verbose_name="省份")
    location_city = models.CharField(max_length=60, blank=True, default="", verbose_name="城市")
    location_district = models.CharField(max_length=60, blank=True, default="", verbose_name="区县")
    location_street = models.CharField(max_length=120, blank=True, default="", verbose_name="街道")
    location_subway_station = models.CharField(max_length=120, blank=True, default="", verbose_name="地铁站")
    location_subway_line = models.CharField(max_length=120, blank=True, default="", verbose_name="地铁线")
    location_text = models.CharField(max_length=120, blank=True, default="", verbose_name="详细位置描述")
    employer_student_grade = models.CharField(max_length=120, blank=True, default="", verbose_name="学生年级")
    employer_target_subject = models.CharField(max_length=120, blank=True, default="", verbose_name="目标科目")
    employer_budget_note = models.CharField(max_length=120, blank=True, default="", verbose_name="预算说明")
    employer_requirements = models.TextField(blank=True, default="", verbose_name="补充要求")
    chsi_verified_at = models.DateTimeField(null=True, blank=True, verbose_name="认证时间")
    chsi_result_payload = models.JSONField(blank=True, default=dict, verbose_name="认证结果原始数据")
    location = gis_models.PointField(geography=True, null=True, blank=True, verbose_name="位置")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        db_table = "user_profile"
        indexes = [
            models.Index(fields=["user"], name="profile_user_idx"),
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
        STUDENT_CARD = "student_card", "提交学生证"
        CHSI_SCREENSHOT = "chsi_screenshot", "提交学信网截图"
        CUHKSZ_API = "cuhksz_api", "港中深认证接口"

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
    graduation_year = models.PositiveIntegerField(null=True, blank=True, verbose_name="毕业年份")
    expected_subject = models.CharField(max_length=100, blank=True, default="", verbose_name="擅长科目")
    subject_tags = models.JSONField(blank=True, default=list, verbose_name="科目标签")
    intro = models.TextField(blank=True, default="", verbose_name="个人简介")
    experience = models.TextField(blank=True, default="", verbose_name="教学经历")
    teaching_cases = models.TextField(blank=True, default="", verbose_name="教学案例")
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
        verbose_name="学信认证状态",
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
            models.Index(fields=["expected_subject"], name="resume_subject_idx"),
            models.Index(fields=["chsi_verification_status"], name="resume_status_idx"),
            models.Index(fields=["updated_at"], name="resume_updated_idx"),
        ]
        verbose_name = "老师简历"
        verbose_name_plural = "老师简历"

    def __str__(self):
        return f"简历#{self.user_id}"
