from django.db import transaction
from django.db.models import Prefetch, Q
from django.utils import timezone
from datetime import timedelta
from rest_framework.views import APIView
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from interactions.services import create_system_message
from moderation.services import attach_object_id, moderate_text_fields, record_decision
from notifications.services import notify_application_result, notify_hire_intent_created
from posts.models import Post
from posts.query import annotate_post_queryset, bump_post_list_cache_version
from users.platform import get_platform_settings
from users.ranking import enqueue_teacher_score_refresh
from users.wechat_security import ensure_no_public_contact_info, ensure_text_fields_safe

from .agreement_content import (
    ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE,
    ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION,
    INFO_FEE_AGREEMENT_TYPE,
    INFO_FEE_AGREEMENT_VERSION,
    get_agreement_payload,
)
from .models import AccountRestriction, AgreementConsentRecord, HireIntent, MatchOrder, OrderComplaint, OrderReport, OrderStatusLog, RiskEvent, VerifiedReview, WalletLedger
from .serializers import (
    AgreementConsentRecordSerializer,
    HireIntentSerializer,
    MatchOrderSerializer,
    OrderComplaintSerializer,
    OrderReportSerializer,
    VerifiedReviewSerializer,
    WalletLedgerSerializer,
)
from .services import (
    ACTIVE_ORDER_STATUSES,
    assert_daily_action_limit,
    confirm_viewer_continue,
    confirm_fail,
    confirm_success,
    is_teacher_temporarily_frozen,
    pay_candidate_deposit,
    pay_info_fee,
    pay_publisher_deposit,
    record_risk_event,
    resolve_report,
    schedule_user_metrics_refresh,
    select_hire_intent,
    touch_user_activity,
    transition_order_status,
)

RESULT_FEEDBACK_CHOICES = {'contacted', 'not_cooperate', 'cooperated'}
POSITIVE_TAGS = {'沟通顺畅', '回应及时', '信息真实', '礼貌专业', '配合度高'}
NEGATIVE_TAGS = {'响应慢', '信息不符', '沟通困难', '临时变更', '体验一般'}
EFFECTIVE_CONTACT_FAILED_COMPLAINT_TYPES = {
    OrderComplaint.ComplaintType.CONTACT_INVALID,
    OrderComplaint.ComplaintType.NOT_SAME_PERSON,
    OrderComplaint.ComplaintType.NO_RESPONSE_72H,
    OrderComplaint.ComplaintType.IDENTITY_FAKE,
    OrderComplaint.ComplaintType.DEMAND_FAKE,
    OrderComplaint.ComplaintType.OFF_PLATFORM_TRANSFER,
    OrderComplaint.ComplaintType.HARASS_THREAT,
    OrderComplaint.ComplaintType.CONTACT_EXCHANGED_BEFORE_PAY,
}
COMPLAINT_RESOLUTION_TO_STATUS = {
    'valid': OrderComplaint.Status.RESOLVED_VALID,
    'invalid': OrderComplaint.Status.RESOLVED_INVALID,
    'both_fault': OrderComplaint.Status.RESOLVED_BOTH_FAULT,
    'unable_to_determine': OrderComplaint.Status.RESOLVED_UNABLE_TO_DETERMINE,
}
COMPLAINT_RESOLUTION_TO_ORDER_STATUS = {
    'valid': MatchOrder.Status.COMPLAINT_RESOLVED_VALID,
    'invalid': MatchOrder.Status.COMPLAINT_RESOLVED_INVALID,
    'both_fault': MatchOrder.Status.COMPLAINT_RESOLVED_BOTH_FAULT,
    'unable_to_determine': MatchOrder.Status.COMPLAINT_RESOLVED_UNABLE_TO_DETERMINE,
}
COMPLAINT_RESOLUTION_LABEL = {
    'valid': '投诉成立',
    'invalid': '投诉不成立',
    'both_fault': '双方均违规',
    'unable_to_determine': '无法认定',
}


def _notify_phase10(*, recipient, title, content):
    if not recipient:
        return
    create_system_message(recipient=recipient, title=title[:64], content=content[:500])


def _get_active_restriction(user):
    return AccountRestriction.objects.filter(
        user=user,
        active=True,
        restriction_type__in=[
            AccountRestriction.RestrictionType.CONTACT_LIMIT,
            AccountRestriction.RestrictionType.PUBLISH_LIMIT,
            AccountRestriction.RestrictionType.SUSPENDED,
            AccountRestriction.RestrictionType.BANNED,
        ],
    ).order_by('-created_at').first()


def _restriction_block_message(restriction):
    if restriction is None:
        return ''
    mapping = {
        AccountRestriction.RestrictionType.CONTACT_LIMIT: 'Your account is restricted from contact-related actions.',
        AccountRestriction.RestrictionType.PUBLISH_LIMIT: 'Your account is restricted from publishing/matching actions.',
        AccountRestriction.RestrictionType.SUSPENDED: 'Your account is suspended.',
        AccountRestriction.RestrictionType.BANNED: 'Your account is banned.',
    }
    base = mapping.get(restriction.restriction_type, 'Your account is restricted.')
    return f'{base} Reason: {restriction.reason}' if restriction.reason else base


def annotated_post_prefetch(viewer):
    return Prefetch(
        'post',
        queryset=annotate_post_queryset(
            Post.objects.select_related('author'),
            viewer=viewer,
        ),
    )


def annotated_intent_post_prefetch(viewer):
    return Prefetch(
        'intent__post',
        queryset=annotate_post_queryset(
            Post.objects.select_related('author'),
            viewer=viewer,
        ),
    )


