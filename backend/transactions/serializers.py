from django.utils import timezone
from rest_framework import serializers

from posts.serializers import PostSerializer
from users.serializers import UserSerializer

from .models import AgreementConsentRecord, ContactUnlock, HireIntent, MatchOrder, OrderComplaint, OrderReport, VerifiedReview, WalletLedger


ORDER_FLOW_TITLES = [
    "发布方发布帖子",
    "浏览联系方发送联系意向",
    "发布方选择意向",
    "浏览联系方确认继续",
    "发布方支付防欺诈保证金",
    "浏览联系方支付防欺诈保证金",
    "浏览联系方支付信息服务费",
    "系统释放双方联系方式",
    "72小时联系保障",
    "自动完成 / 投诉处理",
]

COMPLAINT_PHASE_STATUSES = {
    MatchOrder.Status.COMPLAINT_OPENED,
    MatchOrder.Status.COMPLAINT_UNDER_REVIEW,
    MatchOrder.Status.COMPLAINT_EXTENDED,
    MatchOrder.Status.COMPLAINT_RESOLVED_VALID,
    MatchOrder.Status.COMPLAINT_RESOLVED_INVALID,
    MatchOrder.Status.COMPLAINT_RESOLVED_BOTH_FAULT,
    MatchOrder.Status.COMPLAINT_RESOLVED_UNABLE_TO_DETERMINE,
}

CANCELLED_PHASE_STATUSES = {
    MatchOrder.Status.CANCELLED_BEFORE_RELEASE,
    MatchOrder.Status.EXPIRED_BEFORE_PAYMENT,
    MatchOrder.Status.REFUNDING,
    MatchOrder.Status.REFUNDED,
    MatchOrder.Status.PARTIALLY_REFUNDED,
    MatchOrder.Status.FAILED_REFUNDED,
    MatchOrder.Status.CLOSED,
}


def _viewer_side(request, order):
    if not request or request.user.is_anonymous:
        return ""
    if request.user.id == order.publisher_user_id:
        return "publisher"
    if request.user.id == order.candidate_user_id:
        return "candidate"
    return ""


def _remaining_seconds(deadline):
    if not deadline:
        return 0
    return max(int((deadline - timezone.now()).total_seconds()), 0)


def _latest_complaint(order):
    prefetched = getattr(order, "_prefetched_objects_cache", {}).get("complaints")
    if prefetched is not None:
        return prefetched[0] if prefetched else None
    return order.complaints.order_by("-created_at").first()


def _extract_user_wechat_contact(user):
    if not user:
        return ""
    candidates = [
        getattr(user, "wechat_id", ""),
        getattr(user, "weixin_id", ""),
    ]
    profile = getattr(user, "profile", None)
    if profile:
        candidates.extend([
            getattr(profile, "wechat_id", ""),
            getattr(profile, "wechat_no", ""),
            getattr(profile, "weixin_id", ""),
            getattr(profile, "contact_wechat", ""),
        ])
    resume = getattr(user, "resume", None)
    if resume:
        candidates.extend([
            getattr(resume, "wechat_id", ""),
            getattr(resume, "weixin_id", ""),
            getattr(resume, "contact_wechat", ""),
        ])
    for value in candidates:
        clean = str(value or "").strip()
        if clean:
            return clean
    return ""


