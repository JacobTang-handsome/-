from django.conf import settings
from django.db import models


class FileAsset(models.Model):
    class FileType(models.TextChoices):
        AVATAR = "avatar", "Avatar"
        CREDENTIAL = "credential", "Credential"
        POST = "post", "Post"
        REPORT = "report", "Report"

    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="files",
        db_index=True,
    )
    file_key = models.CharField(max_length=512, unique=True)
    file_url = models.URLField(max_length=1024)
    file_type = models.CharField(max_length=32, choices=FileType.choices, db_index=True)
    mime_type = models.CharField(max_length=128, blank=True, default="")
    size = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "files"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["owner_user", "file_type"], name="files_owner_type_idx"),
            models.Index(fields=["file_type", "-created_at"], name="files_type_created_idx"),
        ]

    def __str__(self):
        return f"{self.file_type}:{self.file_key}"

