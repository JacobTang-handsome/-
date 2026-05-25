from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models


class Post(models.Model):
    class PostType(models.TextChoices):
        PARENT = "parent", "家长/学生找老师"
        STUDENT = "student", "老师找家长/学生"

    class ReviewStatus(models.TextChoices):
        PENDING_REVIEW = "pending_review", "待审核"
        APPROVED = "approved", "已通过"
        REJECTED = "rejected", "已驳回"
        REMOVED = "removed", "已下架"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posts",
        db_index=True,
        verbose_name="作者",
    )
    post_type = models.CharField(max_length=20, choices=PostType.choices, db_index=True, verbose_name="帖子类型")
    subject = models.CharField(max_length=50, db_index=True, verbose_name="标题")
    content = models.TextField(verbose_name="内容")
    location = gis_models.PointField(geography=True, null=True, blank=True, db_index=True, verbose_name="位置")
    location_province = models.CharField(max_length=60, blank=True, default="", verbose_name="省份")
    location_city = models.CharField(max_length=60, blank=True, default="", verbose_name="城市")
    location_district = models.CharField(max_length=60, blank=True, default="", verbose_name="区县")
    location_street = models.CharField(max_length=120, blank=True, default="", verbose_name="街道")
    location_subway_station = models.CharField(max_length=120, blank=True, default="", verbose_name="地铁站")
    location_subway_line = models.CharField(max_length=120, blank=True, default="", verbose_name="地铁线")
    location_text = models.CharField(max_length=120, blank=True, default="", verbose_name="详细位置描述")
    subject_tag = models.CharField(max_length=60, blank=True, default="", verbose_name="科目标签")
    goal_text = models.CharField(max_length=60, blank=True, default="", verbose_name="方向标签")
    show_verification_tag = models.BooleanField(default=False, verbose_name="显示学历认证标签")
    unlock_fee = models.DecimalField(max_digits=6, decimal_places=2, verbose_name="信息费")
    review_status = models.CharField(
        max_length=20,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING_REVIEW,
        db_index=True,
        verbose_name="审核状态",
    )
    review_note = models.CharField(max_length=255, blank=True, default="", verbose_name="审核备注")
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name="审核时间")
    is_active = models.BooleanField(default=True, db_index=True, verbose_name="是否启用")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        db_table = "post"
        indexes = [
            models.Index(fields=["post_type", "is_active"]),
            models.Index(fields=["author"], name="post_author_idx"),
            models.Index(fields=["post_type"], name="post_type_idx"),
            models.Index(fields=["subject"], name="post_subject_idx"),
            models.Index(fields=["location_city"], name="post_city_idx"),
            models.Index(fields=["location_district"], name="post_district_idx"),
            models.Index(fields=["location_subway_station"], name="post_subway_idx"),
            models.Index(fields=["location_text"], name="post_area_idx"),
            models.Index(fields=["review_status"], name="post_status_idx"),
            models.Index(fields=["created_at"], name="post_created_idx"),
            models.Index(
                fields=["review_status", "is_active", "post_type", "-created_at"],
                name="post_rev_act_type_created",
            ),
            models.Index(fields=["author", "-created_at"], name="post_author_created_idx"),
        ]
        ordering = ["-created_at"]
        verbose_name = "帖子"
        verbose_name_plural = "帖子"

    def __str__(self):
        return f"帖子#{self.id} {self.subject}"
