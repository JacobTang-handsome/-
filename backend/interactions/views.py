from decimal import Decimal

from django.db import transaction
from django.db.models import Prefetch
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from posts.models import Post
from posts.query import annotate_post_queryset
from moderation.services import attach_object_id, moderate_text_fields, record_decision
from wallet.models import Wallet

from .models import Favorite, UnlockRecord, UserFeedback, UserMessage
from .serializers import FavoriteSerializer, UnlockRecordSerializer, UserFeedbackSerializer, UserMessageSerializer
from .services import create_system_message


class UnlockRecordViewSet(viewsets.ModelViewSet):
    serializer_class = UnlockRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = UnlockRecord.objects.all().select_related('buyer', 'post')

    def get_queryset(self):
        return self.queryset.filter(buyer=self.request.user).order_by('-created_at')

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        post = serializer.validated_data['post']
        wallet = Wallet.objects.select_for_update().get(user=request.user)
        amount = Decimal(post.unlock_fee)

        if wallet.balance < amount:
            return Response({'detail': '余额不足'}, status=status.HTTP_400_BAD_REQUEST)

        if UnlockRecord.objects.filter(buyer=request.user, post=post).exists():
            return Response({'detail': '该帖子已解锁'}, status=status.HTTP_400_BAD_REQUEST)

        wallet.balance -= amount
        wallet.save(update_fields=['balance', 'updated_at'])

        unlock = UnlockRecord.objects.create(
            buyer=request.user,
            post=post,
            paid_amount=amount,
        )

        out = UnlockRecordSerializer(unlock)
        return Response(out.data, status=status.HTTP_201_CREATED)


class FavoriteViewSet(viewsets.ModelViewSet):
    serializer_class = FavoriteSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            Favorite.objects.filter(user=self.request.user)
            .prefetch_related(
                Prefetch(
                    'post',
                    queryset=annotate_post_queryset(
                        Post.objects.select_related('author'),
                        viewer=self.request.user,
                    ),
                )
            )
            .order_by('-created_at')
        )

    def perform_create(self, serializer):
        favorite = serializer.save(user=self.request.user)
        if favorite.post.author_id != self.request.user.id:
            create_system_message(
                recipient=favorite.post.author,
                title='帖子被收藏了',
                content=f'你的帖子《{favorite.post.subject}》刚刚收到一个新的收藏。',
            )

    def perform_destroy(self, instance):
        if instance.user_id != self.request.user.id:
            raise permissions.PermissionDenied("无权限删除他人的收藏")
        instance.delete()

    @action(detail=False, methods=['get'])
    def count(self, request):
        count = self.get_queryset().count()
        return Response({'count': count})

    @action(detail=False, methods=['post'])
    def check(self, request):
        post_id = request.data.get('post_id')
        if not post_id:
            return Response({'detail': '必须提供 post_id'}, status=status.HTTP_400_BAD_REQUEST)

        exists = Favorite.objects.filter(user=request.user, post_id=post_id).exists()
        return Response({'is_favorited': exists})


class UserMessageViewSet(viewsets.ModelViewSet):
    serializer_class = UserMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = UserMessage.objects.filter(recipient=self.request.user).select_related('sender')
        message_type = self.request.query_params.get('message_type')
        if message_type:
            qs = qs.filter(message_type=message_type)
        return qs.order_by('-created_at')

    def perform_create(self, serializer):
        recipient = serializer.validated_data.get('recipient') or self.request.user
        decision = moderate_text_fields(
            {
                'title': serializer.validated_data.get('title', ''),
                'content': serializer.validated_data.get('content', ''),
            },
            content_type='message',
            strict=True,
        )
        record = record_decision(user=self.request.user, content_type='message', decision=decision)
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        if decision.result == 'review':
            raise serializers.ValidationError({'detail': decision.message})
        message = serializer.save(
            sender=self.request.user if recipient != self.request.user else None,
            recipient=recipient,
            message_type=UserMessage.MessageType.USER if recipient != self.request.user else UserMessage.MessageType.SYSTEM,
        )
        attach_object_id([record], message.id)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        if 'is_read' in request.data:
            instance.is_read = bool(request.data.get('is_read'))
            instance.save(update_fields=['is_read'])
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        qs = self.get_queryset()
        return Response(
            {
                'total': qs.count(),
                'unread': qs.filter(is_read=False).count(),
                'system': qs.filter(message_type=UserMessage.MessageType.SYSTEM).count(),
                'user': qs.filter(message_type=UserMessage.MessageType.USER).count(),
            }
        )


class UserFeedbackViewSet(viewsets.ModelViewSet):
    serializer_class = UserFeedbackSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        queryset = UserFeedback.objects.select_related('user', 'processed_by')
        if self.request.user.is_staff:
            return queryset.order_by('status', '-created_at')
        return queryset.filter(user=self.request.user).order_by('-created_at')

    def perform_create(self, serializer):
        decision = moderate_text_fields(
            {
                'title': serializer.validated_data.get('title', ''),
                'contact': serializer.validated_data.get('contact', ''),
                'content': serializer.validated_data.get('content', ''),
            },
            content_type='feedback',
            strict=False,
        )
        record = record_decision(user=self.request.user, content_type='feedback', decision=decision)
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        feedback = serializer.save(user=self.request.user)
        attach_object_id([record], feedback.id)
