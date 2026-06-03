from rest_framework import serializers

from users.models import CustomUser


class SubscribeConsentReportSerializer(serializers.Serializer):
    scene = serializers.CharField(max_length=64)
    template_ids = serializers.ListField(
        child=serializers.CharField(max_length=128),
        allow_empty=False,
        max_length=3,
    )
    result = serializers.JSONField()


class AdminSendSubscribeMessageSerializer(serializers.Serializer):
    user_id = serializers.PrimaryKeyRelatedField(queryset=CustomUser.objects.all(), source="user")
    template_key = serializers.CharField(max_length=64, required=False, allow_blank=True)
    template_id = serializers.CharField(max_length=128, required=False, allow_blank=True)
    scene = serializers.CharField(max_length=64)
    page = serializers.CharField(max_length=255, required=False, allow_blank=True)
    miniprogram_state = serializers.ChoiceField(
        choices=["developer", "trial", "formal"],
        required=False,
    )
    data = serializers.JSONField(required=False)

    def validate(self, attrs):
        if not attrs.get("template_key") and not attrs.get("template_id"):
            raise serializers.ValidationError("template_key or template_id is required.")
        if not isinstance(attrs.get("data", {}), dict):
            raise serializers.ValidationError({"data": "data must be an object."})
        return attrs

