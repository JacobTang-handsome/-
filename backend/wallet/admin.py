from django.contrib import admin

from .models import Wallet


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'balance', 'frozen_balance', 'updated_at')
    raw_id_fields = ('user',)
    readonly_fields = ('user', 'balance', 'frozen_balance', 'updated_at')
    search_fields = ('user__phone', 'user__nickname', 'user__wechat_openid')
    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
