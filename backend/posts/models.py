from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models


class Post(models.Model):
    class PostType(models.TextChoices):
        PARENT = 'parent', '雇主方找老师'
        STUDENT = 'student', '老师找雇主方'

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='posts',
        db_index=True,
    )
    post_type = models.CharField(max_length=20, choices=PostType.choices, db_index=True)
    subject = models.CharField(max_length=50, db_index=True)
    content = models.TextField()
    location = gis_models.PointField(geography=True, null=True, blank=True, db_index=True)
    unlock_fee = models.DecimalField(max_digits=6, decimal_places=2)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'post'
        indexes = [
            models.Index(fields=['post_type', 'is_active']),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f'post:{self.id} {self.post_type} {self.subject}'
