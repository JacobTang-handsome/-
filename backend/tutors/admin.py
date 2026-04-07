from django.contrib import admin

from .models import Favorite, Post, Resume, UnlockRecord, UserMessage, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'real_name', 'is_chsi_verified', 'created_at', 'updated_at')
    list_filter = ('is_chsi_verified',)
    search_fields = ('real_name', 'user__wechat_openid', 'chsi_code')


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'author',
        'post_type',
        'subject',
        'unlock_fee',
        'is_active',
        'created_at',
    )
    list_filter = ('post_type', 'is_active')
    search_fields = ('subject', 'content', 'author__wechat_openid')


@admin.register(UnlockRecord)
class UnlockRecordAdmin(admin.ModelAdmin):
    list_display = ('id', 'buyer', 'post', 'paid_amount', 'created_at')
    search_fields = ('buyer__wechat_openid', 'post__subject')


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'post', 'created_at')
    search_fields = ('user__wechat_openid', 'post__subject')


@admin.register(UserMessage)
class UserMessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'recipient', 'sender', 'title', 'is_read', 'created_at')
    list_filter = ('is_read',)
    search_fields = ('recipient__wechat_openid', 'title', 'content')


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'education', 'school', 'major', 'updated_at')
    search_fields = ('user__wechat_openid', 'school', 'major', 'expected_subject')

