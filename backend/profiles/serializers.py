from rest_framework import serializers

from .models import Resume, UserProfile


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
