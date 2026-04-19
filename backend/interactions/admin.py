from django.contrib import admin
from django.utils import timezone

from .models import Favorite, UnlockRecord, UserFeedback, UserMessage


@admin.register(UnlockRecord)
class UnlockRecordAdmin(admin.ModelAdmin):
    list_display = ('id', 'buyer', 'post', 'paid_amount', 'created_at')
    search_fields = ('buyer__wechat_openid', 'buyer__nickname', 'post__subject')
    list_per_page = 20


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'post', 'created_at')
    search_fields = ('user__wechat_openid', 'user__nickname', 'post__subject')
    list_per_page = 20


@admin.register(UserMessage)
class UserMessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'recipient', 'sender', 'title', 'message_type', 'is_read', 'created_at')
    list_filter = ('message_type', 'is_read')
    search_fields = ('recipient__wechat_openid', 'recipient__nickname', 'title', 'content')
    list_per_page = 20


@admin.register(UserFeedback)
class UserFeedbackAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'title_display',
        'user',
        'contact',
        'source_page_display',
        'status',
        'processed_by',
        'processed_at',
        'created_at',
    )
    list_filter = ('status', 'source_page', 'created_at')
    search_fields = ('title', 'content', 'contact', 'user__wechat_openid', 'user__nickname', 'admin_reply')
    raw_id_fields = ('user', 'processed_by')
    readonly_fields = ('user', 'source_page', 'created_at', 'updated_at', 'processed_by', 'processed_at')
    fields = (
        'user',
        'title',
        'contact',
        'source_page',
        'content',
        'status',
        'admin_reply',
        'internal_note',
        'processed_by',
        'processed_at',
        'created_at',
        'updated_at',
    )
    list_per_page = 20

    @admin.display(description='反馈标题')
    def title_display(self, obj):
        return obj.title or f'反馈 #{obj.pk}'

    @admin.display(description='来源页面')
    def source_page_display(self, obj):
        mapping = {
            'home': '首页',
        }
        return mapping.get(obj.source_page, obj.source_page or '未标记')

    def save_model(self, request, obj, form, change):
        changed_fields = set(form.changed_data)
        if {'status', 'admin_reply', 'internal_note'} & changed_fields:
            obj.processed_by = request.user
            obj.processed_at = timezone.now()
        super().save_model(request, obj, form, change)
