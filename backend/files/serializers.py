from rest_framework import serializers

from .models import FileAsset


class UploadCredentialSerializer(serializers.Serializer):
    file_type = serializers.ChoiceField(choices=FileAsset.FileType.choices)
    file_name = serializers.CharField(max_length=255)
    mime_type = serializers.CharField(max_length=128)
    size = serializers.IntegerField(min_value=1)


class FileAssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = FileAsset
        fields = [
            "id",
            "owner_user",
            "file_key",
            "file_url",
            "file_type",
            "mime_type",
            "size",
            "created_at",
        ]
        read_only_fields = ["id", "owner_user", "created_at"]


class FileConfirmSerializer(serializers.Serializer):
    file_key = serializers.CharField(max_length=512)
    file_url = serializers.URLField(max_length=1024)
    file_type = serializers.ChoiceField(choices=FileAsset.FileType.choices)
    mime_type = serializers.CharField(max_length=128, required=False, allow_blank=True)
    size = serializers.IntegerField(min_value=0, required=False, default=0)

