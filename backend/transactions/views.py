from django.db import transaction
from django.db.models import Prefetch, Q
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from interactions.services import create_system_message
from moderation.services import attach_object_id, moderate_text_fields, record_decision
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
from .models import AgreementConsentRecord, HireIntent, MatchOrder, OrderComplaint, OrderReport, RiskEvent, VerifiedReview, WalletLedger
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
)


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
        touch_user_activity(request.user)
        return Response(self.get_serializer(intent).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def select(self, request, pk=None):
        intent = self.get_object()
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
            )
            .filter(Q(publisher_user=self.request.user) | Q(candidate_user=self.request.user))
        )

    @action(detail=True, methods=['post'], url_path='pay-publisher-deposit')
    def pay_publisher_deposit(self, request, pk=None):
        order = self.get_object()
        try:
            payload = pay_publisher_deposit(order=order, actor=request.user, request=request)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(payload)

    @action(detail=True, methods=['post'], url_path='pay-candidate-deposit')
    def pay_candidate_deposit(self, request, pk=None):
        order = self.get_object()
        try:
            payload = pay_candidate_deposit(order=order, actor=request.user, request=request)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(payload)

    @action(detail=True, methods=['post'], url_path='pay-info-fee')
    def pay_info_fee(self, request, pk=None):
        order = self.get_object()
        try:
            payload = pay_info_fee(order=order, actor=request.user, request=request)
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
                'evidence_urls': serializer.validated_data.get('evidence_urls', []),
            },
            content_type='order_complaint',
            strict=False,
        )
        record = record_decision(user=request.user, content_type='order_complaint', decision=decision)
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        complaint = serializer.save(submitter=request.user)
        attach_object_id([record], complaint.id)
        create_system_message(
            recipient=order.candidate_user if request.user.id == order.publisher_user_id else order.publisher_user,
            title='订单反馈已提交',
            content='对方已提交此订单的反馈。',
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

    def perform_create(self, serializer):
        decision = moderate_text_fields(
            {
                'complaint_type': serializer.validated_data.get('complaint_type', ''),
                'reason': serializer.validated_data.get('reason', ''),
                'evidence_urls': serializer.validated_data.get('evidence_urls', []),
            },
            content_type='order_complaint',
            strict=False,
        )
        record = record_decision(user=self.request.user, content_type='order_complaint', decision=decision)
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        complaint = serializer.save(submitter=self.request.user)
        attach_object_id([record], complaint.id)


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
        consent = AgreementConsentRecord.objects.create(
            user=request.user,
            order=order,
            agreement_type=agreement_type,
            agreement_version=agreement_version,
            agreed_at=serializer.validated_data.get('agreed_at') or timezone.now(),
            ip_address=ip_address[:64],
            user_agent=(request.META.get('HTTP_USER_AGENT', '') or '')[:255],
            scene=serializer.validated_data.get('scene', ''),
            must_scroll_to_bottom=serializer.validated_data.get('must_scroll_to_bottom', True),
            scrolled_to_bottom_at=serializer.validated_data.get('scrolled_to_bottom_at'),
            checked_agreement_at=serializer.validated_data.get('checked_agreement_at'),
        )
        return Response(AgreementConsentRecordSerializer(consent, context={'request': request}).data, status=status.HTTP_201_CREATED)
