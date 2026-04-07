from django.conf import settings
from django.db import models

from posts.models import Post


class UnlockRecord(models.Model):
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='unlock_records',
        db_index=True,
    )
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='unlock_records',
        db_index=True,
    )
    paid_amount = models.DecimalField(max_digits=8, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'unlock_record'
        constraints = [
            models.UniqueConstraint(fields=['buyer', 'post'], name='uniq_buyer_post_unlock'),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f'unlock:{self.buyer_id}->{self.post_id}({self.paid_amount})'


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favorites',
        db_index=True,
    )
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='favorited_by',
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'favorite'
        constraints = [
            models.UniqueConstraint(fields=['user', 'post'], name='uniq_user_post_favorite'),
        ]
        ordering = ['-created_at']

    def __str__(self):
        return f'fav:{self.user_id}->{self.post_id}'


class UserMessage(models.Model):
    class MessageType(models.TextChoices):
        SYSTEM = 'system', '系统消息'
        USER = 'user', '用户消息'

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_messages',
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='messages',
        db_index=True,
    )
    message_type = models.CharField(
        max_length=20,
        choices=MessageType.choices,
        default=MessageType.SYSTEM,
        db_index=True,
    )
    title = models.CharField(max_length=100, blank=True, default='')
    content = models.TextField()
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_message'
        ordering = ['-created_at']

    def __str__(self):
        return f'msg:{self.id} to {self.recipient_id}'