def _derive_order_display(order, viewer_side):
    publisher_paid = bool(order.publisher_deposit_paid_at)
    candidate_paid = bool(order.candidate_deposit_paid_at)
    info_fee_paid = bool(order.info_fee_paid_at)
    contact_released = bool(order.contact_unlocked_at)
    payment_remaining_seconds = _remaining_seconds(order.payment_deadline_at)
    protection_remaining_seconds = _remaining_seconds(order.protection_deadline_at)

    base = {
        "can_confirm_continue": False,
        "can_pay_publisher_deposit": False,
        "can_pay_candidate_deposit": False,
        "can_pay_info_fee": False,
        "can_view_contact": False,
        "can_complain": False,
        "payment_remaining_seconds": payment_remaining_seconds,
        "protection_remaining_seconds": protection_remaining_seconds,
    }

    if order.status == MatchOrder.Status.VIEWER_CONFIRM_PENDING:
        is_candidate = viewer_side == "candidate"
        return {
            **base,
            "display_status": "等待你确认继续" if is_candidate else "等待对方确认继续",
            "status_tag": "已选中",
            "current_step": 4,
            "next_action": "confirm_continue" if is_candidate else "wait_other",
            "next_action_text": "确认后将进入48小时付款期，付款完成前不会释放联系方式。",
            "status_description": "你已被发布方选中。确认继续后，订单将进入48小时付款期，付款完成前不会释放联系方式。",
            "primary_action_text": "确认继续" if is_candidate else "等待对方确认继续",
            "can_confirm_continue": is_candidate,
        }

    if order.status in COMPLAINT_PHASE_STATUSES:
        is_open = order.status in {
            MatchOrder.Status.COMPLAINT_OPENED,
            MatchOrder.Status.COMPLAINT_UNDER_REVIEW,
            MatchOrder.Status.COMPLAINT_EXTENDED,
        }
        return {
            **base,
            "display_status": "投诉处理中" if is_open else order.get_status_display(),
            "status_tag": "投诉中" if is_open else "投诉结果",
            "current_step": 10,
            "next_action": "view_complaint",
            "next_action_text": "相关资金已冻结，后台将根据投诉结论处理。",
            "status_description": "订单已进入投诉处理流程，相关资金当前处于冻结或待处理状态。",
            "primary_action_text": "查看投诉进度",
            "can_view_contact": contact_released,
        }

    if order.status == MatchOrder.Status.COMPLETED:
        return {
            **base,
            "display_status": "订单已完成",
            "status_tag": "已完成",
            "current_step": 10,
            "next_action": "view_wallet",
            "next_action_text": "72小时内无投诉，保证金将按规则原路退回，信息服务费不退。",
            "status_description": "订单已完成。若72小时保障期内无投诉，双方保证金按规则原路退回。",
            "primary_action_text": "查看资金流水",
            "can_view_contact": contact_released,
        }

    if order.status in CANCELLED_PHASE_STATUSES:
        return {
            **base,
            "display_status": "已自动取消" if order.status == MatchOrder.Status.EXPIRED_BEFORE_PAYMENT else "已取消",
            "status_tag": "已取消",
            "current_step": 5 if not publisher_paid else 6 if not candidate_paid else 7 if not info_fee_paid else 8,
            "next_action": "back_to_list",
            "next_action_text": "联系方式未释放前已支付款项将按规则退款，超时取消不算违规，不直接扣保证金。",
            "status_description": "订单已取消。若联系方式尚未释放，已支付款项将按规则退款。",
            "primary_action_text": "返回合作进度",
        }

    if contact_released or order.status in {
        MatchOrder.Status.CONTACT_RELEASED,
        MatchOrder.Status.PROTECTION_ACTIVE,
        MatchOrder.Status.INFO_FEE_PAID,
    }:
        return {
            **base,
            "display_status": "72小时联系保障期中",
            "status_tag": "保障期中",
            "current_step": 9,
            "next_action": "view_contact",
            "next_action_text": "请及时联系对方。如联系方式无效或核心信息严重虚假，可在保障期内投诉。",
            "status_description": "联系方式已释放。当前处于72小时有效联系保障期，平台只保障联系方式真实有效和核心信息无严重虚假。",
            "primary_action_text": "查看联系方式",
            "can_view_contact": True,
            "can_complain": True,
        }

    if publisher_paid and candidate_paid:
        is_candidate = viewer_side == "candidate"
        return {
            **base,
            "display_status": "等待你支付信息服务费" if is_candidate else "等待对方支付信息服务费",
            "status_tag": "付款中",
            "current_step": 7,
            "next_action": "pay_info_fee" if is_candidate else "wait_other",
            "next_action_text": "支付成功后，系统将释放双方联系方式。",
            "status_description": "双方防欺诈保证金均已支付。浏览联系方支付信息服务费后，系统才会释放联系方式。",
            "primary_action_text": "支付信息服务费" if is_candidate else "等待对方支付信息服务费",
            "can_pay_info_fee": is_candidate,
        }

    if candidate_paid and not publisher_paid:
        is_publisher = viewer_side == "publisher"
        return {
            **base,
            "display_status": "等待你支付防欺诈保证金" if is_publisher else "等待发布方支付防欺诈保证金",
            "status_tag": "付款中",
            "current_step": 5,
            "next_action": "pay_publisher_deposit" if is_publisher else "wait_other",
            "next_action_text": "发布方完成支付后，双方保证金将全部就绪，之后才能继续支付信息服务费。",
            "status_description": "浏览联系方已先支付防欺诈保证金，当前还需发布方完成保证金支付。",
            "primary_action_text": "支付100元防欺诈保证金" if is_publisher else "等待发布方支付保证金",
            "can_pay_publisher_deposit": is_publisher,
        }

    if publisher_paid and not candidate_paid:
        is_candidate = viewer_side == "candidate"
        return {
            **base,
            "display_status": "等待你支付防欺诈保证金" if is_candidate else "等待浏览联系方支付防欺诈保证金",
            "status_tag": "付款中",
            "current_step": 6,
            "next_action": "pay_candidate_deposit" if is_candidate else "wait_other",
            "next_action_text": "支付保证金后，双方保证金完成即可继续支付信息服务费。",
            "status_description": "发布方防欺诈保证金已支付。浏览联系方完成保证金支付后，才能继续支付信息服务费。",
            "primary_action_text": "支付100元防欺诈保证金" if is_candidate else "等待浏览联系方支付保证金",
            "can_pay_candidate_deposit": is_candidate,
        }

    is_publisher = viewer_side == "publisher"
    return {
        **base,
        "display_status": "等待你支付防欺诈保证金" if is_publisher else "等待发布方支付防欺诈保证金",
        "status_tag": "付款中",
        "current_step": 5,
        "next_action": "pay_publisher_deposit" if is_publisher else "wait_other",
        "next_action_text": "确认继续后已进入48小时付款期。请按顺序完成付款，付款完成前不会释放联系方式。",
        "status_description": "订单已进入48小时付款期。发布方需先支付防欺诈保证金，超时未完成将自动取消。",
        "primary_action_text": "支付100元防欺诈保证金" if is_publisher else "等待发布方支付保证金",
        "can_pay_publisher_deposit": is_publisher,
    }


