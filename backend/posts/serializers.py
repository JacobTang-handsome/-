from django.db import transaction
from rest_framework import serializers

from locations.utils import apply_location_dto, parse_location_dto, serialize_location
from profiles.models import UserProfile
from users.models import MediaAuditRecord
from .models import Post


class PostSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.nickname", read_only=True)
    author_avatar_url = serializers.CharField(source="author.avatar_url", read_only=True)
    author_role = serializers.CharField(source="author.role", read_only=True)
    author_employer_identity = serializers.SerializerMethodField()
    author_school = serializers.SerializerMethodField()
    author_is_student_verified = serializers.SerializerMethodField()
    author_is_demo = serializers.BooleanField(source="author.is_demo", read_only=True)
    post_type_display = serializers.CharField(source="get_post_type_display", read_only=True)
    author_exposure_score = serializers.DecimalField(source="author.exposure_score", max_digits=8, decimal_places=2, read_only=True)
    author_total_score = serializers.DecimalField(source="author.total_score", max_digits=10, decimal_places=2, read_only=True)
    author_success_rate = serializers.SerializerMethodField()
    author_completed_order_count = serializers.IntegerField(source="author.completed_order_count", read_only=True)
    active_candidate_count = serializers.SerializerMethodField()
    viewer_intent_status = serializers.SerializerMethodField()
    has_active_order = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()
    selected_location = serializers.DictField(write_only=True, required=False)
    save_default_location = serializers.BooleanField(write_only=True, required=False, default=False)
    image_urls = serializers.ListField(
        child=serializers.URLField(max_length=1024),
        write_only=True,
        required=False,
        default=list,
    )
    is_audited = serializers.SerializerMethodField()
    media_audit_status = serializers.SerializerMethodField()
    review_status_display = serializers.CharField(source="get_review_status_display", read_only=True)

    class Meta:
        model = Post
        fields = [
            "id",
            "author",
            "author_name",
            "author_avatar_url",
            "author_role",
            "author_employer_identity",
            "author_school",
            "author_is_student_verified",
            "author_is_demo",
            "author_exposure_score",
            "author_total_score",
            "author_success_rate",
            "author_completed_order_count",
            "post_type",
            "post_type_display",
            "subject",
            "content",
            "location",
            "location_province",
            "location_city",
            "location_district",
            "location_street",
            "location_subway_station",
            "location_subway_line",
            "location_text",
            "selected_location",
            "save_default_location",
            "image_urls",
            "subject_tag",
            "goal_text",
            "show_verification_tag",
            "unlock_fee",
            "active_candidate_count",
            "viewer_intent_status",
            "has_active_order",
            "is_audited",
            "media_audit_status",
            "review_status",
            "review_status_display",
            "review_note",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "author",
            "author_name",
            "author_avatar_url",
            "author_role",
            "author_employer_identity",
            "author_school",
            "author_is_student_verified",
            "author_is_demo",
            "author_exposure_score",
            "author_total_score",
            "author_success_rate",
            "author_completed_order_count",
            "post_type",
            "post_type_display",
            "active_candidate_count",
            "viewer_intent_status",
            "has_active_order",
            "review_status",
            "review_status_display",
            "review_note",
            "created_at",
            "updated_at",
        ]

    def validate_location_text(self, value):
        return (value or "").strip()

    def validate_subject_tag(self, value):
        return (value or "").strip()

    def validate_goal_text(self, value):
        return (value or "").strip()

    def validate_selected_location(self, value):
        return parse_location_dto(value)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        location_payload = attrs.get("selected_location")
        instance = getattr(self, "instance", None)
        if not location_payload and not instance:
            raise serializers.ValidationError({"selected_location": "A location is required."})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        location_payload = validated_data.pop("selected_location", None)
        save_default_location = validated_data.pop("save_default_location", False)
        validated_data.pop("image_urls", None)
        post = super().create(validated_data)
        if location_payload:
            apply_location_dto(post, location_payload)
            post.save()
            if save_default_location:
                self._sync_profile_location(post.author_id, location_payload)
        return post

    @transaction.atomic
    def update(self, instance, validated_data):
        location_payload = validated_data.pop("selected_location", None)
        save_default_location = validated_data.pop("save_default_location", False)
        validated_data.pop("image_urls", None)
        post = super().update(instance, validated_data)
        if location_payload:
            apply_location_dto(post, location_payload)
            post.save()
            if save_default_location:
                self._sync_profile_location(post.author_id, location_payload)
        return post

    def _sync_profile_location(self, user_id, location_payload):
        profile, _ = UserProfile.objects.get_or_create(user_id=user_id)
        apply_location_dto(profile, location_payload)
        profile.save()

    def get_location(self, obj):
        return serialize_location(obj)

    def get_author_employer_identity(self, obj):
        if obj.author.role != "employer":
            return ""
        try:
            return obj.author.profile.employer_identity or ""
        except Exception:
            return ""

    def get_author_school(self, obj):
        if obj.author.role != "teacher":
            return ""
        try:
            verified_school = obj.author.profile.verified_school_name or ""
        except Exception:
            verified_school = ""
        if verified_school:
            return verified_school
        try:
            return obj.author.resume.school or ""
        except Exception:
            return ""

    def get_author_is_student_verified(self, obj):
        if obj.author.role != "teacher":
            return False
        try:
            return bool(obj.author.profile.is_student_verified)
        except Exception:
            return False

    def get_author_success_rate(self, obj):
        completed = int(obj.author.completed_order_count or 0)
        failed = int(obj.author.cancel_or_fail_count or 0)
        ended = completed + failed
        if ended == 0:
            return 0
        return round((completed / ended) * 100, 2)

    def get_active_candidate_count(self, obj):
        annotated = getattr(obj, "active_candidate_count", None)
        if annotated is not None:
            return annotated
        from transactions.models import HireIntent

        return obj.hire_intents.filter(
            status__in=[
                HireIntent.Status.PENDING,
                HireIntent.Status.SELECTED,
                HireIntent.Status.FROZEN,
            ]
        ).count()

    def get_viewer_intent_status(self, obj):
        annotated = getattr(obj, "viewer_intent_status", None)
        if annotated is not None:
            return annotated
        request = self.context.get("request")
        if not request or request.user.is_anonymous or request.user.id == obj.author_id:
            return ""
        from transactions.models import HireIntent

        intent = obj.hire_intents.filter(candidate_user=request.user).order_by("-created_at").first()
        if not intent:
            return ""
        return intent.status

    def get_has_active_order(self, obj):
        annotated = getattr(obj, "has_active_order", None)
        if annotated is not None:
            return annotated
        from transactions.services import ACTIVE_ORDER_STATUSES

        return obj.match_orders.filter(status__in=ACTIVE_ORDER_STATUSES).exists()

    def get_is_audited(self, obj):
        records = list(
            MediaAuditRecord.objects.filter(
                target_type='post',
                target_id=str(obj.id),
            ).values_list('audit_status', flat=True)
        )
        if not records:
            return True
        return all(status == MediaAuditRecord.AuditStatus.APPROVED for status in records)

    def get_media_audit_status(self, obj):
        statuses = list(
            MediaAuditRecord.objects.filter(
                target_type='post',
                target_id=str(obj.id),
            ).values_list('audit_status', flat=True)
        )
        if not statuses:
            return 'approved'
        if any(status == MediaAuditRecord.AuditStatus.REJECTED for status in statuses):
            return 'rejected'
        if all(status == MediaAuditRecord.AuditStatus.APPROVED for status in statuses):
            return 'approved'
        return 'pending'
