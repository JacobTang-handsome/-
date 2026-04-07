from decimal import Decimal

from django.db import transaction
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response

from wallet.models import Wallet

from .models import Favorite, Post, Resume, UnlockRecord, UserMessage, UserProfile
from .serializers import (
    FavoriteSerializer,
    PostSerializer,
    ResumeSerializer,
    UnlockRecordSerializer,
    UserMessageSerializer,
    UserProfileSerializer,
)


class UserProfileViewSet(viewsets.ModelViewSet):
    """
    用户画像：每个用户只维护自己的那条记录。
    """

    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserProfile.objects.filter(user=self.request.user).order_by('-updated_at')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class PostViewSet(viewsets.ModelViewSet):
    """
    大一统帖子表：默认只返回 is_active=True 的帖子。
    """

    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Post.objects.select_related('author')

        post_type = self.request.query_params.get('post_type')
        if post_type:
            qs = qs.filter(post_type=post_type)

        mine = self.request.query_params.get('mine')
        if mine == '1':
            qs = qs.filter(author=self.request.user)
        else:
            qs = qs.filter(is_active=True)

        return qs

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    def destroy(self, request, *args, **kwargs):
        # 软下架
        instance = self.get_object()
        if instance.author_id != request.user.id:
            return Response({'detail': '无权限'}, status=status.HTTP_403_FORBIDDEN)
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])
        return Response(status=status.HTTP_204_NO_CONTENT)


class UnlockRecordViewSet(viewsets.ModelViewSet):
    """
    解锁流水（账本）：创建时会扣钱，必须 transaction.atomic + select_for_update。
    """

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

        # 扣款必须锁行，防止并发超扣
        wallet = Wallet.objects.select_for_update().get(user=request.user)
        amount = Decimal(post.unlock_fee)

        if wallet.balance < amount:
            return Response({'detail': '余额不足'}, status=status.HTTP_400_BAD_REQUEST)

        # 避免重复扣费：唯一约束 buyer+post；这里提前检查给更友好的报错
        if UnlockRecord.objects.filter(buyer=request.user, post=post).exists():
            return Response({'detail': '该帖子已解锁'}, status=status.HTTP_400_BAD_REQUEST)

        # 扣款 + 写账本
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
        return Favorite.objects.filter(user=self.request.user).select_related('post')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class UserMessageViewSet(viewsets.ModelViewSet):
    serializer_class = UserMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserMessage.objects.filter(recipient=self.request.user).select_related('sender')

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user, recipient=self.request.user)

    def partial_update(self, request, *args, **kwargs):
        instance = self.get_object()
        if 'is_read' in request.data:
            instance.is_read = bool(request.data.get('is_read'))
            instance.save(update_fields=['is_read'])
        serializer = self.get_serializer(instance)
        return Response(serializer.data)


class ResumeViewSet(viewsets.ModelViewSet):
    serializer_class = ResumeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Resume.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