def _build_flow_steps(order, meta):
    current_step = meta["current_step"]
    is_cancelled = order.status in CANCELLED_PHASE_STATUSES
    is_completed = order.status == MatchOrder.Status.COMPLETED
    is_complaint = order.status in COMPLAINT_PHASE_STATUSES
    publisher_paid = bool(order.publisher_deposit_paid_at)
    candidate_paid = bool(order.candidate_deposit_paid_at)
    info_fee_paid = bool(order.info_fee_paid_at)
    contact_released = bool(order.contact_unlocked_at)

    steps = []
    for index, title in enumerate(ORDER_FLOW_TITLES, start=1):
        if index <= 3:
            state = "done"
        elif is_cancelled:
            state = "cancelled" if index >= current_step else "done"
        elif is_completed:
            state = "done"
        elif is_complaint:
            state = "current" if index == 10 else "done"
        elif index == 4:
            state = "done" if order.viewer_confirmed_at else "current"
        elif index == 5:
            state = "done" if publisher_paid else "current" if current_step == 5 else "pending"
        elif index == 6:
            state = "done" if candidate_paid else "current" if current_step == 6 else "pending"
        elif index == 7:
            state = "done" if info_fee_paid else "current" if current_step == 7 else "pending"
        elif index == 8:
            state = "done" if contact_released else "current" if current_step == 8 else "pending"
        elif index == 9:
            state = "done" if is_completed else "current" if current_step == 9 else "pending"
        else:
            state = "pending"
        steps.append({"key": f"step_{index}", "title": title, "status": state})
    return steps


