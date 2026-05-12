from django.contrib import admin

from .models import FileAsset


@admin.register(FileAsset)
class FileAssetAdmin(admin.ModelAdmin):
    list_display = ("id", "owner_user", "file_type", "mime_type", "size", "created_at")
    list_filter = ("file_type", "mime_type", "created_at")
    search_fields = ("file_key", "file_url", "owner_user__phone", "owner_user__nickname")
    readonly_fields = ("created_at",)

