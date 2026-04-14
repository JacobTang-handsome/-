from django.db import transaction
from django.db.models import Q
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from interactions.services import create_system_message
from users.ranking import enqueue_teacher_score_refresh

from .models import HireIntent, MatchOrder, OrderReport, VerifiedReview, WalletLedger
from .serializers import (
    HireIntentSerializer,
    MatchOrderSerializer,
    OrderReportSerializer,
    VerifiedReviewSerializer,
    WalletLedgerSerializer,
)
from .services import (
    ACTIVE_ORDER_STATUSES,
    confirm_fail,
    confirm_success,
    finalize_expired_orders_for_user,
    is_teacher_temporarily_frozen,
    pay_candidate_deposit,
    pay_publisher_deposit,
    recompute_user_metrics,
    resolve_report,
    select_hire_intent,
    touch_user_activity,
)


class HireIntentViewSet(viewsets.ModelViewSet):
    serializer_class = HireIntentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = HireIntent.objects.select_related('post', 'candidate_user', 'publisher_user', 'order')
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
        if post.author.is_demo:
            return Response({'detail': 'Demo profiles are view-only and cannot enter the order flow.'}, status=status.HTTP_400_BAD_REQUEST)
        if post.author.role == request.user.role:
            return Response({'detail': 'You can only join posts from the opposite role.'}, status=status.HTTP_400_BAD_REQUEST)

        finalize_expired_orders_for_user(post.author)

        active_statuses = [
            HireIntent.Status.PENDING,
            HireIntent.Status.SELECTED,
            HireIntent.Status.FROZEN,
        ]
        if HireIntent.objects.filter(post=post, candidate_user=request.user, status__in=active_statuses).exists():
            return Response({'detail': 'You already have an active intent for this post.'}, status=status.HTTP_400_BAD_REQUEST)

        has_active_order = MatchOrder.objects.filter(post=post, status__in=ACTIVE_ORDER_STATUSES).exists()
        intent = serializer.save(
            candidate_user=request.user,
            publisher_user=post.author,
            status=HireIntent.Status.FROZEN if has_active_order else HireIntent.Status.PENDING,
        )
        create_system_message(
            recipient=post.author,
            title='收到新的竞选申请',
            content=f'《{post.subject}》收到了新的竞选申请，请前往订单中心查看。',
        )
        touch_user_activity(request.user)
        return Response(self.get_serializer(intent).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def select(self, request, pk=None):
        intent = self.get_object()
        try:
            order = select_hire_intent(intent=intent, actor=request.user)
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
        return Response(self.get_serializer(intent).data)


class MatchOrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MatchOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        finalize_expired_orders_for_user(self.request.user)
        return MatchOrder.objects.select_related(
            'post',
            'publisher_user',
            'candidate_user',
            'intent',
            'contact_unlock',
        ).filter(Q(publisher_user=self.request.user) | Q(candidate_user=self.request.user))

    @action(detail=True, methods=['post'], url_path='pay-publisher-deposit')
    def pay_publisher_deposit(self, request, pk=None):
        order = self.get_object()
        try:
            pay_publisher_deposit(order=order, actor=request.user)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'], url_path='pay-candidate-deposit')
    def pay_candidate_deposit(self, request, pk=None):
        order = self.get_object()
        try:
            pay_candidate_deposit(order=order, actor=request.user)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'], url_path='confirm-success')
    def confirm_success(self, request, pk=None):
        order = self.get_object()
        try:
            confirm_success(order=order, actor=request.user)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'], url_path='confirm-fail')
    def confirm_fail(self, request, pk=None):
        order = self.get_object()
        try:
            confirm_fail(order=order, actor=request.user)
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
        report = serializer.save(reporter=request.user)
        order.status = MatchOrder.Status.REPORTED
        order.save(update_fields=['status', 'updated_at'])
        create_system_message(
            recipient=report.reported_user,
            title='订单已被举报',
            content='对方已在冷却期内发起举报，平台会尽快完成审核。',
        )
        return Response(OrderReportSerializer(report, context={'request': request}).data, status=status.HTTP_201_CREATED)


class VerifiedReviewViewSet(viewsets.ModelViewSet):
    serializer_class = VerifiedReviewSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = VerifiedReview.objects.select_related('order', 'reviewer', 'reviewee')
        user_id = self.request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(reviewee_id=user_id)
        else:
            queryset = queryset.filter(Q(reviewer=self.request.user) | Q(reviewee=self.request.user))
        return queryset

    def perform_create(self, serializer):
        review = serializer.save(reviewer=self.request.user, is_verified=True)
        recompute_user_metrics(review.reviewee)
        recompute_user_metrics(review.reviewer)
        enqueue_teacher_score_refresh(review.reviewee, trigger_reason='review_submitted')


class OrderReportViewSet(viewsets.ModelViewSet):
    serializer_class = OrderReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = OrderReport.objects.select_related('order', 'reporter', 'reported_user')
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(Q(reporter=self.request.user) | Q(reported_user=self.request.user))

    def perform_create(self, serializer):
        report = serializer.save(reporter=self.request.user)
        order = report.order
        order.status = MatchOrder.Status.REPORTED
        order.save(update_fields=['status', 'updated_at'])
        create_system_message(
            recipient=report.reported_user,
            title='订单已被举报',
            content='对方已在冷却期内发起举报，平台会尽快完成审核。',
        )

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


class WalletLedgerViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = WalletLedgerSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = WalletLedger.objects.select_related('user', 'order')
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(Q(user=self.request.user) | Q(user__isnull=True))
