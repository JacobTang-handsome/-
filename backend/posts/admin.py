from django.contrib import admin

from .models import Post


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

