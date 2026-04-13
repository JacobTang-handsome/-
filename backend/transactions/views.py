from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from interactions.services import create_system_message, create_user_message
from posts.models import Post
from users.models import CustomUser

from .models import HireIntent, MatchOrder, OrderReport, VerifiedReview, WalletLedger
from .serializers import (
    HireIntentSerializer,
    MatchOrderSerializer,
    OrderReportSerializer,
    VerifiedReviewSerializer,
    WalletLedgerSerializer,
)
from .services import (
    charge_parent_info_fee_and_complete,
    declare_no_deal,
    lock_teacher_deposit,
    mark_order_deal_declared,
    recompute_user_metrics,
    refund_reserved_deposit,
    resolve_report,
    touch_user_activity,
)


ACTIVE_ORDER_STATUSES = {
    MatchOrder.Status.AWAITING_TEACHER_DEPOSIT,
    MatchOrder.Status.CONTACT_UNLOCKED,
    MatchOrder.Status.NEGOTIATING,
    MatchOrder.Status.DEAL_CONFIRM_PENDING,
    MatchOrder.Status.DEPOSIT_RESERVED,
    MatchOrder.Status.REPORTED,
}


class HireIntentViewSet(viewsets.ModelViewSet):
    serializer_class = HireIntentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = HireIntent.objects.select_related('post', 'applicant_user', 'post_owner_user')
        scope = self.request.query_params.get('scope')
        if scope == 'received':
            return queryset.filter(post_owner_user=self.request.user)
        if scope == 'sent':
            return queryset.filter(applicant_user=self.request.user)
        return queryset.filter(Q(applicant_user=self.request.user) | Q(post_owner_user=self.request.user))

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = serializer.validated_data['post']
        if not post.is_active:
            return Response({'detail': 'Cannot apply to an inactive post.'}, status=status.HTTP_400_BAD_REQUEST)
        if post.author.is_demo:
            return Response({'detail': 'Demo profiles are view-only and cannot enter the order flow.'}, status=status.HTTP_400_BAD_REQUEST)
        if post.author_id == request.user.id:
            return Response({'detail': 'You cannot hire yourself.'}, status=status.HTTP_400_BAD_REQUEST)
        if request.user.is_blacklisted:
            return Response({'detail': 'Blacklisted users cannot create hire intents.'}, status=status.HTTP_403_FORBIDDEN)
        if post.author.role == request.user.role:
            return Response({'detail': 'You can only apply to the opposite role.'}, status=status.HTTP_400_BAD_REQUEST)
        if HireIntent.objects.filter(post=post, applicant_user=request.user, status=HireIntent.Status.PENDING).exists():
            return Response({'detail': 'You already have a pending hire intent for this post.'}, status=status.HTTP_400_BAD_REQUEST)

        intent = serializer.save(applicant_user=request.user, post_owner_user=post.author)
        create_system_message(
            recipient=post.author,
            title='收到新的招聘申请',
            content=f'帖子《{post.subject}》收到了新的“我想招聘”请求。',
        )
        touch_user_activity(request.user)
        return Response(self.get_serializer(intent).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def accept(self, request, pk=None):
        intent = self.get_object()
        if intent.post_owner_user_id != request.user.id:
            return Response({'detail': 'Only the post owner can accept this intent.'}, status=status.HTTP_403_FORBIDDEN)
        if intent.status != HireIntent.Status.PENDING:
            return Response({'detail': 'Only pending intents can be accepted.'}, status=status.HTTP_400_BAD_REQUEST)
        if MatchOrder.objects.filter(post=intent.post, status__in=ACTIVE_ORDER_STATUSES).exists():
            return Response({'detail': 'This post already has an active match order.'}, status=status.HTTP_400_BAD_REQUEST)

        if intent.post.author.role == CustomUser.Role.TEACHER:
            teacher_user = intent.post.author
            parent_user = intent.applicant_user
        else:
            teacher_user = intent.applicant_user
            parent_user = intent.post.author

        if teacher_user.role != CustomUser.Role.TEACHER or parent_user.role != CustomUser.Role.EMPLOYER:
            return Response({'detail': 'Teacher/employer role mapping is invalid for this order.'}, status=status.HTTP_400_BAD_REQUEST)

        intent.status = HireIntent.Status.ACCEPTED
        intent.save(update_fields=['status', 'updated_at'])

        order = MatchOrder.objects.create(
            post=intent.post,
            intent=intent,
            teacher_user=teacher_user,
            parent_user=parent_user,
            teacher_deposit_amount=Decimal(intent.post.unlock_fee),
            parent_info_fee_amount=Decimal(intent.post.unlock_fee),
            status=MatchOrder.Status.AWAITING_TEACHER_DEPOSIT,
        )
        create_user_message(
            sender=request.user,
            recipient=intent.applicant_user,
            title='招聘申请已通过',
            content=f'你对帖子《{intent.post.subject}》的招聘申请已通过，请尽快完成下一步。',
        )
        return Response(MatchOrderSerializer(order, context={'request': request}).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        intent = self.get_object()
        if intent.post_owner_user_id != request.user.id:
            return Response({'detail': 'Only the post owner can reject this intent.'}, status=status.HTTP_403_FORBIDDEN)
        if intent.status != HireIntent.Status.PENDING:
            return Response({'detail': 'Only pending intents can be rejected.'}, status=status.HTTP_400_BAD_REQUEST)
        intent.status = HireIntent.Status.REJECTED
        intent.save(update_fields=['status', 'updated_at'])
        create_user_message(
            sender=request.user,
            recipient=intent.applicant_user,
            title='招聘申请未通过',
            content=f'你对帖子《{intent.post.subject}》的申请未通过。',
        )
        return Response(self.get_serializer(intent).data)

    @action(detail=True, methods=['post'])
    def withdraw(self, request, pk=None):
        intent = self.get_object()
        if intent.applicant_user_id != request.user.id:
            return Response({'detail': 'Only the applicant can withdraw this intent.'}, status=status.HTTP_403_FORBIDDEN)
        if intent.status != HireIntent.Status.PENDING:
            return Response({'detail': 'Only pending intents can be withdrawn.'}, status=status.HTTP_400_BAD_REQUEST)
        intent.status = HireIntent.Status.WITHDRAWN
        intent.save(update_fields=['status', 'updated_at'])
        return Response(self.get_serializer(intent).data)


class MatchOrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MatchOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MatchOrder.objects.select_related(
            'post',
            'teacher_user',
            'parent_user',
            'intent',
            'contact_unlock',
        ).filter(Q(teacher_user=self.request.user) | Q(parent_user=self.request.user))

    @action(detail=True, methods=['post'])
    def pay_deposit(self, request, pk=None):
        order = self.get_object()
        try:
            lock_teacher_deposit(order=order, actor=request.user)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'])
    def declare_deal(self, request, pk=None):
        order = self.get_object()
        try:
            mark_order_deal_declared(order=order, actor=request.user)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'])
    def pay_info_fee(self, request, pk=None):
        order = self.get_object()
        try:
            charge_parent_info_fee_and_complete(order=order, actor=request.user)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'])
    def declare_no_deal(self, request, pk=None):
        order = self.get_object()
        try:
            declare_no_deal(order=order, actor=request.user)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        return Response(self.get_serializer(order).data)

    @action(detail=True, methods=['post'])
    def request_refund(self, request, pk=None):
        order = self.get_object()
        try:
            refund_reserved_deposit(order=order, actor=request.user)
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        order.refresh_from_db()
        return Response(self.get_serializer(order).data)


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
            title='订单被举报',
            content='对方已对该订单发起举报，平台将进行审核。',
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