class HireIntentViewSet(viewsets.ModelViewSet):
    serializer_class = HireIntentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = (
            HireIntent.objects.select_related(
                'candidate_user',
                'candidate_user__profile',
                'candidate_user__resume',
                'publisher_user',
                'publisher_user__profile',
                'publisher_user__resume',
                'order',
            )
            .prefetch_related(annotated_post_prefetch(self.request.user))
        )
        scope = self.request.query_params.get('scope')
        if scope == 'received':
            return queryset.filter(publisher_user=self.request.user)
        if scope == 'sent':
            return queryset.filter(candidate_user=self.request.user)
        return queryset.filter(Q(candidate_user=self.request.user) | Q(publisher_user=self.request.user))

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = serializer.validated_data['post']
        platform_settings = get_platform_settings()
        restriction = _get_active_restriction(request.user)
        if restriction:
            return Response({'detail': _restriction_block_message(restriction)}, status=status.HTTP_403_FORBIDDEN)

        if not post.is_active:
            return Response({'detail': 'Cannot join an inactive post.'}, status=status.HTTP_400_BAD_REQUEST)
        if post.author_id == request.user.id:
            return Response({'detail': 'You cannot apply to your own post.'}, status=status.HTTP_400_BAD_REQUEST)
        if request.user.is_blacklisted:
            return Response({'detail': 'Blacklisted users cannot create hire intents.'}, status=status.HTTP_403_FORBIDDEN)
        if is_teacher_temporarily_frozen(request.user):
            return Response(
                {
                    'detail': request.user.teacher_freeze_reason or 'Your account is temporarily frozen.',
                    'freeze_until': request.user.teacher_freeze_until,
                    'freeze_reason': request.user.teacher_freeze_reason,
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        if platform_settings.demo_accounts_read_only and (post.author.is_demo or request.user.is_demo):
            return Response({'detail': 'Demo profiles are view-only and cannot enter the order flow.'}, status=status.HTTP_400_BAD_REQUEST)
        if post.author.role == request.user.role:
            return Response({'detail': 'You can only join posts from the opposite role.'}, status=status.HTTP_400_BAD_REQUEST)

        active_statuses = [
            HireIntent.Status.PENDING,
            HireIntent.Status.SELECTED,
            HireIntent.Status.FROZEN,
        ]
        if HireIntent.objects.filter(post=post, candidate_user=request.user, status__in=active_statuses).exists():
            return Response({'detail': 'You already have an active intent for this post.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            assert_daily_action_limit(user=request.user, event_type=RiskEvent.EventType.HIRE_INTENT_CREATE)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        has_active_order = MatchOrder.objects.filter(post=post, status__in=ACTIVE_ORDER_STATUSES).exists()
        intent = serializer.save(
            candidate_user=request.user,
            publisher_user=post.author,
            status=HireIntent.Status.FROZEN if has_active_order else HireIntent.Status.PENDING,
        )
        record_risk_event(
            user=request.user,
            event_type=RiskEvent.EventType.HIRE_INTENT_CREATE,
            request=request,
            metadata={'post_id': post.id, 'intent_id': intent.id},
        )
        bump_post_list_cache_version()
        create_system_message(
            recipient=post.author,
            title='收到新的申请',
            content=f'你的帖子《{post.subject}》收到了新的候选人申请。',
        )
        notify_hire_intent_created(intent=intent)
        touch_user_activity(request.user)
        return Response(self.get_serializer(intent).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def select(self, request, pk=None):
        intent = self.get_object()
        restriction = _get_active_restriction(request.user)
        if restriction:
            return Response({'detail': _restriction_block_message(restriction)}, status=status.HTTP_403_FORBIDDEN)
        try:
            order = select_hire_intent(intent=intent, actor=request.user, request=request)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(MatchOrderSerializer(order, context={'request': request}).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        intent = self.get_object()
        if intent.publisher_user_id != request.user.id:
            return Response({'detail': 'Only the publisher can reject this intent.'}, status=status.HTTP_403_FORBIDDEN)
        if intent.status not in {HireIntent.Status.PENDING, HireIntent.Status.FROZEN}:
            return Response({'detail': 'Only available intents can be rejected.'}, status=status.HTTP_400_BAD_REQUEST)
        intent.status = HireIntent.Status.REJECTED
        intent.save(update_fields=['status', 'updated_at'])
        notify_application_result(intent=intent, accepted=False, note='发布方未通过本次合作申请。')
        bump_post_list_cache_version()
        return Response(self.get_serializer(intent).data)

    @action(detail=True, methods=['post'])
    def withdraw(self, request, pk=None):
        intent = self.get_object()
        if intent.candidate_user_id != request.user.id:
            return Response({'detail': 'Only the candidate can withdraw this intent.'}, status=status.HTTP_403_FORBIDDEN)
        if intent.status not in {HireIntent.Status.PENDING, HireIntent.Status.FROZEN}:
            return Response({'detail': 'Only available intents can be withdrawn.'}, status=status.HTTP_400_BAD_REQUEST)
        intent.status = HireIntent.Status.WITHDRAWN
        intent.save(update_fields=['status', 'updated_at'])
        bump_post_list_cache_version()
        return Response(self.get_serializer(intent).data)


class MatchOrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MatchOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            MatchOrder.objects.select_related(
                'publisher_user',
                'publisher_user__profile',
                'publisher_user__resume',
                'candidate_user',
                'candidate_user__profile',
                'candidate_user__resume',
                'intent',
                'intent__candidate_user',
                'intent__candidate_user__profile',
                'intent__candidate_user__resume',
                'intent__publisher_user',
                'intent__publisher_user__profile',
                'intent__publisher_user__resume',
                'contact_unlock',
            )
            .prefetch_related(
                annotated_post_prefetch(self.request.user),
                annotated_intent_post_prefetch(self.request.user),
                Prefetch(
                    'complaints',
                    queryset=OrderComplaint.objects.select_related(
                        'submitter',
                        'submitter__profile',
                        'submitter__resume',
                        'target_user',
                        'target_user__profile',
                        'target_user__resume',
                    ).order_by('-created_at'),
                ),
            )
            .filter(Q(publisher_user=self.request.user) | Q(candidate_user=self.request.user))
        )

    @action(detail=True, methods=['post'], url_path='pay-publisher-deposit')
    def pay_publisher_deposit(self, request, pk=None):
        order = self.get_object()
        restriction = _get_active_restriction(request.user)
        if restriction:
            return Response({'detail': _restriction_block_message(restriction)}, status=status.HTTP_403_FORBIDDEN)
        try:
            payload = pay_publisher_deposit(order=order, actor=request.user, request=request)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(payload)

    @action(detail=True, methods=['post'], url_path='confirm-viewer-continue')
    def confirm_viewer_continue(self, request, pk=None):
        order = self.get_object()
        restriction = _get_active_restriction(request.user)
        if restriction:
            return Response({'detail': _restriction_block_message(restriction)}, status=status.HTTP_403_FORBIDDEN)
        try:
            order = confirm_viewer_continue(order=order, actor=request.user, request=request)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'], url_path='pay-candidate-deposit')
    def pay_candidate_deposit(self, request, pk=None):
        order = self.get_object()
        restriction = _get_active_restriction(request.user)
        if restriction:
            return Response({'detail': _restriction_block_message(restriction)}, status=status.HTTP_403_FORBIDDEN)
        try:
            payload = pay_candidate_deposit(order=order, actor=request.user, request=request)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(payload)

    @action(detail=True, methods=['post'], url_path='pay-info-fee')
    def pay_info_fee(self, request, pk=None):
        order = self.get_object()
        restriction = _get_active_restriction(request.user)
        if restriction:
            return Response({'detail': _restriction_block_message(restriction)}, status=status.HTTP_403_FORBIDDEN)
        raw_data = request.data if isinstance(request.data, dict) else {}
        has_coupon_id = 'coupon_id' in raw_data
        try:
            payload = pay_info_fee(
                order=order,
                actor=request.user,
                request=request,
                coupon_id=raw_data.get('coupon_id') if has_coupon_id else None,
                auto_select_coupon=not has_coupon_id,
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(payload)

    @action(detail=True, methods=['post'], url_path='confirm-success')
    def confirm_success(self, request, pk=None):
        order = self.get_object()
        try:
            confirm_success(order=order, actor=request.user, request=request)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'], url_path='confirm-fail')
    def confirm_fail(self, request, pk=None):
        order = self.get_object()
        try:
            confirm_fail(order=order, actor=request.user, request=request)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'], url_path='submit-result-feedback')
    def submit_result_feedback(self, request, pk=None):
        order = self.get_object()
        value = str(request.data.get('result_feedback', '')).strip()
        if value not in RESULT_FEEDBACK_CHOICES:
            return Response({'detail': 'result_feedback must be one of contacted/not_cooperate/cooperated.'}, status=status.HTTP_400_BAD_REQUEST)
        if request.user.id == order.publisher_user_id:
            order.publisher_result_feedback = value
            order.publisher_result_feedback_at = timezone.now()
            order.save(update_fields=['publisher_result_feedback', 'publisher_result_feedback_at', 'updated_at'])
        elif request.user.id == order.candidate_user_id:
            order.candidate_result_feedback = value
            order.candidate_result_feedback_at = timezone.now()
            order.save(update_fields=['candidate_result_feedback', 'candidate_result_feedback_at', 'updated_at'])
        else:
            return Response({'detail': 'Only order participants can submit result feedback.'}, status=status.HTTP_403_FORBIDDEN)
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'], url_path='submit-tag-review')
    def submit_tag_review(self, request, pk=None):
        order = self.get_object()
        if order.status != MatchOrder.Status.COMPLETED:
            return Response({'detail': 'Tag review is only available after order completed.'}, status=status.HTTP_400_BAD_REQUEST)
        if request.user.id not in {order.publisher_user_id, order.candidate_user_id}:
            return Response({'detail': 'Only order participants can submit tag review.'}, status=status.HTTP_403_FORBIDDEN)
        reviewee_id = order.candidate_user_id if request.user.id == order.publisher_user_id else order.publisher_user_id
        tags = request.data.get('tags', [])
        if not isinstance(tags, list) or len(tags) < 1:
            return Response({'detail': 'At least one tag is required.'}, status=status.HTTP_400_BAD_REQUEST)
        if len(tags) > 5:
            return Response({'detail': 'At most 5 tags are allowed.'}, status=status.HTTP_400_BAD_REQUEST)
        for t in tags:
            if t not in POSITIVE_TAGS and t not in NEGATIVE_TAGS:
                return Response({'detail': f'Unsupported tag: {t}'}, status=status.HTTP_400_BAD_REQUEST)
        score = 5 if any(t in POSITIVE_TAGS for t in tags) and not any(t in NEGATIVE_TAGS for t in tags) else 3
        review, _ = VerifiedReview.objects.update_or_create(
            order=order,
            reviewer=request.user,
            defaults={
                'reviewee_id': reviewee_id,
                'score': score,
                'tags': tags,
                'content': '',
                'is_verified': True,
            },
        )
        return Response(VerifiedReviewSerializer(review, context={'request': request}).data)

    @action(detail=True, methods=['post'], url_path='report')
    def report(self, request, pk=None):
        order = self.get_object()
        payload = dict(request.data)
        payload['order'] = order.id
        serializer = OrderReportSerializer(data=payload, context={'request': request})
        serializer.is_valid(raise_exception=True)
        decision = moderate_text_fields(
            {
                'reason_type': serializer.validated_data.get('reason_type', ''),
                'evidence_urls': serializer.validated_data.get('evidence_urls', []),
            },
            content_type='order_report',
            strict=False,
        )
        record = record_decision(user=request.user, content_type='order_report', decision=decision)
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        report = serializer.save(reporter=request.user)
        attach_object_id([record], report.id)
        record_risk_event(
            user=request.user,
            order=order,
            event_type=RiskEvent.EventType.REPORT_CREATE,
            request=request,
            metadata={'report_id': report.id},
        )
        order.status = MatchOrder.Status.REPORTED
        order.save(update_fields=['status', 'updated_at'])
        create_system_message(
            recipient=report.reported_user,
            title='订单已被举报',
            content='对方已在冷静期内举报此订单。',
        )
        bump_post_list_cache_version()
        return Response(OrderReportSerializer(report, context={'request': request}).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get', 'post'], url_path='complaints')
    def complaints(self, request, pk=None):
        order = self.get_object()
        if request.method.lower() == 'get':
            queryset = order.complaints.select_related(
                'submitter',
                'submitter__profile',
                'submitter__resume',
                'target_user',
                'target_user__profile',
                'target_user__resume',
            )
            serializer = OrderComplaintSerializer(queryset, many=True, context={'request': request})
            return Response(serializer.data)

        payload = dict(request.data)
        payload['order'] = order.id
        serializer = OrderComplaintSerializer(data=payload, context={'request': request})
        serializer.is_valid(raise_exception=True)
        decision = moderate_text_fields(
            {
                'complaint_type': serializer.validated_data.get('complaint_type', ''),
                'reason': serializer.validated_data.get('reason', ''),
            },
            content_type='order_complaint',
            strict=False,
        )
        record = record_decision(user=request.user, content_type='order_complaint', decision=decision)
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        complaint = serializer.save(submitter=request.user)
        attach_object_id([record], complaint.id)
        order.has_complaint = True
        order.complaint_freeze_at = timezone.now()
        order.save(update_fields=['has_complaint', 'complaint_freeze_at', 'updated_at'])
        complaint.status = OrderComplaint.Status.WAITING_RESPONDENT
        complaint.respondent_deadline_at = timezone.now() + timedelta(hours=24)
        complaint.save(update_fields=['status', 'respondent_deadline_at', 'updated_at'])
        transition_order_status(
            order=order,
            to_status=MatchOrder.Status.COMPLAINT_OPENED,
            actor_user=request.user,
            reason='complaint_submitted_freeze_funds',
            metadata={'complaint_id': complaint.id},
        )
        _notify_phase10(
            recipient=order.candidate_user if request.user.id == order.publisher_user_id else order.publisher_user,
            title='投诉已提交，请24小时内回应',
            content=f'订单#{order.id} 收到投诉，请在24小时内提交回应与证据。',
        )
        create_system_message(
            recipient=order.candidate_user if request.user.id == order.publisher_user_id else order.publisher_user,
            title='收到订单投诉，请在24小时内回应',
            content='对方已提交投诉，系统已冻结相关资金，请在24小时内提交回应与证据。',
        )
        return Response(OrderComplaintSerializer(complaint, context={'request': request}).data, status=status.HTTP_201_CREATED)


class VerifiedReviewViewSet(viewsets.ModelViewSet):
    serializer_class = VerifiedReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = VerifiedReview.objects.select_related(
            'order',
            'order__post',
            'order__publisher_user',
            'order__publisher_user__profile',
            'order__publisher_user__resume',
            'order__candidate_user',
            'order__candidate_user__profile',
            'order__candidate_user__resume',
            'order__intent',
            'order__contact_unlock',
            'reviewer',
            'reviewer__profile',
            'reviewer__resume',
            'reviewee',
            'reviewee__profile',
            'reviewee__resume',
        ).filter(is_verified=True)
        user_id = self.request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(reviewee_id=user_id)
        else:
            queryset = queryset.filter(Q(reviewer=self.request.user) | Q(reviewee=self.request.user))
        return queryset

    def perform_create(self, serializer):
        fields = {'content': serializer.validated_data.get('content', ''), 'tags': serializer.validated_data.get('tags', [])}
        decision = moderate_text_fields(fields, content_type='review', strict=True)
        record = record_decision(user=self.request.user, content_type='review', decision=decision)
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        if decision.result == 'review':
            review = serializer.save(reviewer=self.request.user, is_verified=False)
            attach_object_id([record], review.id)
            return
        ensure_text_fields_safe(fields)
        ensure_no_public_contact_info(fields)
        review = serializer.save(reviewer=self.request.user, is_verified=True)
        attach_object_id([record], review.id)
        schedule_user_metrics_refresh(review.reviewee_id, review.reviewer_id)
        enqueue_teacher_score_refresh(review.reviewee, trigger_reason='review_submitted')


class OrderReportViewSet(viewsets.ModelViewSet):
    serializer_class = OrderReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = OrderReport.objects.select_related(
            'order',
            'reporter',
            'reporter__profile',
            'reporter__resume',
            'reported_user',
            'reported_user__profile',
            'reported_user__resume',
        )
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(Q(reporter=self.request.user) | Q(reported_user=self.request.user))

    def perform_create(self, serializer):
        decision = moderate_text_fields(
            {
                'reason_type': serializer.validated_data.get('reason_type', ''),
                'evidence_urls': serializer.validated_data.get('evidence_urls', []),
            },
            content_type='order_report',
            strict=False,
        )
        record = record_decision(user=self.request.user, content_type='order_report', decision=decision)
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        report = serializer.save(reporter=self.request.user)
        attach_object_id([record], report.id)
        order = report.order
        record_risk_event(
            user=self.request.user,
            order=order,
            event_type=RiskEvent.EventType.REPORT_CREATE,
            request=self.request,
            metadata={'report_id': report.id},
        )
        order.status = MatchOrder.Status.REPORTED
        order.save(update_fields=['status', 'updated_at'])
        create_system_message(
            recipient=report.reported_user,
            title='订单已被举报',
            content='对方已在冷静期内举报此订单。',
        )
        bump_post_list_cache_version()

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def resolve(self, request, pk=None):
        report = self.get_object()
        approved = bool(request.data.get('approved'))
        decision = request.data.get('decision', '')
        try:
            resolve_report(report=report, actor=request.user, approved=approved, decision=decision)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        report.refresh_from_db()
        return Response(self.get_serializer(report).data)


class OrderComplaintViewSet(viewsets.ModelViewSet):
    serializer_class = OrderComplaintSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = OrderComplaint.objects.select_related(
            'order',
            'submitter',
            'submitter__profile',
            'submitter__resume',
            'target_user',
            'target_user__profile',
            'target_user__resume',
        )
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(
            Q(submitter=self.request.user)
            | Q(target_user=self.request.user)
            | Q(order__publisher_user=self.request.user)
            | Q(order__candidate_user=self.request.user)
        ).distinct()

    def _resolve_value_from_request(self, request):
        raw_resolution = str(request.data.get('resolution', '')).strip()
        if raw_resolution:
            return raw_resolution
        return 'valid' if bool(request.data.get('approved')) else 'invalid'

    def _refund_deposit_for_user(self, *, order, user_id, reason):
        from payments.models import PaymentOrder
        from payments.services import create_deposit_refund

        if user_id == order.publisher_user_id:
            create_deposit_refund(order=order, pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT, reason=reason)
        elif user_id == order.candidate_user_id:
            create_deposit_refund(order=order, pay_type=PaymentOrder.PayType.CANDIDATE_DEPOSIT, reason=reason)

    def _refund_both_deposits(self, *, order, reason):
        self._refund_deposit_for_user(order=order, user_id=order.publisher_user_id, reason=reason)
        self._refund_deposit_for_user(order=order, user_id=order.candidate_user_id, reason=reason)

    def _refund_info_fee_if_needed(self, *, complaint, reason):
        from payments.models import PaymentOrder
        from payments.services import create_payment_refund

        if complaint.complaint_type not in EFFECTIVE_CONTACT_FAILED_COMPLAINT_TYPES:
            return
        create_payment_refund(order=complaint.order, pay_type=PaymentOrder.PayType.INFO_FEE, reason=reason)

    def _apply_complaint_restriction(self, *, complaint, offender, actor_user):
        if not offender:
            return

        if complaint.complaint_type == OrderComplaint.ComplaintType.HARASS_THREAT:
            restriction_type = AccountRestriction.RestrictionType.BANNED
            reason = '骚扰、辱骂或威胁，投诉成立'
        elif complaint.complaint_type == OrderComplaint.ComplaintType.CONTACT_EXCHANGED_BEFORE_PAY:
            restriction_type = AccountRestriction.RestrictionType.CONTACT_LIMIT
            reason = '付款前交换联系方式，投诉成立'
        elif complaint.complaint_type in {
            OrderComplaint.ComplaintType.CONTACT_INVALID,
            OrderComplaint.ComplaintType.NOT_SAME_PERSON,
            OrderComplaint.ComplaintType.NO_RESPONSE_72H,
            OrderComplaint.ComplaintType.IDENTITY_FAKE,
            OrderComplaint.ComplaintType.DEMAND_FAKE,
            OrderComplaint.ComplaintType.OFF_PLATFORM_TRANSFER,
        }:
            restriction_type = AccountRestriction.RestrictionType.SUSPENDED
            reason = '严重违规，投诉成立'
        else:
            restriction_type = AccountRestriction.RestrictionType.WARNING
            reason = '投诉成立，已记录违规'

        restriction, created = AccountRestriction.objects.get_or_create(
            user=offender,
            order=complaint.order,
            complaint=complaint,
            restriction_type=restriction_type,
            source_type=AccountRestriction.SourceType.COMPLAINT,
            defaults={
                'reason': reason,
                'metadata': {
                    'complaint_id': complaint.id,
                    'complaint_type': complaint.complaint_type,
                    'actor_user_id': actor_user.id if actor_user else None,
                },
            },
        )
        if created:
            record_risk_event(
                user=offender,
                order=complaint.order,
                event_type=RiskEvent.EventType.ACCOUNT_RESTRICTION_APPLIED,
                metadata={'complaint_id': complaint.id, 'restriction': restriction.restriction_type},
            )

        offender.manual_review_required = True
        offender.manual_review_reason = reason
        offender.save(update_fields=['manual_review_required', 'manual_review_reason'])

    def _apply_phase8_resolution_actions(self, *, complaint, actor_user):
        if complaint.penalty_finalized_at:
            return

        order = complaint.order
        now = timezone.now()
        offender = complaint.target_user
        complainant = complaint.submitter

        if complaint.status == OrderComplaint.Status.RESOLVED_INVALID:
            self._refund_both_deposits(order=order, reason='complaint_invalid_deposit_refund')
            complaint.penalty_finalized_at = now
            complaint.save(update_fields=['penalty_finalized_at', 'updated_at'])
            return

        if complaint.status == OrderComplaint.Status.RESOLVED_UNABLE_TO_DETERMINE:
            self._refund_both_deposits(order=order, reason='complaint_undetermined_deposit_refund')
            complaint.penalty_finalized_at = now
            complaint.save(update_fields=['penalty_finalized_at', 'updated_at'])
            return

        if complaint.status == OrderComplaint.Status.RESOLVED_BOTH_FAULT:
            self._apply_complaint_restriction(complaint=complaint, offender=offender, actor_user=actor_user)
            self._refund_info_fee_if_needed(complaint=complaint, reason='complaint_both_fault_info_fee_refund')
            if complainant:
                AccountRestriction.objects.get_or_create(
                    user=complainant,
                    order=order,
                    complaint=complaint,
                    restriction_type=AccountRestriction.RestrictionType.WARNING,
                    source_type=AccountRestriction.SourceType.COMPLAINT,
                    defaults={
                        'reason': '双方均存在违规，已记录警告',
                        'metadata': {
                            'complaint_id': complaint.id,
                            'side': 'submitter',
                            'actor_user_id': actor_user.id if actor_user else None,
                        },
                    },
                )
            complaint.penalty_finalized_at = now
            complaint.save(update_fields=['penalty_finalized_at', 'updated_at'])
            return

        if complaint.status != OrderComplaint.Status.RESOLVED_VALID:
            return
        if not offender or not complainant:
            return

        self._apply_complaint_restriction(complaint=complaint, offender=offender, actor_user=actor_user)
        if complaint.complaint_type == OrderComplaint.ComplaintType.CONTACT_EXCHANGED_BEFORE_PAY:
            record_risk_event(
                user=offender,
                order=order,
                event_type=RiskEvent.EventType.CONTACT_EXCHANGED_BEFORE_PAY_CONFIRMED,
                metadata={'complaint_id': complaint.id},
            )
        record_risk_event(
            user=offender,
            order=order,
            event_type=RiskEvent.EventType.COMPLAINT_VALIDATED,
            metadata={'complaint_id': complaint.id, 'complaint_type': complaint.complaint_type},
        )

        self._refund_deposit_for_user(order=order, user_id=complainant.id, reason='complaint_valid_refund_innocent')
        if complainant.id == order.candidate_user_id:
            self._refund_info_fee_if_needed(complaint=complaint, reason='complaint_valid_info_fee_refund')

        complaint.penalty_finalized_at = now
        complaint.save(update_fields=['penalty_finalized_at', 'updated_at'])

    def perform_create(self, serializer):
        decision = moderate_text_fields(
            {
                'complaint_type': serializer.validated_data.get('complaint_type', ''),
                'reason': serializer.validated_data.get('reason', ''),
            },
            content_type='order_complaint',
            strict=False,
        )
        record = record_decision(user=self.request.user, content_type='order_complaint', decision=decision)
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        complaint = serializer.save(submitter=self.request.user)
        attach_object_id([record], complaint.id)
        order = complaint.order
        order.has_complaint = True
        order.complaint_freeze_at = timezone.now()
        order.save(update_fields=['has_complaint', 'complaint_freeze_at', 'updated_at'])
        complaint.status = OrderComplaint.Status.WAITING_RESPONDENT
        complaint.respondent_deadline_at = timezone.now() + timedelta(hours=24)
        complaint.save(update_fields=['status', 'respondent_deadline_at', 'updated_at'])
        transition_order_status(
            order=order,
            to_status=MatchOrder.Status.COMPLAINT_OPENED,
            actor_user=self.request.user,
            reason='complaint_submitted_freeze_funds',
            metadata={'complaint_id': complaint.id},
        )

    @action(detail=True, methods=['post'])
    def respond(self, request, pk=None):
        complaint = self.get_object()
        if request.user.id != complaint.target_user_id:
            return Response({'detail': 'Only the complained party can respond.'}, status=status.HTTP_403_FORBIDDEN)
        if complaint.status != OrderComplaint.Status.WAITING_RESPONDENT:
            return Response({'detail': 'This complaint is not waiting for respondent reply.'}, status=status.HTTP_400_BAD_REQUEST)

        reply = str(request.data.get('respondent_reply', '')).strip()
        if len(reply) < 5:
            return Response({'detail': 'respondent_reply must contain at least 5 characters.'}, status=status.HTTP_400_BAD_REQUEST)
        evidence_urls = request.data.get('evidence_urls', [])
        if not isinstance(evidence_urls, list):
            return Response({'detail': 'evidence_urls must be a list.'}, status=status.HTTP_400_BAD_REQUEST)

        complaint.respondent_reply = reply
        complaint.respondent_replied_at = timezone.now()
        complaint.evidence_urls = sorted(set(list(complaint.evidence_urls or []) + list(evidence_urls)))
        complaint.status = OrderComplaint.Status.UNDER_REVIEW
        complaint.review_started_at = timezone.now()
        complaint.review_deadline_at = complaint.review_started_at + timedelta(hours=48)
        complaint.save(update_fields=[
            'respondent_reply',
            'respondent_replied_at',
            'evidence_urls',
            'status',
            'review_started_at',
            'review_deadline_at',
            'updated_at',
        ])
        transition_order_status(
            order=complaint.order,
            to_status=MatchOrder.Status.COMPLAINT_UNDER_REVIEW,
            actor_user=request.user,
            reason='complained_user_responded',
            metadata={'complaint_id': complaint.id},
        )
        _notify_phase10(
            recipient=complaint.submitter,
            title='被投诉方已回应',
            content=f'订单#{complaint.order_id} 投诉已进入审核阶段。',
        )
        return Response(self.get_serializer(complaint).data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser], url_path='start-review')
    def start_review(self, request, pk=None):
        complaint = self.get_object()
        if complaint.status not in {OrderComplaint.Status.OPENED, OrderComplaint.Status.WAITING_RESPONDENT}:
            return Response({'detail': 'Complaint cannot enter review from current status.'}, status=status.HTTP_400_BAD_REQUEST)
        complaint.status = OrderComplaint.Status.UNDER_REVIEW
        complaint.review_started_at = timezone.now()
        complaint.review_deadline_at = complaint.review_started_at + timedelta(hours=48)
        complaint.save(update_fields=['status', 'review_started_at', 'review_deadline_at', 'updated_at'])
        transition_order_status(
            order=complaint.order,
            to_status=MatchOrder.Status.COMPLAINT_UNDER_REVIEW,
            actor_user=request.user,
            actor_type=OrderStatusLog.ActorType.ADMIN,
            reason='admin_started_complaint_review',
            metadata={'complaint_id': complaint.id},
        )
        _notify_phase10(
            recipient=complaint.submitter,
            title='投诉已进入审核',
            content=f'订单#{complaint.order_id} 投诉已进入审核。',
        )
        _notify_phase10(
            recipient=complaint.target_user,
            title='投诉已进入审核',
            content=f'订单#{complaint.order_id} 投诉已进入审核。',
        )
        return Response(self.get_serializer(complaint).data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser], url_path='extend-review')
    def extend_review(self, request, pk=None):
        complaint = self.get_object()
        if complaint.status != OrderComplaint.Status.UNDER_REVIEW:
            return Response({'detail': 'Only under-review complaints can be extended.'}, status=status.HTTP_400_BAD_REQUEST)
        if complaint.review_extended_once:
            return Response({'detail': 'Review can only be extended once.'}, status=status.HTTP_400_BAD_REQUEST)
        baseline = complaint.review_deadline_at or timezone.now()
        complaint.review_extended_once = True
        complaint.review_extended_until = baseline + timedelta(hours=48)
        complaint.review_deadline_at = complaint.review_extended_until
        complaint.save(update_fields=['review_extended_once', 'review_extended_until', 'review_deadline_at', 'updated_at'])
        transition_order_status(
            order=complaint.order,
            to_status=MatchOrder.Status.COMPLAINT_EXTENDED,
            actor_user=request.user,
            actor_type=OrderStatusLog.ActorType.ADMIN,
            reason='admin_extend_complaint_review_once',
            metadata={'complaint_id': complaint.id},
        )
        _notify_phase10(
            recipient=complaint.submitter,
            title='投诉审核已延期一次',
            content=f'订单#{complaint.order_id} 投诉审核延期48小时。',
        )
        _notify_phase10(
            recipient=complaint.target_user,
            title='投诉审核已延期一次',
            content=f'订单#{complaint.order_id} 投诉审核延期48小时。',
        )
        return Response(self.get_serializer(complaint).data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser], url_path='resolve')
    def resolve(self, request, pk=None):
        complaint = self.get_object()
        if complaint.status not in {OrderComplaint.Status.UNDER_REVIEW, OrderComplaint.Status.WAITING_RESPONDENT}:
            return Response({'detail': 'Complaint cannot be resolved from current status.'}, status=status.HTTP_400_BAD_REQUEST)
        resolution = self._resolve_value_from_request(request)
        if resolution not in COMPLAINT_RESOLUTION_TO_STATUS:
            return Response({'detail': 'Unsupported resolution.'}, status=status.HTTP_400_BAD_REQUEST)
        admin_reply = str(request.data.get('admin_reply', '')).strip()
        if len(admin_reply) < 2:
            return Response({'detail': 'admin_reply is required.'}, status=status.HTTP_400_BAD_REQUEST)
        complaint.admin_reply = admin_reply
        complaint.resolution = resolution
        complaint.resolved_at = timezone.now()
        complaint.status = COMPLAINT_RESOLUTION_TO_STATUS[resolution]
        complaint.save(update_fields=['admin_reply', 'resolution', 'resolved_at', 'status', 'updated_at'])
        transition_order_status(
            order=complaint.order,
            to_status=COMPLAINT_RESOLUTION_TO_ORDER_STATUS[resolution],
            actor_user=request.user,
            actor_type=OrderStatusLog.ActorType.ADMIN,
            reason='admin_resolve_complaint',
            metadata={'complaint_id': complaint.id, 'resolution': resolution},
        )
        self._apply_phase8_resolution_actions(complaint=complaint, actor_user=request.user)
        _notify_phase10(
            recipient=complaint.submitter,
            title='投诉审核结果已出',
            content=f'订单#{complaint.order_id} 投诉结果：{COMPLAINT_RESOLUTION_LABEL[resolution]}。',
        )
        _notify_phase10(
            recipient=complaint.target_user,
            title='投诉审核结果已出',
            content=f'订单#{complaint.order_id} 投诉结果：{COMPLAINT_RESOLUTION_LABEL[resolution]}。',
        )
        return Response(self.get_serializer(complaint).data)

    @action(detail=True, methods=['post'], url_path='submit-appeal')
    def submit_appeal(self, request, pk=None):
        complaint = self.get_object()
        appealable_statuses = {
            OrderComplaint.Status.RESOLVED_VALID,
            OrderComplaint.Status.RESOLVED_INVALID,
            OrderComplaint.Status.RESOLVED_BOTH_FAULT,
            OrderComplaint.Status.RESOLVED_UNABLE_TO_DETERMINE,
        }
        if complaint.status not in appealable_statuses:
            return Response({'detail': 'Only resolved complaints can be appealed.'}, status=status.HTTP_400_BAD_REQUEST)
        if request.user.id not in {complaint.submitter_id, complaint.target_user_id}:
            return Response({'detail': 'Only complaint participants can appeal.'}, status=status.HTTP_403_FORBIDDEN)
        if complaint.appeal_count >= 1 or complaint.appeal_status == OrderComplaint.AppealStatus.PENDING:
            return Response({'detail': 'Only one appeal is allowed.'}, status=status.HTTP_400_BAD_REQUEST)

        appeal_reason = str(request.data.get('appeal_reason', '')).strip()
        appeal_evidence_urls = request.data.get('appeal_evidence_urls', [])
        if len(appeal_reason) < 5:
            return Response({'detail': 'appeal_reason must contain at least 5 characters.'}, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(appeal_evidence_urls, list) or len(appeal_evidence_urls) < 1:
            return Response({'detail': 'appeal_evidence_urls must include at least one new evidence item.'}, status=status.HTTP_400_BAD_REQUEST)

        old_evidence = set(complaint.evidence_urls or [])
        new_evidence = [item for item in appeal_evidence_urls if item not in old_evidence]
        if len(new_evidence) < 1:
            return Response({'detail': 'Appeal must include new evidence not present in the original complaint.'}, status=status.HTTP_400_BAD_REQUEST)

        complaint.appeal_status = OrderComplaint.AppealStatus.PENDING
        complaint.appeal_count = 1
        complaint.appeal_reason = appeal_reason
        complaint.appeal_evidence_urls = new_evidence
        complaint.appeal_submitted_at = timezone.now()
        complaint.save(update_fields=[
            'appeal_status',
            'appeal_count',
            'appeal_reason',
            'appeal_evidence_urls',
            'appeal_submitted_at',
            'updated_at',
        ])
        record_risk_event(
            user=request.user,
            order=complaint.order,
            event_type=RiskEvent.EventType.COMPLAINT_APPEAL_SUBMITTED,
            metadata={'complaint_id': complaint.id},
            request=request,
        )
        _notify_phase10(
            recipient=complaint.submitter if complaint.submitter_id != request.user.id else complaint.target_user,
            title='申诉已提交',
            content=f'订单#{complaint.order_id} 申诉已提交，等待复核。',
        )
        return Response(self.get_serializer(complaint).data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAdminUser], url_path='resolve-appeal')
    def resolve_appeal(self, request, pk=None):
        complaint = self.get_object()
        if complaint.appeal_status != OrderComplaint.AppealStatus.PENDING:
            return Response({'detail': 'No pending appeal to resolve.'}, status=status.HTTP_400_BAD_REQUEST)
        upheld = bool(request.data.get('upheld', True))
        appeal_admin_reply = str(request.data.get('appeal_admin_reply', '')).strip()
        if len(appeal_admin_reply) < 2:
            return Response({'detail': 'appeal_admin_reply is required.'}, status=status.HTTP_400_BAD_REQUEST)

        complaint.appeal_status = (
            OrderComplaint.AppealStatus.RESOLVED_UPHELD if upheld else OrderComplaint.AppealStatus.RESOLVED_REVERSED
        )
        complaint.appeal_admin_reply = appeal_admin_reply
        complaint.appeal_resolved_at = timezone.now()
        if not upheld:
            complaint.status = OrderComplaint.Status.RESOLVED_INVALID
            complaint.resolution = 'invalid_by_appeal'
        complaint.save(update_fields=[
            'appeal_status',
            'appeal_admin_reply',
            'appeal_resolved_at',
            'status',
            'resolution',
            'updated_at',
        ])
        if not upheld:
            # 申诉改判：反向动作（解除本投诉触发的账号限制 + 补退此前被扣的防欺诈保证金）
            restrictions = AccountRestriction.objects.filter(
                complaint=complaint,
                user_id=complaint.target_user_id,
                active=True,
            )
            restrictions.update(active=False, ends_at=timezone.now(), updated_at=timezone.now())

            if complaint.target_user and complaint.target_user.manual_review_reason == '付款前交换联系方式投诉成立':
                complaint.target_user.manual_review_required = False
                complaint.target_user.manual_review_reason = ''
                complaint.target_user.save(update_fields=['manual_review_required', 'manual_review_reason'])

            from payments.models import PaymentOrder
            from payments.services import create_deposit_refund

            order = complaint.order
            # 若历史“成立处罚”曾导致被投诉方防欺诈保证金不退，这里补退；create_deposit_refund 自带幂等去重。
            if complaint.target_user_id == order.publisher_user_id:
                create_deposit_refund(order=order, pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT, reason='appeal_reversed_refund_target_deposit')
            if complaint.target_user_id == order.candidate_user_id:
                create_deposit_refund(order=order, pay_type=PaymentOrder.PayType.CANDIDATE_DEPOSIT, reason='appeal_reversed_refund_target_deposit')

            transition_order_status(
                order=complaint.order,
                to_status=MatchOrder.Status.COMPLAINT_RESOLVED_INVALID,
                actor_user=request.user,
                actor_type=OrderStatusLog.ActorType.ADMIN,
                reason='admin_resolve_appeal_reverse',
                metadata={'complaint_id': complaint.id},
            )
        record_risk_event(
            user=request.user,
            order=complaint.order,
            event_type=RiskEvent.EventType.COMPLAINT_APPEAL_RESOLVED,
            metadata={'complaint_id': complaint.id, 'upheld': upheld},
            request=request,
        )
        _notify_phase10(
            recipient=complaint.submitter,
            title='申诉复核结果已出',
            content=f'订单#{complaint.order_id} 申诉结果：{"维持原判" if upheld else "改判"}。',
        )
        _notify_phase10(
            recipient=complaint.target_user,
            title='申诉复核结果已出',
            content=f'订单#{complaint.order_id} 申诉结果：{"维持原判" if upheld else "改判"}。',
        )
        return Response(self.get_serializer(complaint).data)


class WalletLedgerViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = WalletLedgerSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = WalletLedger.objects.select_related(
            'user',
            'user__profile',
            'user__resume',
            'order',
        )
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(Q(user=self.request.user) | Q(user__isnull=True))


class AgreementCurrentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, agreement_type):
        try:
            payload = get_agreement_payload(agreement_type)
        except ValueError:
            return Response({'detail': 'Unsupported agreement_type.'}, status=status.HTTP_400_BAD_REQUEST)
        return Response(payload)


class AgreementConsentCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = AgreementConsentRecordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        order = serializer.validated_data['order']
        if request.user.id not in {order.publisher_user_id, order.candidate_user_id}:
            return Response({'detail': 'Only order participants can consent agreements.'}, status=status.HTTP_403_FORBIDDEN)

        agreement_type = serializer.validated_data['agreement_type']
        agreement_version = serializer.validated_data['agreement_version']
        if agreement_type == ANTI_FRAUD_DEPOSIT_AGREEMENT_TYPE and agreement_version != ANTI_FRAUD_DEPOSIT_AGREEMENT_VERSION:
            return Response({'detail': 'Outdated anti-fraud deposit agreement version.'}, status=status.HTTP_400_BAD_REQUEST)
        if agreement_type == INFO_FEE_AGREEMENT_TYPE and agreement_version != INFO_FEE_AGREEMENT_VERSION:
            return Response({'detail': 'Outdated info-fee agreement version.'}, status=status.HTTP_400_BAD_REQUEST)

        if serializer.validated_data.get('must_scroll_to_bottom', True) and not serializer.validated_data.get('scrolled_to_bottom_at'):
            return Response({'detail': 'Scroll-to-bottom confirmation is required.'}, status=status.HTTP_400_BAD_REQUEST)
        if not serializer.validated_data.get('checked_agreement_at'):
            return Response({'detail': 'Agreement checkbox confirmation is required.'}, status=status.HTTP_400_BAD_REQUEST)

        forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR', '')
        remote_addr = request.META.get('REMOTE_ADDR', '')
        ip_address = (forwarded_for.split(',', 1)[0].strip() if forwarded_for else remote_addr).strip()
        now = timezone.now()
        defaults = {
            'agreed_at': serializer.validated_data.get('agreed_at') or now,
            'ip_address': ip_address[:64],
            'user_agent': (request.META.get('HTTP_USER_AGENT', '') or '')[:255],
            'scene': serializer.validated_data.get('scene', ''),
            'must_scroll_to_bottom': serializer.validated_data.get('must_scroll_to_bottom', True),
            'scrolled_to_bottom_at': serializer.validated_data.get('scrolled_to_bottom_at'),
            'checked_agreement_at': serializer.validated_data.get('checked_agreement_at'),
        }
        consent, created = AgreementConsentRecord.objects.get_or_create(
            user=request.user,
            order=order,
            agreement_type=agreement_type,
            agreement_version=agreement_version,
            scene=defaults['scene'],
            defaults=defaults,
        )
        if not created:
            consent.agreed_at = defaults['agreed_at']
            consent.ip_address = defaults['ip_address']
            consent.user_agent = defaults['user_agent']
            consent.must_scroll_to_bottom = defaults['must_scroll_to_bottom']
            consent.scrolled_to_bottom_at = defaults['scrolled_to_bottom_at']
            consent.checked_agreement_at = defaults['checked_agreement_at']
            consent.save(
                update_fields=[
                    'agreed_at',
                    'ip_address',
                    'user_agent',
                    'must_scroll_to_bottom',
                    'scrolled_to_bottom_at',
                    'checked_agreement_at',
                ]
            )
        return Response(
            AgreementConsentRecordSerializer(consent, context={'request': request}).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
