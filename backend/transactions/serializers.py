from rest_framework import serializers

from posts.serializers import PostSerializer
from users.serializers import UserSerializer

from .models import AgreementConsentRecord, ContactUnlock, HireIntent, MatchOrder, OrderComplaint, OrderReport, VerifiedReview, WalletLedger


class HireIntentSerializer(serializers.ModelSerializer):
    post_detail = PostSerializer(source='post', read_only=True)
    candidate_user_detail = UserSerializer(source='candidate_user', read_only=True)
    publisher_user_detail = UserSerializer(source='publisher_user', read_only=True)
    order_id = serializers.IntegerField(source='order.id', read_only=True)

    class Meta:
        model = HireIntent
        fields = [
            'id',
            'post',
            'post_detail',
            'candidate_user',
            'candidate_user_detail',
            'publisher_user',
            'publisher_user_detail',
            'status',
            'order_id',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'candidate_user',
            'candidate_user_detail',
            'publisher_user',
            'publisher_user_detail',
            'status',
            'order_id',
            'created_at',
            'updated_at',
            'post_detail',
        ]


class ContactUnlockSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactUnlock
        fields = [
            'id',
            'unlock_reason',
            'publisher_contact_phone',
            'candidate_contact_phone',
            'unlocked_at',
        ]
        read_only_fields = fields


