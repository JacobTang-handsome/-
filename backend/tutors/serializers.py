from rest_framework import serializers

from .models import Job_Post, Tutor_Profile


class TutorProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tutor_Profile
        fields = [
            'id',
            'user',
            'display_name',
            'student_card_image',
            'audit_status',
            'audit_comment',
            'audited_at',
            'specialties',
            'description',
            'experience_years',
            'location',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'user', 'audit_status', 'audit_comment', 'audited_at', 'created_at', 'updated_at']


class JobPostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job_Post
        fields = [
            'id',
            'publisher',
            'grade',
            'subject',
            'salary_amount',
            'salary_unit',
            'status',
            'content',
            'is_deleted',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'publisher', 'is_deleted', 'created_at', 'updated_at']

