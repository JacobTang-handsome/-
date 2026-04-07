from rest_framework import serializers

from .models import CustomUser


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = (
            'id',
            'phone',
            'nickname',
            'avatar_url',
            'date_joined',
            'is_blacklisted',
            'completed_order_count',
            'verified_review_count',
            'verified_review_avg_score',
            'positive_review_rate',
            'report_confirmed_count',
            'cancel_or_fail_count',
            'exposure_score',
        )
        read_only_fields = fields
