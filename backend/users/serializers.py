from rest_framework import serializers

from profiles.completion import build_profile_completion

from .models import CustomUser


class UserSerializer(serializers.ModelSerializer):
    is_profile_complete = serializers.SerializerMethodField()
    missing_profile_fields = serializers.SerializerMethodField()
    profile_completion_context = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = (
            'id',
            'phone',
            'nickname',
            'avatar_url',
            'role',
            'is_demo',
            'date_joined',
            'is_blacklisted',
            'completed_order_count',
            'verified_review_count',
            'verified_review_avg_score',
            'positive_review_rate',
            'report_confirmed_count',
            'cancel_or_fail_count',
            'exposure_score',
            'is_profile_complete',
            'missing_profile_fields',
            'profile_completion_context',
        )
        read_only_fields = fields

    def _completion(self, obj):
        return build_profile_completion(obj)

    def get_is_profile_complete(self, obj):
        return self._completion(obj)['is_complete']

    def get_missing_profile_fields(self, obj):
        return self._completion(obj)['missing_fields']

    def get_profile_completion_context(self, obj):
        return self._completion(obj)['context']
