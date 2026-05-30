from decimal import Decimal, InvalidOperation

from django.core.cache import cache
from django.db.models import Q
from django.utils import timezone
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from interactions.services import create_system_message
from moderation.services import attach_object_id, moderate_text_fields, record_decision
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

    ORDERING_MAP = {
        'orders_desc': ('-author__completed_order_count', '-created_at'),
        'rating_desc': ('-author__verified_review_avg_score', '-author__rating_score_ratio', '-created_at'),
        'success_rate_desc': ('-author__completed_order_count', 'author__cancel_or_fail_count', '-created_at'),
        'price_asc': ('unlock_fee', '-created_at'),
        'price_desc': ('-unlock_fee', '-created_at'),
        'newest': ('-created_at',),
    }

    def _get_decimal_param(self, name):
        value = (self.request.query_params.get(name) or '').strip()
        if not value:
            return None
        try:
            return Decimal(value)
        except (InvalidOperation, ValueError):
            return None

    def _visible_posts_queryset(self):
        queryset = Post.objects.select_related('author', 'author__profile', 'author__resume').filter(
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
        queryset = Post.objects.select_related('author', 'author__profile', 'author__resume')
        mine = self.request.query_params.get('mine')

        if mine == '1':
            queryset = queryset.filter(author=self.request.user).exclude(review_status=Post.ReviewStatus.REMOVED)
        else:
            visible_queryset = self._visible_posts_queryset()
            if self.action in {'retrieve', 'update', 'partial_update', 'destroy', 'toggle_active'}:
                queryset = queryset.filter(Q(author=self.request.user) | Q(id__in=visible_queryset.values('id')))
            else:
                queryset = visible_queryset

        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(Q(subject__icontains=search) | Q(content__icontains=search))

        subject = (self.request.query_params.get('subject') or '').strip()
        if subject:
            queryset = queryset.filter(
                Q(subject_tag__icontains=subject)
                | Q(subject__icontains=subject)
                | Q(content__icontains=subject)
                | Q(goal_text__icontains=subject)
            )

        teaching_method = (self.request.query_params.get('teaching_method') or '').strip()
        if teaching_method == 'online':
            queryset = queryset.filter(Q(content__icontains='线上') | Q(goal_text__icontains='线上') | Q(subject__icontains='线上'))
        elif teaching_method == 'offline':
            queryset = queryset.filter(
                Q(content__icontains='线下')
                | Q(content__icontains='上门')
                | Q(goal_text__icontains='线下')
                | Q(goal_text__icontains='上门')
                | Q(subject__icontains='线下')
                | Q(subject__icontains='上门')
            )

        min_price = self._get_decimal_param('min_price')
        if min_price is not None:
            queryset = queryset.filter(unlock_fee__gte=min_price)

        max_price = self._get_decimal_param('max_price')
        if max_price is not None:
            queryset = queryset.filter(unlock_fee__lte=max_price)

        gender = (self.request.query_params.get('gender') or '').strip()
        if gender == 'male':
            queryset = queryset.filter(Q(content__icontains='男老师') | Q(subject__icontains='男老师'))
        elif gender == 'female':
            queryset = queryset.filter(Q(content__icontains='女老师') | Q(subject__icontains='女老师'))

        verified = (self.request.query_params.get('verified') or '').strip()
        if verified == '1':
            queryset = queryset.filter(show_verification_tag=True, author__profile__is_student_verified=True)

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
        ordering = self.request.query_params.get('ordering')
        if ordering in self.ORDERING_MAP:
            return queryset.order_by(*self.ORDERING_MAP[ordering])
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
        decision = moderate_text_fields(fields, content_type='post', strict=True)
        record = record_decision(user=self.request.user, content_type='post', decision=decision)
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        ensure_text_fields_safe(fields, openid=openid)
        ensure_no_public_contact_info(fields)
        return decision, [record]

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
        assert_daily_action_limit(
            user=self.request.user,
            event_type=RiskEvent.EventType.POST_CREATE,
            count_queryset=Post.objects.filter(
                author=self.request.user,
                review_status=Post.ReviewStatus.APPROVED,
                is_active=True,
            ),
            detail='新用户每天最多发布 2 次，请明天再试。',
        )
        moderation_decision, moderation_records = self._run_content_security_checks(serializer)
        platform_settings = get_platform_settings()
        review_status = (
            Post.ReviewStatus.PENDING_REVIEW
            if platform_settings.require_post_review or moderation_decision.result == 'review' or self.request.user.manual_review_required
            else Post.ReviewStatus.APPROVED
        )
        requires_review = review_status == Post.ReviewStatus.PENDING_REVIEW
        post = serializer.save(
            author=self.request.user,
            post_type=self._get_role_post_type(),
            review_status=review_status,
            review_note=moderation_decision.reason if moderation_decision.result == 'review' else '',
            reviewed_at=None if requires_review else timezone.now(),
            is_active=not requires_review,
        )
        attach_object_id(moderation_records, post.id)
        self._queue_post_media_audit(post, serializer)
        touch_user_activity(self.request.user)
        record_risk_event(user=self.request.user, event_type=RiskEvent.EventType.POST_CREATE, request=self.request, metadata={'post_id': post.id})
        bump_post_list_cache_version()
        create_system_message(
            recipient=self.request.user,
            title='帖子已提交审核' if requires_review else '帖子已发布',
            content=(
                f'你的帖子《{post.subject}》已提交审核，请等待平台处理。'
                if requires_review
                else f'你的帖子《{post.subject}》已发布，现在会正常展示。'
            ),
        )

    def perform_update(self, serializer):
        instance = self.get_object()
        if instance.author_id != self.request.user.id:
            raise permissions.PermissionDenied('You cannot edit another user post.')

        self._ensure_can_publish()
        moderation_decision, moderation_records = self._run_content_security_checks(serializer)
        platform_settings = get_platform_settings()
        review_status = (
            Post.ReviewStatus.PENDING_REVIEW
            if platform_settings.require_post_review or moderation_decision.result == 'review' or self.request.user.manual_review_required
            else Post.ReviewStatus.APPROVED
        )
        requires_review = review_status == Post.ReviewStatus.PENDING_REVIEW
        post = serializer.save(
            post_type=self._get_role_post_type(),
            review_status=review_status,
            review_note=moderation_decision.reason if moderation_decision.result == 'review' else '',
            reviewed_at=None if requires_review else timezone.now(),
            is_active=not requires_review,
        )
        attach_object_id(moderation_records, post.id)
        self._queue_post_media_audit(post, serializer)
        touch_user_activity(self.request.user)
        record_risk_event(user=self.request.user, event_type=RiskEvent.EventType.POST_UPDATE, request=self.request, metadata={'post_id': post.id})
        bump_post_list_cache_version()
        create_system_message(
            recipient=self.request.user,
            title='帖子已重新提交审核' if requires_review else '帖子已更新',
            content=(
                f'你的帖子《{post.subject}》已更新，并重新进入审核。'
                if requires_review
                else f'你的帖子《{post.subject}》已更新成功。'
            ),
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.author_id != request.user.id:
            return Response({'detail': 'You cannot delete another user post.'}, status=status.HTTP_403_FORBIDDEN)

        instance.is_active = False
        instance.review_status = Post.ReviewStatus.REMOVED
        instance.review_note = 'User deleted this post.'
        instance.save(update_fields=['is_active', 'review_status', 'review_note', 'updated_at'])
        bump_post_list_cache_version()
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
        bump_post_list_cache_version()
        create_system_message(
            recipient=request.user,
            title='帖子状态已更新',
            content=f'你的帖子《{post.subject}》现在已{"上架" if post.is_active else "下架"}。',
        )

        serializer = self.get_serializer(post)
        return Response(serializer.data)
