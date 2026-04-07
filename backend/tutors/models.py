from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models


class UserProfile(models.Model):
    """
    用户画像补充表：
    - 替代原先学生证图片字段
    - 学信网验证字段（此处仅落库，验证逻辑后续接入）
    - 使用 GeoDjango PointField(geography=True) 存地理位置
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
        db_index=True,
    )
    real_name = models.CharField(max_length=64, blank=True, default='')

    # 学信网认证逻辑字段（示例：在线验证码/票据）
    chsi_code = models.CharField(max_length=50, blank=True, default='')
    is_chsi_verified = models.BooleanField(default=False, db_index=True)

    # 地理位置：用于“附近匹配/距离计算”
    location = gis_models.PointField(geography=True, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_profile'

    def __str__(self):
        return self.real_name or f'profile:{self.user_id}'


class Post(models.Model):
    """
    大一统信息帖子表（双向发布）
    - 使用 post_type 区分家长找家教 / 大学生找兼职
    - location 支持地理距离筛选
    - unlock_fee：解锁所需金额
    - is_active：软上下架
    """

    class PostType(models.TextChoices):
        PARENT = 'parent', '家长找家教'
        STUDENT = 'student', '大学生找兼职'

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


class UnlockRecord(models.Model):
    """
    解锁流水表（账本）
    - 记录谁、花了多少钱、解锁了哪篇帖子
    - 避免重复扣费：对 (buyer, post) 做唯一约束
    - paid_amount 保存当时实际扣款额，防止帖子后续涨价对账不一致
    """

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
    """
    收藏关系：同一用户对同一帖子只能收藏一次。
    """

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
    """
    用户消息：系统消息/用户私信都可落在这里。
    """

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
    title = models.CharField(max_length=100, blank=True, default='')
    content = models.TextField()
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_message'
        ordering = ['-created_at']

    def __str__(self):
        return f'msg:{self.id} to {self.recipient_id}'


class Resume(models.Model):
    """
    我的简历：每个用户一份（可持续编辑）。
    """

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
    intro = models.TextField(blank=True, default='')
    experience = models.TextField(blank=True, default='')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'resume'

    def __str__(self):
        return f'resume:{self.user_id}'

