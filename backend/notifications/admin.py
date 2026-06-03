from django.contrib import admin

from .models import NotificationLog, SubscribeConsent


@admin.register(SubscribeConsent)
class SubscribeConsentAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "template_id", "status", "scene", "created_at")
    list_filter = ("status", "scene")
    search_fields = ("user__wechat_openid", "user__phone", "user__nickname", "openid", "template_id")
    readonly_fields = ("user", "openid", "template_id", "status", "scene", "result_payload", "created_at")
    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "template_id", "scene", "errcode", "errmsg", "sent_at")
    list_filter = ("scene", "errcode")
    search_fields = ("user__wechat_openid", "user__phone", "user__nickname", "template_id", "errmsg")
    readonly_fields = ("user", "template_id", "scene", "payload", "errcode", "errmsg", "sent_at")
    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

