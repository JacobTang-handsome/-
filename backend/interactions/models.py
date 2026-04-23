from django.conf import settings
from django.db import models

from posts.models import Post


class UnlockRecord(models.Model):
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='unlock_records',
        db_index=True,
        verbose_name='购买用户',
    )
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='unlock_records',
        db_index=True,
        verbose_name='帖子',
    )
    paid_amount = models.DecimalField(max_digits=8, decimal_places=2, verbose_name='支付金额')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'unlock_record'
        constraints = [
            models.UniqueConstraint(fields=['buyer', 'post'], name='uniq_buyer_post_unlock'),
        ]
        ordering = ['-created_at']
        verbose_name = '帖子解锁记录'
        verbose_name_plural = '帖子解锁记录'

    def __str__(self):
        return f'解锁#{self.pk}'


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favorites',
        db_index=True,
        verbose_name='用户',
    )
    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='favorited_by',
        db_index=True,
        verbose_name='帖子',
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'favorite'
        constraints = [
            models.UniqueConstraint(fields=['user', 'post'], name='uniq_user_post_favorite'),
        ]
        ordering = ['-created_at']
        verbose_name = '帖子收藏'
        verbose_name_plural = '帖子收藏'

    def __str__(self):
        return f'收藏#{self.pk}'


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
        verbose_name='发送人',
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='messages',
        db_index=True,
        verbose_name='接收人',
    )
    message_type = models.CharField(
        max_length=20,
        choices=MessageType.choices,
        default=MessageType.SYSTEM,
        db_index=True,
        verbose_name='消息类型',
    )
    title = models.CharField(max_length=100, blank=True, default='', verbose_name='标题')
    content = models.TextField(verbose_name='内容')
    is_read = models.BooleanField(default=False, db_index=True, verbose_name='是否已读')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'user_message'
        indexes = [
            models.Index(
                fields=['recipient', 'message_type', 'is_read', '-created_at'],
                name='usermsg_rec_type_read_idx',
            ),
        ]
        ordering = ['-created_at']
        verbose_name = '站内消息'
        verbose_name_plural = '站内消息'

    def __str__(self):
        return f'消息#{self.id}'


class UserFeedback(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', '待处理'
        PROCESSING = 'processing', '处理中'
        RESOLVED = 'resolved', '已处理'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feedback_items',
        db_index=True,
        verbose_name='提交用户',
    )
    title = models.CharField(max_length=100, blank=True, default='', verbose_name='反馈标题')
    contact = models.CharField(max_length=80, blank=True, default='', verbose_name='联系方式')
    source_page = models.CharField(max_length=50, blank=True, default='home', db_index=True, verbose_name='来源页面')
    content = models.TextField(verbose_name='反馈内容')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        verbose_name='处理状态',
    )
    admin_reply = models.TextField(blank=True, default='', verbose_name='处理意见')
    internal_note = models.TextField(blank=True, default='', verbose_name='内部备注')
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processed_feedback_items',
        verbose_name='处理人',
    )
    processed_at = models.DateTimeField(null=True, blank=True, verbose_name='处理时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='提交时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'user_feedback'
        ordering = ['status', '-created_at']
        verbose_name = '意见反馈'
        verbose_name_plural = '意见反馈'

    def __str__(self):
        return self.title or f'反馈#{self.pk}'
