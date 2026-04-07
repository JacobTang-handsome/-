from rest_framework import serializers

from posts.serializers import PostSerializer
from users.serializers import UserSerializer

from .models import ContactUnlock, HireIntent, MatchOrder, OrderReport, VerifiedReview, WalletLedger


class HireIntentSerializer(serializers.ModelSerializer):
    post_detail = PostSerializer(source='post', read_only=True)
    applicant_user_detail = UserSerializer(source='applicant_user', read_only=True)
    post_owner_user_detail = UserSerializer(source='post_owner_user', read_only=True)

    class Meta:
        model = HireIntent
        fields = [
            'id',
            'post',
            'post_detail',
            'applicant_user',
            'applicant_user_detail',
            'post_owner_user',
            'post_owner_user_detail',
            'status',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'applicant_user',
            'post_owner_user',
            'status',
            'created_at',
            'updated_at',
            'post_detail',
            'applicant_user_detail',
            'post_owner_user_detail',
        ]


class ContactUnlockSerializer(serializers.ModelSerializer):
    unlock_by_user_detail = UserSerializer(source='unlock_by_user', read_only=True)

    class Meta:
        model = ContactUnlock
        fields = [
            'id',
            'unlock_by_user',
            'unlock_by_user_detail',
            'unlock_reason',
            'unlocked_contact_phone',
            'unlocked_at',
        ]
        read_only_fields = fields


class MatchOrderSerializer(serializers.ModelSerializer):
    post_detail = PostSerializer(source='post', read_only=True)
    teacher_user_detail = UserSerializer(source='teacher_user', read_only=True)
    parent_user_detail = UserSerializer(source='parent_user', read_only=True)
    intent_detail = HireIntentSerializer(source='intent', read_only=True)
    contact_unlock_detail = ContactUnlockSerializer(source='contact_unlock', read_only=True)
    contact_phone_visible = serializers.SerializerMethodField()

    class Meta:
        model = MatchOrder
        fields = [
            'id',
            'post',
            'post_detail',
            'intent',
            'intent_detail',
            'teacher_user',
            'teacher_user_detail',
            'parent_user',
            'parent_user_detail',
            'status',
            'teacher_deposit_amount',
            'parent_info_fee_amount',
            'teacher_deposit_paid_at',
            'parent_info_fee_paid_at',
            'teacher_deal_declared_at',
            'parent_deal_declared_at',
            'contact_unlocked_at',
            'fraud_confirmed',
            'contact_phone_visible',
            'contact_unlock_detail',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields

    def get_contact_phone_visible(self, obj):
        request = self.context.get('request')
        if not request or request.user.is_anonymous:
            return ''
        if hasattr(obj, 'contact_unlock') and request.user.id == obj.teacher_user_id:
            return obj.contact_unlock.unlocked_contact_phone
        return ''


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


class VerifiedReviewSerializer(serializers.ModelSerializer):
    reviewer_detail = UserSerializer(source='reviewer', read_only=True)
    reviewee_detail = UserSerializer(source='reviewee', read_only=True)

    class Meta:
        model = VerifiedReview
        fields = [
            'id',
            'order',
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
        read_only_fields = ['id', 'reviewer', 'reviewer_detail', 'reviewee_detail', 'is_verified', 'created_at']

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
        if request.user.id not in {order.teacher_user_id, order.parent_user_id}:
            raise serializers.ValidationError('You are not part of this order.')
        if reviewee.id not in {order.teacher_user_id, order.parent_user_id} or reviewee.id == request.user.id:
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
            MatchOrder.Status.NOT_DEAL_DECLARED,
            MatchOrder.Status.DEPOSIT_RESERVED,
            MatchOrder.Status.DEPOSIT_REFUNDED,
            MatchOrder.Status.REPORTED,
        }
        if order.status not in allowed_statuses:
            raise serializers.ValidationError('Reports are only allowed for unresolved no-deal orders.')
        if request.user.id not in {order.teacher_user_id, order.parent_user_id}:
            raise serializers.ValidationError('You are not part of this order.')
        other_party_id = order.parent_user_id if request.user.id == order.teacher_user_id else order.teacher_user_id
        if reported_user.id != other_party_id:
            raise serializers.ValidationError('reported_user must be the counterparty.')
        if OrderReport.objects.filter(order=order, reporter=request.user).exists():
            raise serializers.ValidationError('You have already reported this order.')
        return attrs
