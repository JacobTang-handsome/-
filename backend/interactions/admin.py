from django.contrib import admin

from .models import Favorite, UnlockRecord, UserMessage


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