class HireIntentSerializer(serializers.ModelSerializer):
    post_detail = PostSerializer(source="post", read_only=True)
    candidate_user_detail = UserSerializer(source="candidate_user", read_only=True)
    publisher_user_detail = UserSerializer(source="publisher_user", read_only=True)
    order_id = serializers.IntegerField(source="order.id", read_only=True)

    class Meta:
        model = HireIntent
        fields = [
            "id",
            "post",
            "post_detail",
            "candidate_user",
            "candidate_user_detail",
            "publisher_user",
            "publisher_user_detail",
            "status",
            "order_id",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "candidate_user",
            "candidate_user_detail",
            "publisher_user",
            "publisher_user_detail",
            "status",
            "order_id",
            "created_at",
            "updated_at",
            "post_detail",
        ]


class ContactUnlockSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactUnlock
        fields = [
            "id",
            "unlock_reason",
            "publisher_contact_phone",
            "candidate_contact_phone",
            "unlocked_at",
        ]
        read_only_fields = fields


class MatchOrderSerializer(serializers.ModelSerializer):
    post_detail = PostSerializer(source="post", read_only=True)
    publisher_user_detail = UserSerializer(source="publisher_user", read_only=True)
    candidate_user_detail = UserSerializer(source="candidate_user", read_only=True)
    intent_detail = HireIntentSerializer(source="intent", read_only=True)
    contact_unlock_detail = serializers.SerializerMethodField()
    contact_phone_visible = serializers.SerializerMethodField()
    viewer_side = serializers.SerializerMethodField()
    safety_notice_required = serializers.SerializerMethodField()
    safety_notice_text = serializers.SerializerMethodField()
    title = serializers.SerializerMethodField()
    publisher_name = serializers.SerializerMethodField()
    candidate_name = serializers.SerializerMethodField()
    current_user_role = serializers.SerializerMethodField()
    raw_status = serializers.CharField(source="status", read_only=True)
    display_status = serializers.SerializerMethodField()
    status_tag = serializers.SerializerMethodField()
    current_step = serializers.SerializerMethodField()
    next_action = serializers.SerializerMethodField()
    next_action_text = serializers.SerializerMethodField()
    status_description = serializers.SerializerMethodField()
    primary_action_text = serializers.SerializerMethodField()
    can_confirm_continue = serializers.SerializerMethodField()
    can_pay_publisher_deposit = serializers.SerializerMethodField()
    can_pay_candidate_deposit = serializers.SerializerMethodField()
    can_pay_info_fee = serializers.SerializerMethodField()
    can_view_contact = serializers.SerializerMethodField()
    can_complain = serializers.SerializerMethodField()
    publisher_deposit_paid = serializers.SerializerMethodField()
    candidate_deposit_paid = serializers.SerializerMethodField()
    info_fee_paid = serializers.SerializerMethodField()
    contact_released = serializers.SerializerMethodField()
    payment_deadline = serializers.DateTimeField(source="payment_deadline_at", read_only=True)
    payment_remaining_seconds = serializers.SerializerMethodField()
    protection_deadline = serializers.DateTimeField(source="protection_deadline_at", read_only=True)
    protection_remaining_seconds = serializers.SerializerMethodField()
    complaint_status = serializers.SerializerMethodField()
    refund_status = serializers.SerializerMethodField()
    latest_complaint_id = serializers.SerializerMethodField()
    contact_info = serializers.SerializerMethodField()
    flow_steps = serializers.SerializerMethodField()

    class Meta:
        model = MatchOrder
        fields = [
            "id",
            "post",
            "post_detail",
            "intent",
            "intent_detail",
            "publisher_user",
            "publisher_user_detail",
            "candidate_user",
            "candidate_user_detail",
            "status",
            "raw_status",
            "title",
            "publisher_name",
            "candidate_name",
            "current_user_role",
            "display_status",
            "status_tag",
            "current_step",
            "next_action",
            "next_action_text",
            "status_description",
            "primary_action_text",
            "can_confirm_continue",
            "can_pay_publisher_deposit",
            "can_pay_candidate_deposit",
            "can_pay_info_fee",
            "can_view_contact",
            "can_complain",
            "publisher_deposit_amount",
            "publisher_deposit_amount_fen",
            "candidate_deposit_amount",
            "candidate_deposit_amount_fen",
            "info_fee_amount",
            "info_fee_amount_fen",
            "publisher_deposit_paid",
            "candidate_deposit_paid",
            "info_fee_paid",
            "publisher_confirmed_at",
            "viewer_confirmed_at",
            "payment_deadline_at",
            "payment_deadline",
            "payment_remaining_seconds",
            "publisher_deposit_paid_at",
            "candidate_deposit_paid_at",
            "info_fee_paid_at",
            "publisher_success_confirmed_at",
            "candidate_success_confirmed_at",
            "publisher_fail_confirmed_at",
            "candidate_fail_confirmed_at",
            "cooling_off_until",
            "failure_finalized_at",
            "contact_unlocked_at",
            "contact_released",
            "protection_started_at",
            "protection_deadline_at",
            "protection_deadline",
            "protection_remaining_seconds",
            "completed_at",
            "cancelled_at",
            "cancel_reason",
            "has_complaint",
            "complaint_freeze_at",
            "complaint_status",
            "latest_complaint_id",
            "report_window_open",
            "fraud_confirmed",
            "risk_score",
            "risk_flags",
            "risk_level",
            "manual_review_required",
            "viewer_side",
            "contact_phone_visible",
            "contact_unlock_detail",
            "contact_info",
            "safety_notice_required",
            "safety_notice_text",
            "flow_steps",
            "refund_status",
            "publisher_result_feedback",
            "candidate_result_feedback",
            "publisher_result_feedback_at",
            "candidate_result_feedback_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def _display_meta(self, obj):
        cached = getattr(obj, "_display_meta_cache", None)
        if cached is not None:
            return cached
        cached = _derive_order_display(obj, self.get_viewer_side(obj))
        setattr(obj, "_display_meta_cache", cached)
        return cached

    def get_viewer_side(self, obj):
        return _viewer_side(self.context.get("request"), obj)

    def get_contact_phone_visible(self, obj):
        viewer_side = self.get_viewer_side(obj)
        if not viewer_side or not obj.contact_unlocked_at or not hasattr(obj, "contact_unlock"):
            return ""
        if viewer_side == "publisher":
            return obj.contact_unlock.candidate_contact_phone
        return obj.contact_unlock.publisher_contact_phone

    def get_contact_unlock_detail(self, obj):
        if not self.get_can_view_contact(obj) or not hasattr(obj, "contact_unlock"):
            return None
        return ContactUnlockSerializer(obj.contact_unlock, context=self.context).data

    def get_safety_notice_required(self, obj):
        return bool((not obj.contact_unlocked_at) and obj.status in {MatchOrder.Status.DEPOSITS_PAID, MatchOrder.Status.INFO_FEE_PENDING})

    def get_safety_notice_text(self, obj):
        return "线下联系请勿提前转账，不点击陌生链接，不泄露验证码。 如遇异常沟通或诱导私下交易，请立即在订单内提交投诉。"

    def get_title(self, obj):
        return getattr(obj.post, "subject", "") or "未命名帖子"

    def get_publisher_name(self, obj):
        return getattr(obj.publisher_user, "nickname", "") or getattr(obj.publisher_user, "phone", "") or "匿名用户"

    def get_candidate_name(self, obj):
        return getattr(obj.candidate_user, "nickname", "") or getattr(obj.candidate_user, "phone", "") or "匿名用户"

    def get_current_user_role(self, obj):
        return self.get_viewer_side(obj)

    def get_display_status(self, obj):
        return self._display_meta(obj)["display_status"]

    def get_status_tag(self, obj):
        return self._display_meta(obj)["status_tag"]

    def get_current_step(self, obj):
        return self._display_meta(obj)["current_step"]

    def get_next_action(self, obj):
        return self._display_meta(obj)["next_action"]

    def get_next_action_text(self, obj):
        return self._display_meta(obj)["next_action_text"]

    def get_status_description(self, obj):
        return self._display_meta(obj)["status_description"]

    def get_primary_action_text(self, obj):
        return self._display_meta(obj)["primary_action_text"]

    def get_can_confirm_continue(self, obj):
        return self._display_meta(obj)["can_confirm_continue"]

    def get_can_pay_publisher_deposit(self, obj):
        return self._display_meta(obj)["can_pay_publisher_deposit"]

    def get_can_pay_candidate_deposit(self, obj):
        return self._display_meta(obj)["can_pay_candidate_deposit"]

    def get_can_pay_info_fee(self, obj):
        return self._display_meta(obj)["can_pay_info_fee"]

    def get_can_view_contact(self, obj):
        return self._display_meta(obj)["can_view_contact"]

    def get_can_complain(self, obj):
        return self._display_meta(obj)["can_complain"]

    def get_publisher_deposit_paid(self, obj):
        return bool(obj.publisher_deposit_paid_at)

    def get_candidate_deposit_paid(self, obj):
        return bool(obj.candidate_deposit_paid_at)

    def get_info_fee_paid(self, obj):
        return bool(obj.info_fee_paid_at)

    def get_contact_released(self, obj):
        return bool(obj.contact_unlocked_at)

    def get_payment_remaining_seconds(self, obj):
        return self._display_meta(obj)["payment_remaining_seconds"]

    def get_protection_remaining_seconds(self, obj):
        return self._display_meta(obj)["protection_remaining_seconds"]

    def get_complaint_status(self, obj):
        latest = _latest_complaint(obj)
        return latest.status if latest else ""

    def get_latest_complaint_id(self, obj):
        latest = _latest_complaint(obj)
        return latest.id if latest else None

    def get_refund_status(self, obj):
        if obj.status in {MatchOrder.Status.REFUNDING, MatchOrder.Status.PARTIALLY_REFUNDED}:
            return "refunding"
        if obj.status in {MatchOrder.Status.REFUNDED, MatchOrder.Status.FAILED_REFUNDED}:
            return "refunded"
        if obj.status == MatchOrder.Status.COMPLETED:
            return "deposit_refund_pending_or_done"
        return ""

    def get_contact_info(self, obj):
        if not self.get_can_view_contact(obj) or not hasattr(obj, "contact_unlock"):
            return None
        publisher_wechat = _extract_user_wechat_contact(obj.publisher_user)
        candidate_wechat = _extract_user_wechat_contact(obj.candidate_user)
        viewer_side = self.get_viewer_side(obj)
        return {
            "publisher_name": self.get_publisher_name(obj),
            "publisher_phone": obj.contact_unlock.publisher_contact_phone,
            "publisher_wechat": publisher_wechat,
            "candidate_name": self.get_candidate_name(obj),
            "candidate_phone": obj.contact_unlock.candidate_contact_phone,
            "candidate_wechat": candidate_wechat,
            "viewer_phone_visible": self.get_contact_phone_visible(obj),
            "viewer_wechat_visible": candidate_wechat if viewer_side == "publisher" else publisher_wechat,
        }

    def get_flow_steps(self, obj):
        return _build_flow_steps(obj, self._display_meta(obj))


class WalletLedgerSerializer(serializers.ModelSerializer):
    user_detail = UserSerializer(source="user", read_only=True)

    class Meta:
        model = WalletLedger
        fields = [
            "id",
            "user",
            "user_detail",
            "order",
            "entry_type",
            "amount",
            "description",
            "metadata",
            "created_at",
        ]
        read_only_fields = fields


class AgreementConsentRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgreementConsentRecord
        fields = [
            "id",
            "user",
            "order",
            "agreement_type",
            "agreement_version",
            "agreed_at",
            "ip_address",
            "user_agent",
            "scene",
            "must_scroll_to_bottom",
            "scrolled_to_bottom_at",
            "checked_agreement_at",
            "created_at",
        ]
        read_only_fields = ["id", "user", "ip_address", "user_agent", "created_at"]


class VerifiedReviewSerializer(serializers.ModelSerializer):
    reviewer_detail = UserSerializer(source="reviewer", read_only=True)
    reviewee_detail = UserSerializer(source="reviewee", read_only=True)
    order_detail = MatchOrderSerializer(source="order", read_only=True)

    class Meta:
        model = VerifiedReview
        fields = [
            "id",
            "order",
            "order_detail",
            "reviewer",
            "reviewer_detail",
            "reviewee",
            "reviewee_detail",
            "score",
            "tags",
            "content",
            "is_verified",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "reviewer",
            "reviewer_detail",
            "order_detail",
            "reviewee_detail",
            "is_verified",
            "created_at",
        ]

    def validate_score(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("score must be between 1 and 5")
        return value

    def validate(self, attrs):
        request = self.context["request"]
        order = attrs["order"]
        reviewee = attrs["reviewee"]
        if order.status != MatchOrder.Status.COMPLETED:
            raise serializers.ValidationError("Only completed orders can be reviewed.")
        if request.user.id not in {order.publisher_user_id, order.candidate_user_id}:
            raise serializers.ValidationError("You are not part of this order.")
        if reviewee.id not in {order.publisher_user_id, order.candidate_user_id} or reviewee.id == request.user.id:
            raise serializers.ValidationError("reviewee must be the other party.")
        if VerifiedReview.objects.filter(order=order, reviewer=request.user).exists():
            raise serializers.ValidationError("You have already reviewed this order.")
        return attrs


class OrderReportSerializer(serializers.ModelSerializer):
    reporter_detail = UserSerializer(source="reporter", read_only=True)
    reported_user_detail = UserSerializer(source="reported_user", read_only=True)

    class Meta:
        model = OrderReport
        fields = [
            "id",
            "order",
            "reporter",
            "reporter_detail",
            "reported_user",
            "reported_user_detail",
            "reason_type",
            "evidence_urls",
            "status",
            "decision",
            "created_at",
            "resolved_at",
        ]
        read_only_fields = [
            "id",
            "reporter",
            "reporter_detail",
            "reported_user_detail",
            "status",
            "decision",
            "created_at",
            "resolved_at",
        ]

    def validate(self, attrs):
        request = self.context["request"]
        order = attrs["order"]
        reported_user = attrs["reported_user"]

        allowed_statuses = {
            MatchOrder.Status.PENDING_FAIL_CONFIRMATION,
            MatchOrder.Status.COOLING_OFF,
            MatchOrder.Status.REPORTED,
        }
        if order.status not in allowed_statuses or not order.report_window_open:
            raise serializers.ValidationError("Reports are only allowed during the failure cooling period.")
        if not order.cooling_off_until:
            raise serializers.ValidationError("This order does not have an active cooling window.")
        if request.user.id not in {order.publisher_user_id, order.candidate_user_id}:
            raise serializers.ValidationError("You are not part of this order.")
        other_party_id = order.candidate_user_id if request.user.id == order.publisher_user_id else order.publisher_user_id
        if reported_user.id != other_party_id:
            raise serializers.ValidationError("reported_user must be the counterparty.")
        if OrderReport.objects.filter(order=order, reporter=request.user).exists():
            raise serializers.ValidationError("You have already reported this order.")
        return attrs


class OrderComplaintSerializer(serializers.ModelSerializer):
    submitter_detail = UserSerializer(source="submitter", read_only=True)
    target_user_detail = UserSerializer(source="target_user", read_only=True)
    complaint_type_options = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = OrderComplaint
        fields = [
            "id",
            "order",
            "submitter",
            "submitter_detail",
            "target_user",
            "target_user_detail",
            "complaint_type",
            "complaint_type_options",
            "reason",
            "evidence_urls",
            "status",
            "respondent_reply",
            "respondent_replied_at",
            "respondent_deadline_at",
            "review_started_at",
            "review_deadline_at",
            "review_extended_once",
            "review_extended_until",
            "resolution",
            "resolved_at",
            "admin_reply",
            "appeal_status",
            "appeal_count",
            "appeal_reason",
            "appeal_evidence_urls",
            "appeal_submitted_at",
            "appeal_admin_reply",
            "appeal_resolved_at",
            "penalty_finalized_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "submitter",
            "submitter_detail",
            "target_user_detail",
            "complaint_type_options",
            "status",
            "admin_reply",
            "respondent_reply",
            "respondent_replied_at",
            "respondent_deadline_at",
            "review_started_at",
            "review_deadline_at",
            "review_extended_once",
            "review_extended_until",
            "resolution",
            "resolved_at",
            "appeal_status",
            "appeal_count",
            "appeal_submitted_at",
            "appeal_admin_reply",
            "appeal_resolved_at",
            "penalty_finalized_at",
            "created_at",
            "updated_at",
        ]

    def get_complaint_type_options(self, obj):
        return [{"value": value, "label": label} for value, label in OrderComplaint.ComplaintType.choices]

    def validate_reason(self, value):
        value = (value or "").strip()
        if len(value) < 5:
            raise serializers.ValidationError("reason must contain at least 5 characters.")
        if len(value) > 2000:
            raise serializers.ValidationError("reason must be no more than 2000 characters.")
        return value

    def validate(self, attrs):
        request = self.context["request"]
        order = attrs["order"]
        target_user = attrs.get("target_user")

        if request.user.id not in {order.publisher_user_id, order.candidate_user_id}:
            raise serializers.ValidationError("You are not part of this order.")
        if target_user:
            other_party_id = order.candidate_user_id if request.user.id == order.publisher_user_id else order.publisher_user_id
            if target_user.id != other_party_id:
                raise serializers.ValidationError("target_user must be the counterparty.")
        if OrderComplaint.objects.filter(order=order, submitter=request.user).exists():
            raise serializers.ValidationError("You have already submitted feedback for this order.")

        allowed_order_statuses = {
            MatchOrder.Status.CONTACT_RELEASED,
            MatchOrder.Status.PROTECTION_ACTIVE,
            MatchOrder.Status.COMPLAINT_OPENED,
            MatchOrder.Status.COMPLAINT_UNDER_REVIEW,
            MatchOrder.Status.COMPLAINT_EXTENDED,
        }
        if order.status not in allowed_order_statuses:
            raise serializers.ValidationError("Complaints are only allowed after contact release within the protection flow.")

        evidence = attrs.get("evidence_urls") or []
        complaint_type = attrs.get("complaint_type")
        if complaint_type != OrderComplaint.ComplaintType.OTHER_SERIOUS and len(evidence) < 1:
            raise serializers.ValidationError("At least one evidence item is required for this complaint type.")

        return attrs
