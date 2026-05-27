from django.conf import settings
from django.db import models


class FileAsset(models.Model):
    class FileType(models.TextChoices):
        AVATAR = "avatar", "头像"
        CREDENTIAL = "credential", "认证材料"
        POST = "post", "帖子"
        REPORT = "report", "举报材料"

    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="files",
        db_index=True,
        verbose_name="所属用户",
    )
    file_key = models.CharField(max_length=512, unique=True, verbose_name="文件标识")
    file_url = models.URLField(max_length=1024, verbose_name="文件地址")
    file_type = models.CharField(max_length=32, choices=FileType.choices, db_index=True, verbose_name="文件类型")
    mime_type = models.CharField(max_length=128, blank=True, default="", verbose_name="MIME 类型")
    size = models.PositiveBigIntegerField(default=0, verbose_name="文件大小")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="创建时间")

    class Meta:
        db_table = "files"
        verbose_name = "文件资源"
        verbose_name_plural = "文件资源"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["owner_user", "file_type"], name="files_owner_type_idx"),
            models.Index(fields=["file_type", "-created_at"], name="files_type_created_idx"),
        ]

    def __str__(self):
        return f"{self.file_type}:{self.file_key}"
