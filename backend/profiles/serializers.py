from decimal import Decimal

from rest_framework import serializers

from locations.utils import apply_location_dto, parse_location_dto, serialize_location
from .models import Resume, UserProfile
from users.models import CustomUser


class UserProfileSerializer(serializers.ModelSerializer):
    location = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            "id",
            "user",
            "real_name",
            "location_province",
            "location_city",
            "location_district",
            "location_street",
            "location_subway_station",
            "location_subway_line",
            "location_text",
            "gender",
            "employer_identity",
            "employer_student_grade",
            "employer_target_subject",
            "employer_budget_note",
            "employer_requirements",
            "is_student_verified",
            "verified_school_code",
            "verified_school_name",
            "verified_school_email",
            "student_id",
            "student_verified_at",
            "student_verified_method",
            "location",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "is_student_verified",
            "verified_school_code",
            "verified_school_name",
            "verified_school_email",
            "student_id",
            "student_verified_at",
            "student_verified_method",
            "created_at",
            "updated_at",
        ]

    def to_internal_value(self, data):
        internal = super().to_internal_value(data)
        if "location" in data and data.get("location") not in (None, ""):
            internal["_location_payload"] = parse_location_dto(data.get("location"))
        return internal

    def validate_employer_identity(self, value):
        if (
            self.instance
            and self.instance.employer_identity
            and value != self.instance.employer_identity
        ):
            raise serializers.ValidationError("身份已绑定，无法自行修改。")
        return value

    def create(self, validated_data):
        location_payload = validated_data.pop("_location_payload", None)
        instance = super().create(validated_data)
        if location_payload:
            apply_location_dto(instance, location_payload)
            instance.save()
        return instance

    def update(self, instance, validated_data):
        location_payload = validated_data.pop("_location_payload", None)
        instance = super().update(instance, validated_data)
        if location_payload:
            apply_location_dto(instance, location_payload)
            instance.save()
        return instance

    def get_location(self, obj):
        return serialize_location(obj)


class ResumeSerializer(serializers.ModelSerializer):
    education_display = serializers.CharField(source="get_education_display", read_only=True)
    education_verification_method_display = serializers.CharField(
        source="get_education_verification_method_display",
        read_only=True,
    )

    class Meta:
        model = Resume
        fields = [
            "id",
            "user",
            "education",
            "education_display",
            "school",
            "major",
            "current_grade",
            "subject_tags",
            "intro",
            "experience",
            "teaching_years",
            "personality_traits",
            "hobbies",
            "education_verification_method",
            "education_verification_method_display",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "updated_at"]


class PublicUserSummarySerializer(serializers.ModelSerializer):
    success_rate = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = [
            "id",
            "nickname",
            "avatar_url",
            "role",
            "is_demo",
            "total_score",
            "completed_order_count",
            "verified_review_count",
            "verified_review_avg_score",
            "positive_review_rate",
            "cancel_or_fail_count",
            "exposure_score",
            "success_rate",
        ]
        read_only_fields = fields

    def get_success_rate(self, obj):
        completed = int(obj.completed_order_count or 0)
        failed = int(obj.cancel_or_fail_count or 0)
        ended = completed + failed
        if ended == 0:
            return Decimal("0")
        return round((Decimal(completed) / Decimal(ended)) * Decimal("100"), 2)


class PublicProfileSerializer(serializers.ModelSerializer):
    location = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            "location_province",
            "location_city",
            "location_district",
            "location_street",
            "location_subway_station",
            "location_subway_line",
            "location_text",
            "location",
            "gender",
            "employer_identity",
            "employer_student_grade",
            "employer_target_subject",
            "employer_budget_note",
            "employer_requirements",
            "is_student_verified",
            "verified_school_name",
        ]
        read_only_fields = fields

    def get_location(self, obj):
        return serialize_location(obj)


class PublicResumeSerializer(serializers.ModelSerializer):
    gender = serializers.CharField(source="user.profile.gender", read_only=True)
    education_display = serializers.CharField(source="get_education_display", read_only=True)

    class Meta:
        model = Resume
        fields = [
            "education",
            "education_display",
            "school",
            "major",
            "current_grade",
            "gender",
            "subject_tags",
            "intro",
            "experience",
            "teaching_years",
            "personality_traits",
            "hobbies",
        ]
        read_only_fields = fields
