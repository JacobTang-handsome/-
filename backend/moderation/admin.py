from django import forms
from django.contrib import admin, messages
from django.contrib.admin.helpers import ActionForm
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from posts.models import Post
from notifications.services import notify_post_audit_result
from profiles.models import Resume, UserProfile
from profiles.serializers import ResumeSerializer, UserProfileSerializer
from users.admin_audit import create_admin_audit_log

from .models import ModerationRecord, ModerationWhitelist, UserRiskProfile
from .services import apply_user_risk_delta


class ModerationActionForm(ActionForm):
    action_note = forms.CharField(required=False, label="审核备注")


@admin.register(ModerationRecord)
class ModerationRecordAdmin(admin.ModelAdmin):
    action_form = ModerationActionForm
    actions = [
        "approve_records",
        "reject_records",
        "mark_false_positive",
        "blacklist_users",
        "restrict_users",
        "clear_user_restrictions",
    ]
    list_display = (
        "id",
        "user",
        "content_type",
        "object_link",
        "result",
        "risk_level",
        "contact_type",
        "contact_leakage",
        "content_violation",
        "manual_status",
        "created_at",
    )
    list_filter = (
        "content_type",
        "result",
        "risk_level",
        "manual_status",
        "contact_type",
        "contact_leakage",
        "content_violation",
        "created_at",
    )
    search_fields = (
        "user__phone",
        "user__nickname",
        "user__wechat_openid",
        "raw_text",
        "normalized_text",
        "risk_tags",
        "matched_rules",
        "matched_keywords",
        "object_id",
    )
    readonly_fields = (
        "user",
        "content_type",
        "object_id",
        "object_link",
        "raw_text",
        "normalized_text",
        "result",
        "risk_level",
        "risk_score_delta",
        "risk_tags",
        "matched_rules",
        "matched_keywords",
        "contact_type",
        "contact_leakage",
        "content_violation",
        "reason",
        "message",
        "pending_payload",
        "user_risk_snapshot",
        "created_at",
        "updated_at",
    )
    raw_id_fields = ("user", "manual_reviewer")
    fields = (
        "user",
        "user_risk_snapshot",
        "content_type",
        "object_link",
        "object_id",
        "raw_text",
        "normalized_text",
        "result",
        "risk_level",
        "risk_score_delta",
        "risk_tags",
        "matched_rules",
        "matched_keywords",
        "contact_type",
        "contact_leakage",
        "content_violation",
        "reason",
        "message",
        "pending_payload",
        "manual_status",
        "manual_reviewer",
        "manual_note",
        "created_at",
        "updated_at",
    )
    list_per_page = 30

    @admin.display(description="业务对象")
    def object_link(self, obj):
        if obj.content_type == "post" and obj.object_id:
            return format_html('<a href="{}">帖子 #{}</a>', reverse("admin:posts_post_change", args=[obj.object_id]), obj.object_id)
        if obj.content_type in {"message", "feedback"} and obj.object_id:
            model = "usermessage" if obj.content_type == "message" else "userfeedback"
            label = "站内消息" if obj.content_type == "message" else "意见反馈"
            return format_html('<a href="{}">{} #{}</a>', reverse(f"admin:interactions_{model}_change", args=[obj.object_id]), label, obj.object_id)
        if obj.content_type in {"review", "order_report", "order_complaint"} and obj.object_id:
            model_map = {
                "review": "verifiedreview",
                "order_report": "orderreport",
                "order_complaint": "ordercomplaint",
            }
            label_map = {
                "review": "评价",
                "order_report": "订单举报",
                "order_complaint": "订单投诉",
            }
            return format_html('<a href="{}">{} #{}</a>', reverse(f"admin:transactions_{model_map[obj.content_type]}_change", args=[obj.object_id]), label_map[obj.content_type], obj.object_id)
        return obj.object_id or "-"

    @admin.display(description="用户风险")
    def user_risk_snapshot(self, obj):
        if not obj.user_id:
            return "-"
        profile = UserRiskProfile.objects.filter(user_id=obj.user_id).first()
        if not profile:
            return "风险分=0 等级=正常"
        return f"风险分={profile.score} 等级={profile.get_level_display()} 违规={profile.violation_count} 审核={profile.review_count} 限制={profile.restriction or '-'}"

    def _note(self, request):
        return (request.POST.get("action_note") or "").strip()

    @admin.action(description="通过")
    def approve_records(self, request, queryset):
        note = self._note(request)
        count = 0
        for record in queryset:
            record.manual_status = ModerationRecord.ManualStatus.APPROVED
            record.manual_reviewer = request.user
            record.manual_note = note
            record.save(update_fields=["manual_status", "manual_reviewer", "manual_note", "updated_at"])
            self._apply_target_status(record, approved=True)
            create_admin_audit_log(actor=request.user, obj=record, action_type="approve_moderation_record", note=note)
            count += 1
        self.message_user(request, f"已通过 {count} 条审核记录。", level=messages.SUCCESS)

    @admin.action(description="拒绝")
    def reject_records(self, request, queryset):
        note = self._note(request)
        count = 0
        for record in queryset:
            record.manual_status = ModerationRecord.ManualStatus.REJECTED
            record.manual_reviewer = request.user
            record.manual_note = note
            record.save(update_fields=["manual_status", "manual_reviewer", "manual_note", "updated_at"])
            self._apply_target_status(record, approved=False)
            if record.user_id:
                apply_user_risk_delta(user=record.user, delta=10, result="block")
            create_admin_audit_log(actor=request.user, obj=record, action_type="reject_moderation_record", note=note)
            count += 1
        self.message_user(request, f"已拒绝 {count} 条审核记录。", level=messages.SUCCESS)

    @admin.action(description="标记误判")
    def mark_false_positive(self, request, queryset):
        note = self._note(request)
        count = 0
        for record in queryset:
            record.manual_status = ModerationRecord.ManualStatus.FALSE_POSITIVE
            record.manual_reviewer = request.user
            record.manual_note = note
            record.save(update_fields=["manual_status", "manual_reviewer", "manual_note", "updated_at"])
            self._apply_target_status(record, approved=True)
            if record.user_id and record.risk_score_delta:
                apply_user_risk_delta(user=record.user, delta=-record.risk_score_delta, result="pass")
            create_admin_audit_log(actor=request.user, obj=record, action_type="false_positive_moderation_record", note=note)
            count += 1
        self.message_user(request, f"已标记 {count} 条误判。", level=messages.SUCCESS)

    @admin.action(description="封禁用户")
    def blacklist_users(self, request, queryset):
        note = self._note(request) or "后台内容审核封禁"
        user_ids = set(queryset.exclude(user_id__isnull=True).values_list("user_id", flat=True))
        for user in queryset.model._meta.get_field("user").remote_field.model.objects.filter(id__in=user_ids):
            user.is_blacklisted = True
            user.blacklist_reason = note
            user.save(update_fields=["is_blacklisted", "blacklist_reason"])
        self.message_user(request, f"已封禁 {len(user_ids)} 个用户。", level=messages.SUCCESS)

    @admin.action(description="限制用户")
    def restrict_users(self, request, queryset):
        note = self._note(request) or "后台内容审核限制"
        count = 0
        for user_id in set(queryset.exclude(user_id__isnull=True).values_list("user_id", flat=True)):
            profile, _ = UserRiskProfile.objects.get_or_create(user_id=user_id)
            profile.restriction = "manual_review_required"
            profile.restriction_reason = note
            profile.save(update_fields=["restriction", "restriction_reason", "updated_at"])
            profile.user.manual_review_required = True
            profile.user.manual_review_reason = note
            profile.user.save(update_fields=["manual_review_required", "manual_review_reason"])
            count += 1
        self.message_user(request, f"已限制 {count} 个用户。", level=messages.SUCCESS)

    @admin.action(description="解除限制")
    def clear_user_restrictions(self, request, queryset):
        count = 0
        for user_id in set(queryset.exclude(user_id__isnull=True).values_list("user_id", flat=True)):
            profile, _ = UserRiskProfile.objects.get_or_create(user_id=user_id)
            profile.restriction = ""
            profile.restriction_reason = ""
            profile.restricted_until = None
            profile.save(update_fields=["restriction", "restriction_reason", "restricted_until", "updated_at"])
            profile.user.manual_review_required = False
            profile.user.manual_review_reason = ""
            profile.user.save(update_fields=["manual_review_required", "manual_review_reason"])
            count += 1
        self.message_user(request, f"已解除 {count} 个用户限制。", level=messages.SUCCESS)

    def _apply_target_status(self, record, *, approved):
        if record.content_type in {"profile", "resume"}:
            if approved:
                self._apply_pending_profile_payload(record)
            return
        if record.content_type != "post" or not record.object_id:
            return
        post = Post.objects.filter(id=record.object_id).first()
        if not post:
            return
        if approved:
            post.review_status = Post.ReviewStatus.APPROVED
            post.review_note = record.manual_note[:255]
            post.reviewed_at = timezone.now()
            post.is_active = True
        else:
            post.review_status = Post.ReviewStatus.REJECTED
            post.review_note = record.manual_note[:255] or "内容审核拒绝"
            post.reviewed_at = timezone.now()
            post.is_active = False
        post.save(update_fields=["review_status", "review_note", "reviewed_at", "is_active", "updated_at"])
        notify_post_audit_result(post=post, approved=approved, note=record.manual_note)

    def _apply_pending_profile_payload(self, record):
        if not record.user_id or not record.pending_payload:
            return
        if record.content_type == "profile":
            instance = UserProfile.objects.filter(pk=record.object_id).first() if record.object_id else None
            serializer_class = UserProfileSerializer
            defaults = {"user": record.user}
        elif record.content_type == "resume":
            instance = Resume.objects.filter(pk=record.object_id).first() if record.object_id else None
            serializer_class = ResumeSerializer
            defaults = {"user": record.user}
        else:
            return

        if instance is None:
            model = UserProfile if record.content_type == "profile" else Resume
            instance = model.objects.filter(user=record.user).first()

        serializer = serializer_class(instance, data=record.pending_payload, partial=True)
        serializer.is_valid(raise_exception=True)
        saved = serializer.save(**defaults) if instance is None else serializer.save()
        if record.content_type in {"profile", "resume"} and not record.object_id:
            record.object_id = str(saved.id)
            record.save(update_fields=["object_id", "updated_at"])

@admin.register(UserRiskProfile)
class UserRiskProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "score", "level", "violation_count", "review_count", "restriction", "restricted_until", "updated_at")
    list_filter = ("level", "restriction")
    search_fields = ("user__phone", "user__nickname", "user__wechat_openid", "restriction_reason")
    raw_id_fields = ("user",)


@admin.register(ModerationWhitelist)
class ModerationWhitelistAdmin(admin.ModelAdmin):
    list_display = ("whitelist_type", "value", "content_type", "is_active", "updated_at")
    list_filter = ("whitelist_type", "content_type", "is_active")
    search_fields = ("value", "note")
