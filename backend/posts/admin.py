from django import forms
from django.contrib import admin, messages
from django.contrib.admin.helpers import ActionForm
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from interactions.services import create_system_message
from notifications.services import notify_post_audit_result
from users.admin_audit import create_admin_audit_log
from users.models import AdminAuditLog

from .models import Post


class ModerationActionForm(ActionForm):
    action_note = forms.CharField(required=False, label='审核备注')


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    action_form = ModerationActionForm
    actions = ['approve_posts', 'reject_posts', 'remove_posts', 'restore_posts', 'mark_posts_violation']
    list_display = (
        'id',
        'subject',
        'author',
        'author_role',
        'post_type',
        'review_status',
        'unlock_fee',
        'is_active',
        'created_at',
    )
    list_filter = ('review_status', 'post_type', 'is_active')
    search_fields = ('subject', 'content', 'author__wechat_openid', 'author__nickname', 'author__phone')
    raw_id_fields = ('author',)
    readonly_fields = (
        'author_link',
        'post_type',
        'subject',
        'content',
        'unlock_fee',
        'review_status',
        'review_note',
        'reviewed_at',
        'is_active',
        'created_at',
        'updated_at',
        'admin_audit_trail',
    )
    fields = readonly_fields
    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description='作者')
    def author_link(self, obj):
        url = reverse('admin:users_customuser_change', args=[obj.author_id])
        return format_html('<a href="{}">{}</a>', url, obj.author)

    @admin.display(description='作者角色')
    def author_role(self, obj):
        return obj.author.get_role_display()

    @admin.display(description='后台处理记录')
    def admin_audit_trail(self, obj):
        logs = AdminAuditLog.objects.filter(
            content_type__app_label='posts',
            content_type__model='post',
            object_id=obj.pk,
        )[:5]
        if not logs:
            return '暂无处理记录'
        lines = []
        for log in logs:
            actor = log.actor.nickname if log.actor else '系统'
            lines.append(f'{log.created_at:%Y-%m-%d %H:%M} | {actor} | {log.action_type} | {log.note or "无备注"}')
        return format_html('<br>'.join(lines))

    def _require_note(self, request, action_name):
        note = (request.POST.get('action_note') or '').strip()
        if action_name in {'reject', 'remove', 'violation'} and not note:
            self.message_user(request, '驳回、下架或标记违规帖子时必须填写审核备注。', level=messages.ERROR)
            return None
        return note

    @admin.action(description='审核通过')
    def approve_posts(self, request, queryset):
        note = self._require_note(request, 'approve')
        if note is None:
            return
        count = 0
        for post in queryset:
            post.review_status = Post.ReviewStatus.APPROVED
            post.review_note = note
            post.reviewed_at = timezone.now()
            post.is_active = True
            post.save(update_fields=['review_status', 'review_note', 'reviewed_at', 'is_active', 'updated_at'])
            create_system_message(
                recipient=post.author,
                title='帖子审核已通过',
                content=f'你的帖子《{post.subject}》已审核通过，现在会正常展示。',
            )
            notify_post_audit_result(post=post, approved=True, note=note)
            create_admin_audit_log(actor=request.user, obj=post, action_type='approve_post', note=note)
            count += 1
        self.message_user(request, f'已通过 {count} 条帖子。', level=messages.SUCCESS)

    @admin.action(description='驳回帖子')
    def reject_posts(self, request, queryset):
        note = self._require_note(request, 'reject')
        if note is None:
            return
        count = 0
        for post in queryset:
            post.review_status = Post.ReviewStatus.REJECTED
            post.review_note = note
            post.reviewed_at = timezone.now()
            post.is_active = False
            post.save(update_fields=['review_status', 'review_note', 'reviewed_at', 'is_active', 'updated_at'])
            create_system_message(
                recipient=post.author,
                title='帖子审核未通过',
                content=f'你的帖子《{post.subject}》未通过审核，原因：{note}',
            )
            notify_post_audit_result(post=post, approved=False, note=note)
            create_admin_audit_log(actor=request.user, obj=post, action_type='reject_post', note=note)
            count += 1
        self.message_user(request, f'已驳回 {count} 条帖子。', level=messages.SUCCESS)

    @admin.action(description='下架帖子')
    def remove_posts(self, request, queryset):
        note = self._require_note(request, 'remove')
        if note is None:
            return
        count = 0
        for post in queryset:
            post.review_status = Post.ReviewStatus.REMOVED
            post.review_note = note
            post.reviewed_at = timezone.now()
            post.is_active = False
            post.save(update_fields=['review_status', 'review_note', 'reviewed_at', 'is_active', 'updated_at'])
            create_system_message(
                recipient=post.author,
                title='帖子已被下架',
                content=f'你的帖子《{post.subject}》已被后台下架，原因：{note}',
            )
            create_admin_audit_log(actor=request.user, obj=post, action_type='remove_post', note=note)
            count += 1
        self.message_user(request, f'已下架 {count} 条帖子。', level=messages.SUCCESS)

    @admin.action(description='恢复帖子')
    def restore_posts(self, request, queryset):
        note = self._require_note(request, 'restore')
        if note is None:
            return
        count = 0
        for post in queryset:
            post.review_status = Post.ReviewStatus.APPROVED
            post.review_note = note
            post.reviewed_at = timezone.now()
            post.is_active = True
            post.save(update_fields=['review_status', 'review_note', 'reviewed_at', 'is_active', 'updated_at'])
            create_system_message(
                recipient=post.author,
                title='帖子已恢复',
                content=f'你的帖子《{post.subject}》已恢复展示。',
            )
            create_admin_audit_log(actor=request.user, obj=post, action_type='restore_post', note=note)
            count += 1
        self.message_user(request, f'已恢复 {count} 条帖子。', level=messages.SUCCESS)

    @admin.action(description='标记违规')
    def mark_posts_violation(self, request, queryset):
        note = self._require_note(request, 'violation')
        if note is None:
            return
        count = 0
        for post in queryset:
            post.review_status = Post.ReviewStatus.REMOVED
            post.review_note = note
            post.reviewed_at = timezone.now()
            post.is_active = False
            post.save(update_fields=['review_status', 'review_note', 'reviewed_at', 'is_active', 'updated_at'])
            create_system_message(
                recipient=post.author,
                title='帖子被标记违规',
                content=f'你的帖子《{post.subject}》被标记违规并已下架，原因：{note}',
            )
            create_admin_audit_log(actor=request.user, obj=post, action_type='mark_post_violation', note=note)
            count += 1
        self.message_user(request, f'已标记 {count} 条违规帖子。', level=messages.SUCCESS)
