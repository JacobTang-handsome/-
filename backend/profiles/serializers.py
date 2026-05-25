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
            "chsi_code",
            "is_chsi_verified",
            "location_province",
            "location_city",
            "location_district",
            "location_street",
            "location_subway_station",
            "location_subway_line",
            "location_text",
            "employer_student_grade",
            "employer_target_subject",
            "employer_budget_note",
            "employer_requirements",
            "chsi_verified_at",
            "chsi_result_payload",
            "location",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "created_at", "updated_at"]

    def to_internal_value(self, data):
        internal = super().to_internal_value(data)
        if "location" in data and data.get("location") not in (None, ""):
            internal["_location_payload"] = parse_location_dto(data.get("location"))
        return internal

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
            "graduation_year",
            "expected_subject",
            "subject_tags",
            "intro",
            "experience",
            "teaching_cases",
            "teaching_years",
            "personality_traits",
            "hobbies",
            "education_verification_method",
            "education_verification_method_display",
            "education_verification_materials",
            "cuhksz_identifier",
            "chsi_verification_status",
            "chsi_verification_note",
            "chsi_last_verified_at",
            "chsi_payload",
            "updated_at",
        ]
        read_only_fields = ["id", "user", "updated_at"]

    def validate_education_verification_materials(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("认证材料必须是列表。")
        cleaned = []
        for item in value:
            text = str(item or "").strip()
            if text:
                cleaned.append(text)
        return cleaned[:6]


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
            "employer_student_grade",
            "employer_target_subject",
            "employer_budget_note",
            "employer_requirements",
        ]
        read_only_fields = fields

    def get_location(self, obj):
        return serialize_location(obj)


class PublicResumeSerializer(serializers.ModelSerializer):
    education_display = serializers.CharField(source="get_education_display", read_only=True)

    class Meta:
        model = Resume
        fields = [
            "education",
            "education_display",
            "school",
            "major",
            "graduation_year",
            "expected_subject",
            "subject_tags",
            "intro",
            "experience",
            "teaching_cases",
            "teaching_years",
            "personality_traits",
            "hobbies",
            "chsi_verification_status",
            "chsi_verification_note",
            "chsi_last_verified_at",
        ]
        read_only_fields = fields
