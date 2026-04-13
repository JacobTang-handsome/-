from rest_framework import serializers

from decimal import Decimal

from profiles.completion import build_profile_completion

from .models import CustomUser


class UserSerializer(serializers.ModelSerializer):
    is_profile_complete = serializers.SerializerMethodField()
    missing_profile_fields = serializers.SerializerMethodField()
    profile_completion_context = serializers.SerializerMethodField()
    success_rate = serializers.SerializerMethodField()
    ended_order_count = serializers.SerializerMethodField()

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
            'ended_order_count',
            'success_rate',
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

    def get_success_rate(self, obj):
        completed = int(obj.completed_order_count or 0)
        failed = int(obj.cancel_or_fail_count or 0)
        ended = completed + failed
        if ended == 0:
            return Decimal('0')
        return round((Decimal(completed) / Decimal(ended)) * Decimal('100'), 2)

    def get_ended_order_count(self, obj):
        return int(obj.completed_order_count or 0) + int(obj.cancel_or_fail_count or 0)
