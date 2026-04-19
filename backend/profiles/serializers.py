from decimal import Decimal

from rest_framework import serializers

from .models import Resume, UserProfile
from users.models import CustomUser


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            'id',
            'user',
            'real_name',
            'chsi_code',
            'is_chsi_verified',
            'location_text',
            'employer_student_grade',
            'employer_target_subject',
            'employer_budget_note',
            'employer_requirements',
            'chsi_verified_at',
            'chsi_result_payload',
            'location',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class ResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = [
            'id',
            'user',
            'education',
            'school',
            'major',
            'graduation_year',
            'expected_subject',
            'subject_tags',
            'intro',
            'experience',
            'teaching_cases',
            'teaching_years',
            'personality_traits',
            'hobbies',
            'education_proof_url',
            'chsi_verification_status',
            'chsi_verification_note',
            'chsi_last_verified_at',
            'chsi_payload',
            'updated_at',
        ]
        read_only_fields = ['id', 'user', 'updated_at']


class PublicUserSummarySerializer(serializers.ModelSerializer):
    success_rate = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = [
            'id',
            'nickname',
            'avatar_url',
            'role',
            'is_demo',
            'total_score',
            'completed_order_count',
            'verified_review_count',
            'verified_review_avg_score',
            'positive_review_rate',
            'cancel_or_fail_count',
            'exposure_score',
            'success_rate',
        ]
        read_only_fields = fields

    def get_success_rate(self, obj):
        completed = int(obj.completed_order_count or 0)
        failed = int(obj.cancel_or_fail_count or 0)
        ended = completed + failed
        if ended == 0:
            return Decimal('0')
        return round((Decimal(completed) / Decimal(ended)) * Decimal('100'), 2)


class PublicProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            'location_text',
            'employer_student_grade',
            'employer_target_subject',
            'employer_budget_note',
            'employer_requirements',
        ]
        read_only_fields = fields


class PublicResumeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resume
        fields = [
            'education',
            'school',
            'major',
            'graduation_year',
            'expected_subject',
            'subject_tags',
            'intro',
            'experience',
            'teaching_cases',
            'teaching_years',
            'personality_traits',
            'hobbies',
            'chsi_verification_status',
            'chsi_verification_note',
            'chsi_last_verified_at',
        ]
        read_only_fields = fields
