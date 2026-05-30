from rest_framework import serializers
from decimal import Decimal
from django.utils import timezone

from profiles.completion import build_profile_completion
from users.platform import get_public_platform_settings_summary

from .models import CustomUser, UserLoginBinding


class UserSerializer(serializers.ModelSerializer):
    is_profile_complete = serializers.SerializerMethodField()
    missing_profile_fields = serializers.SerializerMethodField()
    profile_completion_context = serializers.SerializerMethodField()
    success_rate = serializers.SerializerMethodField()
    ended_order_count = serializers.SerializerMethodField()
    is_temporarily_frozen = serializers.SerializerMethodField()
    freeze_until = serializers.SerializerMethodField()
    freeze_reason = serializers.SerializerMethodField()
    teacher_failure_streak = serializers.SerializerMethodField()
    platform_settings = serializers.SerializerMethodField()
    student_verification = serializers.SerializerMethodField()
    employer_identity = serializers.SerializerMethodField()
    real_name = serializers.SerializerMethodField()
    wechat_bound = serializers.SerializerMethodField()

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
            'manual_review_required',
            'manual_review_reason',
            'is_temporarily_frozen',
            'freeze_until',
            'freeze_reason',
            'teacher_failure_streak',
            'total_score',
            'success_order_count',
            'failed_order_count',
            'rating_score_ratio',
            'profile_weight_score',
            'response_weight_score',
            'auth_weight_score',
            'completed_order_count',
            'ended_order_count',
            'success_rate',
            'verified_review_count',
            'verified_review_avg_score',
            'positive_review_rate',
            'report_confirmed_count',
            'cancel_or_fail_count',
            'exposure_score',
            'invite_code',
            'referred_by',
            'referred_at',
            'is_profile_complete',
            'missing_profile_fields',
            'profile_completion_context',
            'employer_identity',
            'real_name',
            'wechat_bound',
            'platform_settings',
            'student_verification',
        )
        read_only_fields = fields

    def _completion(self, obj):
        cached = getattr(obj, '_profile_completion_payload', None)
        if cached is None:
            cached = build_profile_completion(obj, create_missing=False)
            obj._profile_completion_payload = cached
        return cached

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

    def get_is_temporarily_frozen(self, obj):
        platform_settings = get_public_platform_settings_summary()
        if not platform_settings['enable_teacher_freeze_rule']:
            return False
        if obj.role != CustomUser.Role.TEACHER or not obj.teacher_freeze_until:
            return False
        return timezone.now() < obj.teacher_freeze_until

    def get_freeze_until(self, obj):
        platform_settings = get_public_platform_settings_summary()
        if not platform_settings['enable_teacher_freeze_rule']:
            return None
        if obj.role != CustomUser.Role.TEACHER:
            return None
        return obj.teacher_freeze_until

    def get_freeze_reason(self, obj):
        platform_settings = get_public_platform_settings_summary()
        if not platform_settings['enable_teacher_freeze_rule']:
            return ''
        if obj.role != CustomUser.Role.TEACHER:
            return ''
        return obj.teacher_freeze_reason or ''

    def get_teacher_failure_streak(self, obj):
        platform_settings = get_public_platform_settings_summary()
        if not platform_settings['enable_teacher_freeze_rule']:
            return 0
        if obj.role != CustomUser.Role.TEACHER:
            return 0
        return int(obj.teacher_failure_streak or 0)

    def get_platform_settings(self, obj):
        return get_public_platform_settings_summary()

    def get_employer_identity(self, obj):
        try:
            return obj.profile.employer_identity or ''
        except Exception:
            return ''

    def get_real_name(self, obj):
        try:
            return obj.profile.real_name or ''
        except Exception:
            return ''

    def get_wechat_bound(self, obj):
        return UserLoginBinding.objects.filter(
            user=obj,
            provider=UserLoginBinding.Provider.WECHAT_MP,
        ).exists()

    def get_student_verification(self, obj):
        try:
            profile = obj.profile
        except Exception:
            profile = None
        if not profile:
            return {
                'is_verified': False,
                'school_code': '',
                'school_name': '',
                'school_email': '',
                'student_id': '',
                'verified_at': None,
                'verification_method': '',
            }
        return {
            'is_verified': bool(profile.is_student_verified),
            'school_code': profile.verified_school_code,
            'school_name': profile.verified_school_name,
            'school_email': profile.verified_school_email,
            'student_id': profile.student_id,
            'verified_at': profile.student_verified_at,
            'verification_method': profile.student_verified_method,
        }
