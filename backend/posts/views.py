from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from interactions.services import create_system_message
from transactions.services import touch_user_activity

from .models import Post
from .serializers import PostSerializer


class PostViewSet(viewsets.ModelViewSet):
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Post.objects.select_related('author').order_by('-author__exposure_score', '-created_at')

        post_type = self.request.query_params.get('post_type')
        if post_type:
            qs = qs.filter(post_type=post_type)

        mine = self.request.query_params.get('mine')
        if mine == '1':
            qs = qs.filter(author=self.request.user)
        else:
            qs = qs.filter(is_active=True, author__is_blacklisted=False)

        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(subject__icontains=search)

        return qs

    def perform_create(self, serializer):
        if self.request.user.is_blacklisted:
            raise permissions.PermissionDenied('Blacklisted users cannot create posts.')
        post = serializer.save(author=self.request.user)
        touch_user_activity(self.request.user)
        create_system_message(
            recipient=self.request.user,
            title='帖子已发布',
            content=f'你的帖子《{post.subject}》已经发布成功。',
        )

    def perform_update(self, serializer):
        instance = self.get_object()
        if instance.author_id != self.request.user.id:
            raise permissions.PermissionDenied('You cannot edit another user post.')
        post = serializer.save()
        touch_user_activity(self.request.user)
        create_system_message(
            recipient=self.request.user,
            title='帖子已更新',
            content=f'你的帖子《{post.subject}》已经更新。',
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.author_id != request.user.id:
            return Response({'detail': 'You cannot delete another user post.'}, status=status.HTTP_403_FORBIDDEN)
        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])
        create_system_message(
            recipient=request.user,
            title='帖子已下架',
            content=f'你的帖子《{instance.subject}》已被下架。',
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        post = self.get_object()
        if post.author_id != request.user.id:
            return Response({'detail': 'You cannot operate another user post.'}, status=status.HTTP_403_FORBIDDEN)

        post.is_active = not post.is_active
        post.save(update_fields=['is_active', 'updated_at'])
        create_system_message(
            recipient=request.user,
            title='帖子状态已更新',
            content=f'你的帖子《{post.subject}》已{"启用" if post.is_active else "停用"}。',
        )

        serializer = self.get_serializer(post)
        return Response(serializer.data)