class MatchOrderSerializer(serializers.ModelSerializer):
    post_detail = PostSerializer(source='post', read_only=True)
    publisher_user_detail = UserSerializer(source='publisher_user', read_only=True)
    candidate_user_detail = UserSerializer(source='candidate_user', read_only=True)
    intent_detail = HireIntentSerializer(source='intent', read_only=True)
    contact_unlock_detail = ContactUnlockSerializer(source='contact_unlock', read_only=True)
    contact_phone_visible = serializers.SerializerMethodField()
    viewer_side = serializers.SerializerMethodField()
    safety_notice_required = serializers.SerializerMethodField()
    safety_notice_text = serializers.SerializerMethodField()

    class Meta:
        model = MatchOrder
        fields = [
            'id',
            'post',
            'post_detail',
            'intent',
            'intent_detail',
            'publisher_user',
            'publisher_user_detail',
            'candidate_user',
            'candidate_user_detail',
            'status',
            'publisher_deposit_amount',
            'publisher_deposit_amount_fen',
            'candidate_deposit_amount',
            'candidate_deposit_amount_fen',
            'info_fee_amount',
            'info_fee_amount_fen',
            'publisher_confirmed_at',
            'viewer_confirmed_at',
            'payment_deadline_at',
            'publisher_deposit_paid_at',
            'candidate_deposit_paid_at',
            'info_fee_paid_at',
            'publisher_success_confirmed_at',
            'candidate_success_confirmed_at',
            'publisher_fail_confirmed_at',
            'candidate_fail_confirmed_at',
            'cooling_off_until',
            'failure_finalized_at',
            'contact_unlocked_at',
            'protection_started_at',
            'protection_deadline_at',
            'completed_at',
            'cancelled_at',
            'cancel_reason',
            'has_complaint',
            'complaint_freeze_at',
            'report_window_open',
            'fraud_confirmed',
            'risk_score',
            'risk_flags',
            'risk_level',
            'manual_review_required',
            'viewer_side',
            'contact_phone_visible',
            'contact_unlock_detail',
            'safety_notice_required',
            'safety_notice_text',
            'publisher_result_feedback',
            'candidate_result_feedback',
            'publisher_result_feedback_at',
            'candidate_result_feedback_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields

    def get_viewer_side(self, obj):
        request = self.context.get('request')
        if not request or request.user.is_anonymous:
            return ''
        if request.user.id == obj.publisher_user_id:
            return 'publisher'
        if request.user.id == obj.candidate_user_id:
            return 'candidate'
        return ''

    def get_contact_phone_visible(self, obj):
        request = self.context.get('request')
        if not request or request.user.is_anonymous:
            return ''
        if not obj.contact_unlocked_at or not hasattr(obj, 'contact_unlock'):
            return ''
        if request.user.id == obj.publisher_user_id:
            return obj.contact_unlock.candidate_contact_phone
        if request.user.id == obj.candidate_user_id:
            return obj.contact_unlock.publisher_contact_phone
        return ''

    def get_safety_notice_required(self, obj):
        return bool(
            (not obj.contact_unlocked_at)
            and obj.status in {MatchOrder.Status.DEPOSITS_PAID, MatchOrder.Status.INFO_FEE_PENDING}
        )

    def get_safety_notice_text(self, obj):
        return (
            '线下联系请勿提前转账，不点击陌生链接，不泄露验证码。'
            ' 如遇异常沟通或诱导私下交易，请立即在订单内提交投诉。'
        )


class WalletLedgerSerializer(serializers.ModelSerializer):
    user_detail = UserSerializer(source='user', read_only=True)

    class Meta:
        model = WalletLedger
        fields = [
            'id',
            'user',
            'user_detail',
            'order',
            'entry_type',
            'amount',
            'description',
            'metadata',
            'created_at',
        ]
        read_only_fields = fields


class AgreementConsentRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgreementConsentRecord
        fields = [
            'id',
            'user',
            'order',
            'agreement_type',
            'agreement_version',
            'agreed_at',
            'ip_address',
            'user_agent',
            'scene',
            'must_scroll_to_bottom',
            'scrolled_to_bottom_at',
            'checked_agreement_at',
            'created_at',
        ]
        read_only_fields = ['id', 'user', 'ip_address', 'user_agent', 'created_at']


class VerifiedReviewSerializer(serializers.ModelSerializer):
    reviewer_detail = UserSerializer(source='reviewer', read_only=True)
    reviewee_detail = UserSerializer(source='reviewee', read_only=True)
    order_detail = MatchOrderSerializer(source='order', read_only=True)

    class Meta:
        model = VerifiedReview
        fields = [
            'id',
            'order',
            'order_detail',
            'reviewer',
            'reviewer_detail',
            'reviewee',
            'reviewee_detail',
            'score',
            'tags',
            'content',
            'is_verified',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'reviewer',
            'reviewer_detail',
            'order_detail',
            'reviewee_detail',
            'is_verified',
            'created_at',
        ]

    def validate_score(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError('score must be between 1 and 5')
        return value

    def validate(self, attrs):
        request = self.context['request']
        order = attrs['order']
        reviewee = attrs['reviewee']
        if order.status != MatchOrder.Status.COMPLETED:
            raise serializers.ValidationError('Only completed orders can be reviewed.')
        if request.user.id not in {order.publisher_user_id, order.candidate_user_id}:
            raise serializers.ValidationError('You are not part of this order.')
        if reviewee.id not in {order.publisher_user_id, order.candidate_user_id} or reviewee.id == request.user.id:
            raise serializers.ValidationError('reviewee must be the other party.')
        if VerifiedReview.objects.filter(order=order, reviewer=request.user).exists():
            raise serializers.ValidationError('You have already reviewed this order.')
        return attrs


class OrderReportSerializer(serializers.ModelSerializer):
    reporter_detail = UserSerializer(source='reporter', read_only=True)
    reported_user_detail = UserSerializer(source='reported_user', read_only=True)

    class Meta:
        model = OrderReport
        fields = [
            'id',
            'order',
            'reporter',
            'reporter_detail',
            'reported_user',
            'reported_user_detail',
            'reason_type',
            'evidence_urls',
            'status',
            'decision',
            'created_at',
            'resolved_at',
        ]
        read_only_fields = [
            'id',
            'reporter',
            'reporter_detail',
            'reported_user_detail',
            'status',
            'decision',
            'created_at',
            'resolved_at',
        ]

    def validate(self, attrs):
        request = self.context['request']
        order = attrs['order']
        reported_user = attrs['reported_user']

        allowed_statuses = {
            MatchOrder.Status.PENDING_FAIL_CONFIRMATION,
            MatchOrder.Status.COOLING_OFF,
            MatchOrder.Status.REPORTED,
        }
        if order.status not in allowed_statuses or not order.report_window_open:
            raise serializers.ValidationError('Reports are only allowed during the failure cooling period.')
        if not order.cooling_off_until:
            raise serializers.ValidationError('This order does not have an active cooling window.')
        if request.user.id not in {order.publisher_user_id, order.candidate_user_id}:
            raise serializers.ValidationError('You are not part of this order.')
        other_party_id = order.candidate_user_id if request.user.id == order.publisher_user_id else order.publisher_user_id
        if reported_user.id != other_party_id:
            raise serializers.ValidationError('reported_user must be the counterparty.')
        if OrderReport.objects.filter(order=order, reporter=request.user).exists():
            raise serializers.ValidationError('You have already reported this order.')
        return attrs


class OrderComplaintSerializer(serializers.ModelSerializer):
    submitter_detail = UserSerializer(source='submitter', read_only=True)
    target_user_detail = UserSerializer(source='target_user', read_only=True)
    complaint_type_options = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = OrderComplaint
        fields = [
            'id',
            'order',
            'submitter',
            'submitter_detail',
            'target_user',
            'target_user_detail',
            'complaint_type',
            'complaint_type_options',
            'reason',
            'evidence_urls',
            'status',
            'respondent_reply',
            'respondent_replied_at',
            'respondent_deadline_at',
            'review_started_at',
            'review_deadline_at',
            'review_extended_once',
            'review_extended_until',
            'resolution',
            'resolved_at',
            'admin_reply',
            'appeal_status',
            'appeal_count',
            'appeal_reason',
            'appeal_evidence_urls',
            'appeal_submitted_at',
            'appeal_admin_reply',
            'appeal_resolved_at',
            'penalty_finalized_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'submitter',
            'submitter_detail',
            'target_user_detail',
            'complaint_type_options',
            'status',
            'admin_reply',
            'respondent_reply',
            'respondent_replied_at',
            'respondent_deadline_at',
            'review_started_at',
            'review_deadline_at',
            'review_extended_once',
            'review_extended_until',
            'resolution',
            'resolved_at',
            'appeal_status',
            'appeal_count',
            'appeal_submitted_at',
            'appeal_admin_reply',
            'appeal_resolved_at',
            'penalty_finalized_at',
            'created_at',
            'updated_at',
        ]

    def get_complaint_type_options(self, obj):
        return [{'value': value, 'label': label} for value, label in OrderComplaint.ComplaintType.choices]

    def validate_reason(self, value):
        value = (value or '').strip()
        if len(value) < 5:
            raise serializers.ValidationError('reason must contain at least 5 characters.')
        if len(value) > 2000:
            raise serializers.ValidationError('reason must be no more than 2000 characters.')
        return value

    def validate(self, attrs):
        request = self.context['request']
        order = attrs['order']
        target_user = attrs.get('target_user')

        if request.user.id not in {order.publisher_user_id, order.candidate_user_id}:
            raise serializers.ValidationError('You are not part of this order.')
        if target_user:
            other_party_id = order.candidate_user_id if request.user.id == order.publisher_user_id else order.publisher_user_id
            if target_user.id != other_party_id:
                raise serializers.ValidationError('target_user must be the counterparty.')
        if OrderComplaint.objects.filter(order=order, submitter=request.user).exists():
            raise serializers.ValidationError('You have already submitted feedback for this order.')

        allowed_order_statuses = {
            MatchOrder.Status.CONTACT_RELEASED,
            MatchOrder.Status.PROTECTION_ACTIVE,
            MatchOrder.Status.COMPLAINT_OPENED,
            MatchOrder.Status.COMPLAINT_UNDER_REVIEW,
            MatchOrder.Status.COMPLAINT_EXTENDED,
        }
        if order.status not in allowed_order_statuses:
            raise serializers.ValidationError('Complaints are only allowed after contact release within the protection flow.')

        evidence = attrs.get('evidence_urls') or []
        complaint_type = attrs.get('complaint_type')
        if complaint_type != OrderComplaint.ComplaintType.OTHER_SERIOUS and len(evidence) < 1:
            raise serializers.ValidationError('At least one evidence item is required for this complaint type.')

        return attrs
