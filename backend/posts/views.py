from django.core.cache import cache
from django.db.models import Q
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from interactions.services import create_system_message
from profiles.completion import build_profile_completion
from transactions.services import touch_user_activity
from transactions.models import RiskEvent
from transactions.services import assert_daily_action_limit, record_risk_event
from users.models import CustomUser
from users.platform import get_platform_settings
from users.wechat_security import ensure_no_public_contact_info, ensure_text_fields_safe
from users.tasks import submit_post_media_audits_task

from .models import Post
from .query import annotate_post_queryset, bump_post_list_cache_version, get_post_list_cache_key, get_post_list_cache_ttl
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

        city = (self.request.query_params.get('city') or '').strip()
        if city:
            queryset = queryset.filter(location_city=city)

        district = (self.request.query_params.get('district') or '').strip()
        if district:
            queryset = queryset.filter(location_district=district)

        subway_station = (self.request.query_params.get('subway_station') or '').strip()
        if subway_station:
            queryset = queryset.filter(location_subway_station=subway_station)

        queryset = annotate_post_queryset(queryset, viewer=self.request.user)

        if mine == '1':
            return queryset.order_by('-created_at')
        if self.request.user.role == CustomUser.Role.TEACHER:
            return queryset.order_by('-created_at')
        return queryset.order_by('-author__total_score', '-author__completed_order_count', '-created_at')

    def list(self, request, *args, **kwargs):
        cache_ttl = get_post_list_cache_ttl()
        if cache_ttl <= 0:
            return super().list(request, *args, **kwargs)

        cache_key = get_post_list_cache_key(request)
        cached_payload = cache.get(cache_key)
        if cached_payload is not None:
            return Response(cached_payload)

        response = super().list(request, *args, **kwargs)
        if response.status_code == status.HTTP_200_OK:
            cache.set(cache_key, response.data, cache_ttl)
        return response

    def _get_role_post_type(self):
        if self.request.user.role == CustomUser.Role.TEACHER:
            return Post.PostType.STUDENT
        return Post.PostType.PARENT

    def _ensure_can_publish(self):
        if self.request.user.is_blacklisted:
            raise permissions.PermissionDenied('Blacklisted users cannot create posts.')

        platform_settings = get_platform_settings()
        if (
            self.request.user.role == CustomUser.Role.TEACHER
            and platform_settings.allow_teacher_publish_without_complete_profile
        ):
            return
        if (
            self.request.user.role == CustomUser.Role.EMPLOYER
            and platform_settings.allow_employer_publish_without_complete_profile
        ):
            return

        completion = build_profile_completion(self.request.user, create_missing=False)
        if not completion['is_complete']:
            missing = ', '.join(completion['missing_fields'])
            raise permissions.PermissionDenied(f'Complete the required profile fields before publishing: {missing}')

    def _run_content_security_checks(self, serializer):
        instance = getattr(serializer, 'instance', None)
        validated_data = serializer.validated_data
        selected_location = validated_data.get('selected_location') or {}

        def pick(field_name, default=''):
            if field_name in validated_data:
                return validated_data.get(field_name)
        if instance is not None:
            return getattr(instance, field_name, default)
        return default

        openid = getattr(self.request.user, 'wechat_openid', '')
        fields = {
            'subject': pick('subject'),
            'content': pick('content'),
            'location_province': selected_location.get('province') or pick('location_province'),
            'location_city': selected_location.get('city') or pick('location_city'),
            'location_district': selected_location.get('district') or pick('location_district'),
            'location_street': selected_location.get('street') or pick('location_street'),
            'location_subway_station': selected_location.get('subway_station') or pick('location_subway_station'),
            'location_subway_line': selected_location.get('subway_line') or pick('location_subway_line'),
            'location_text': selected_location.get('location_text') or pick('location_text'),
            'subject_tag': pick('subject_tag'),
            'goal_text': pick('goal_text'),
        }
        ensure_text_fields_safe(fields, openid=openid)
        ensure_no_public_contact_info(fields)

    def _queue_post_media_audit(self, post, serializer):
        image_urls = serializer.validated_data.get('image_urls') or []
        if not image_urls:
            return
        submit_post_media_audits_task.delay(
            post_id=post.id,
            openid=self.request.user.wechat_openid,
            image_urls=image_urls,
        )

    def perform_create(self, serializer):
        self._ensure_can_publish()
        assert_daily_action_limit(user=self.request.user, event_type=RiskEvent.EventType.POST_CREATE)
        self._run_content_security_checks(serializer)
        platform_settings = get_platform_settings()
        review_status = (
            Post.ReviewStatus.PENDING_REVIEW
            if platform_settings.require_post_review
            else Post.ReviewStatus.APPROVED
        )
        post = serializer.save(
            author=self.request.user,
            post_type=self._get_role_post_type(),
            review_status=review_status,
            review_note='',
            reviewed_at=None if platform_settings.require_post_review else timezone.now(),
            is_active=not platform_settings.require_post_review,
        )
        self._queue_post_media_audit(post, serializer)
        touch_user_activity(self.request.user)
        record_risk_event(user=self.request.user, event_type=RiskEvent.EventType.POST_CREATE, request=self.request, metadata={'post_id': post.id})
        bump_post_list_cache_version()
        create_system_message(
            recipient=self.request.user,
            title='Post submitted for review' if platform_settings.require_post_review else 'Post published',
            content=(
                f'Your post "{post.subject}" has been submitted for moderation.'
                if platform_settings.require_post_review
                else f'Your post "{post.subject}" is now live.'
            ),
        )

    def perform_update(self, serializer):
        instance = self.get_object()
        if instance.author_id != self.request.user.id:
            raise permissions.PermissionDenied('You cannot edit another user post.')

        self._ensure_can_publish()
        self._run_content_security_checks(serializer)
        platform_settings = get_platform_settings()
        review_status = (
            Post.ReviewStatus.PENDING_REVIEW
            if platform_settings.require_post_review
            else Post.ReviewStatus.APPROVED
        )
        post = serializer.save(
            post_type=self._get_role_post_type(),
            review_status=review_status,
            review_note='',
            reviewed_at=None if platform_settings.require_post_review else timezone.now(),
            is_active=not platform_settings.require_post_review,
        )
        self._queue_post_media_audit(post, serializer)
        touch_user_activity(self.request.user)
        record_risk_event(user=self.request.user, event_type=RiskEvent.EventType.POST_UPDATE, request=self.request, metadata={'post_id': post.id})
        bump_post_list_cache_version()
        create_system_message(
            recipient=self.request.user,
            title='Post resubmitted for review' if platform_settings.require_post_review else 'Post updated',
            content=(
                f'Your post "{post.subject}" has been updated and is waiting for review again.'
                if platform_settings.require_post_review
                else f'Your post "{post.subject}" has been updated successfully.'
            ),
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.author_id != request.user.id:
            return Response({'detail': 'You cannot delete another user post.'}, status=status.HTTP_403_FORBIDDEN)

        instance.is_active = False
        instance.save(update_fields=['is_active', 'updated_at'])
        bump_post_list_cache_version()
        create_system_message(
            recipient=request.user,
            title='Post disabled',
            content=f'Your post "{instance.subject}" has been taken offline.',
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
        bump_post_list_cache_version()
        create_system_message(
            recipient=request.user,
            title='Post status updated',
            content=f'Your post "{post.subject}" is now {"active" if post.is_active else "inactive"}.',
        )

        serializer = self.get_serializer(post)
        return Response(serializer.data)
