from django.db.models import Q
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from interactions.services import create_system_message
from profiles.completion import build_profile_completion
from transactions.services import touch_user_activity
from users.models import CustomUser

from .models import Post
from .serializers import PostSerializer


class PostViewSet(viewsets.ModelViewSet):
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _visible_posts_queryset(self):
        queryset = Post.objects.select_related('author').filter(
            is_active=True,
            review_status=Post.ReviewStatus.APPROVED,
            author__is_blacklisted=False,
        )
        if self.request.user.role == CustomUser.Role.TEACHER:
            return queryset.filter(
                author__role=CustomUser.Role.EMPLOYER,
                post_type=Post.PostType.PARENT,
            )
        return queryset.filter(
            author__role=CustomUser.Role.TEACHER,
            post_type=Post.PostType.STUDENT,
        )

    def get_queryset(self):
        queryset = Post.objects.select_related('author')
        mine = self.request.query_params.get('mine')

        if mine == '1':
            queryset = queryset.filter(author=self.request.user)
        else:
            visible_queryset = self._visible_posts_queryset()
            if self.action == 'retrieve':
                queryset = queryset.filter(Q(author=self.request.user) | Q(id__in=visible_queryset.values('id')))
            else:
                queryset = visible_queryset

        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(Q(subject__icontains=search) | Q(content__icontains=search))

        if mine == '1':
            return queryset.order_by('-created_at')
        if self.request.user.role == CustomUser.Role.TEACHER:
            return queryset.order_by('-created_at')
        return queryset.order_by('-author__total_score', '-author__completed_order_count', '-created_at')

    def _get_role_post_type(self):
        if self.request.user.role == CustomUser.Role.TEACHER:
            return Post.PostType.STUDENT
        return Post.PostType.PARENT

    def _ensure_can_publish(self):
        if self.request.user.is_blacklisted:
            raise permissions.PermissionDenied('Blacklisted users cannot create posts.')

        completion = build_profile_completion(self.request.user)
        if not completion['is_complete']:
            missing = '、'.join(completion['missing_fields'])
            raise permissions.PermissionDenied(f'请先完善资料后再发布。当前缺少：{missing}')

    def perform_create(self, serializer):
        self._ensure_can_publish()
        post = serializer.save(
            author=self.request.user,
            post_type=self._get_role_post_type(),
            review_status=Post.ReviewStatus.PENDING_REVIEW,
            review_note='',
            reviewed_at=None,
            is_active=False,
        )
        touch_user_activity(self.request.user)
        create_system_message(
            recipient=self.request.user,
            title='帖子已提交审核',
            content=f'你的帖子《{post.subject}》已提交审核，通过后才会公开展示。',
        )

    def perform_update(self, serializer):
        instance = self.get_object()
        if instance.author_id != self.request.user.id:
            raise permissions.PermissionDenied('You cannot edit another user post.')

        self._ensure_can_publish()
        post = serializer.save(
            post_type=self._get_role_post_type(),
            review_status=Post.ReviewStatus.PENDING_REVIEW,
            review_note='',
            reviewed_at=None,
            is_active=False,
        )
        touch_user_activity(self.request.user)
        create_system_message(
            recipient=self.request.user,
            title='帖子已重新提交审核',
            content=f'你的帖子《{post.subject}》已更新，并重新进入审核队列。',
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
            content=f'你的帖子《{instance.subject}》已下架。',
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'])
    def toggle_active(self, request, pk=None):
        post = self.get_object()
        if post.author_id != request.user.id:
            return Response({'detail': 'You cannot operate another user post.'}, status=status.HTTP_403_FORBIDDEN)
        if post.review_status != Post.ReviewStatus.APPROVED:
            return Response({'detail': 'Only approved posts can be toggled active.'}, status=status.HTTP_400_BAD_REQUEST)

        post.is_active = not post.is_active
        post.save(update_fields=['is_active', 'updated_at'])
        create_system_message(
            recipient=request.user,
            title='帖子状态已更新',
            content=f'你的帖子《{post.subject}》已{"启用" if post.is_active else "停用"}。',
        )

        serializer = self.get_serializer(post)
        return Response(serializer.data)
