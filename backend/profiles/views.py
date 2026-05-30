import logging

from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from interactions.services import create_system_message
from moderation.services import attach_object_id, moderate_text_fields, record_decision
from posts.models import Post
from posts.query import annotate_post_queryset
from posts.serializers import PostSerializer
from users.models import CustomUser
from users.wechat_security import ensure_no_public_contact_info, ensure_text_fields_safe

from .models import Resume, UserProfile
from .serializers import (
    PublicProfileSerializer,
    PublicResumeSerializer,
    PublicUserSummarySerializer,
    ResumeSerializer,
    UserProfileSerializer,
)

logger = logging.getLogger(__name__)
COMPOUND_SURNAMES = ("欧阳", "司马", "诸葛", "上官", "夏侯", "慕容")


def _family_name(name):
    text = (name or '').strip()
    if not text:
        return ''
    for surname in COMPOUND_SURNAMES:
        if text.startswith(surname):
            return surname
    return text[:1]


def _sync_employer_display_name(user, profile):
    if user.role != CustomUser.Role.EMPLOYER:
        return
    suffix_map = {
        UserProfile.EmployerIdentity.PARENT: '家长',
        UserProfile.EmployerIdentity.STUDENT: '同学',
    }
    suffix = suffix_map.get(profile.employer_identity)
    family_name = _family_name(profile.real_name)
    if not suffix or not family_name:
        return
    display_name = f'{family_name}{suffix}'
    if user.nickname == display_name:
        return
    user.nickname = display_name
    user.save(update_fields=['nickname'])


def _request_payload(request):
    if hasattr(request.data, 'items'):
        return {key: value for key, value in request.data.items()}
    return dict(request.data or {})


class UserProfileViewSet(viewsets.ModelViewSet):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserProfile.objects.filter(user=self.request.user).order_by('-updated_at')

    def _run_content_security_checks(self, serializer, *, pending_payload=None):
        instance = getattr(serializer, 'instance', None)
        validated_data = serializer.validated_data
        location_payload = validated_data.get('_location_payload') or {}

        def pick(field_name, default=''):
            if field_name in validated_data:
                return validated_data.get(field_name)
            if instance is not None:
                return getattr(instance, field_name, default)
            return default

        fields = {
            'real_name': pick('real_name'),
            'location_province': location_payload.get('province') or pick('location_province'),
            'location_city': location_payload.get('city') or pick('location_city'),
            'location_district': location_payload.get('district') or pick('location_district'),
            'location_street': location_payload.get('street') or pick('location_street'),
            'location_subway_station': location_payload.get('subway_station') or pick('location_subway_station'),
            'location_subway_line': location_payload.get('subway_line') or pick('location_subway_line'),
            'location_text': location_payload.get('location_text') or pick('location_text'),
            'employer_student_grade': pick('employer_student_grade'),
            'employer_target_subject': pick('employer_target_subject'),
            'employer_budget_note': pick('employer_budget_note'),
            'employer_requirements': pick('employer_requirements'),
        }
        decision = moderate_text_fields(fields, content_type='profile', strict=True)
        record = record_decision(
            user=self.request.user,
            content_type='profile',
            decision=decision,
            object_id=instance.id if instance else '',
            pending_payload=pending_payload if decision.result == 'review' else None,
        )
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        if decision.result == 'review':
            return decision, [record]
        ensure_text_fields_safe(fields)
        ensure_no_public_contact_info(fields)
        return decision, [record]

    def _pending_response(self, decision):
        return Response(
            {
                'detail': decision.message,
                'moderation_status': 'pending_review',
            },
            status=status.HTTP_202_ACCEPTED,
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decision, records = self._run_content_security_checks(serializer, pending_payload=_request_payload(request))
        if decision.result == 'review':
            return self._pending_response(decision)
        profile = serializer.save(user=request.user)
        attach_object_id(records, profile.id)
        _sync_employer_display_name(request.user, profile)
        return Response(self.get_serializer(profile).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        decision, records = self._run_content_security_checks(serializer, pending_payload=_request_payload(request))
        if decision.result == 'review':
            return self._pending_response(decision)
        profile = serializer.save()
        attach_object_id(records, profile.id)
        _sync_employer_display_name(request.user, profile)
        return Response(self.get_serializer(profile).data)

    def perform_create(self, serializer):
        decision, records = self._run_content_security_checks(serializer)
        if decision.result == 'review':
            return
        profile = serializer.save(user=self.request.user)
        attach_object_id(records, profile.id)
        _sync_employer_display_name(self.request.user, profile)

    def perform_update(self, serializer):
        decision, records = self._run_content_security_checks(serializer)
        if decision.result == 'review':
            return
        profile = serializer.save()
        attach_object_id(records, profile.id)
        _sync_employer_display_name(self.request.user, profile)

    @action(detail=False, methods=['get', 'post', 'patch', 'put'], url_path='me')
    def me(self, request):
        if request.method == 'GET':
            profile = UserProfile.objects.filter(user=request.user).first()
            if not profile:
                return Response({'detail': 'Profile not found.'}, status=status.HTTP_404_NOT_FOUND)
            return Response(self.get_serializer(profile).data)

        profile = UserProfile.objects.filter(user=request.user).first()
        created = profile is None
        logger.info(
            'UserProfile upsert start user_id=%s role=%s profile_id=%s created=%s payload=%s',
            request.user.id,
            request.user.role,
            profile.id if profile else None,
            created,
            request.data,
        )

        serializer = self.get_serializer(profile, data=request.data, partial=True)
        if not serializer.is_valid():
            logger.warning(
                'UserProfile upsert validation failed user_id=%s role=%s profile_id=%s errors=%s payload=%s',
                request.user.id,
                request.user.role,
                profile.id if profile else None,
                serializer.errors,
                request.data,
            )
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            decision, records = self._run_content_security_checks(serializer, pending_payload=_request_payload(request))
            if decision.result == 'review':
                return self._pending_response(decision)
            profile = serializer.save(user=request.user)
            attach_object_id(records, profile.id)
            _sync_employer_display_name(request.user, profile)
        except Exception:
            logger.exception(
                'UserProfile upsert failed user_id=%s role=%s profile_id=%s created=%s payload=%s',
                request.user.id,
                request.user.role,
                profile.id if profile else None,
                created,
                request.data,
            )
            raise

        logger.info(
            'UserProfile upsert success user_id=%s role=%s profile_id=%s created=%s',
            request.user.id,
            request.user.role,
            profile.id,
            created,
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class ResumeViewSet(viewsets.ModelViewSet):
    serializer_class = ResumeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _ensure_teacher(self):
        if self.request.user.role != CustomUser.Role.TEACHER:
            raise permissions.PermissionDenied('Only teachers can manage resumes.')

    def get_queryset(self):
        self._ensure_teacher()
        return Resume.objects.filter(user=self.request.user)

    def _run_content_security_checks(self, serializer, *, pending_payload=None):
        instance = getattr(serializer, 'instance', None)
        validated_data = serializer.validated_data

        def pick(field_name, default=''):
            if field_name in validated_data:
                return validated_data.get(field_name)
            if instance is not None:
                return getattr(instance, field_name, default)
            return default

        fields = {
            'school': pick('school'),
            'major': pick('major'),
            'current_grade': pick('current_grade'),
            'subject_tags': pick('subject_tags', []),
            'intro': pick('intro'),
            'experience': pick('experience'),
            'personality_traits': pick('personality_traits'),
            'hobbies': pick('hobbies'),
            'cuhksz_identifier': pick('cuhksz_identifier'),
        }
        decision = moderate_text_fields(fields, content_type='resume', strict=True)
        record = record_decision(
            user=self.request.user,
            content_type='resume',
            decision=decision,
            object_id=instance.id if instance else '',
            pending_payload=pending_payload if decision.result == 'review' else None,
        )
        if decision.result == 'block':
            raise serializers.ValidationError({'detail': decision.message})
        if decision.result == 'review':
            return decision, [record]
        ensure_text_fields_safe(fields)
        ensure_no_public_contact_info(fields)
        return decision, [record]

    def _pending_response(self, decision):
        return Response(
            {
                'detail': decision.message,
                'moderation_status': 'pending_review',
            },
            status=status.HTTP_202_ACCEPTED,
        )

    @action(detail=False, methods=['get', 'post', 'patch', 'put'], url_path='me')
    def me(self, request):
        self._ensure_teacher()
        resume = Resume.objects.filter(user=request.user).first()

        if request.method == 'GET':
            if not resume:
                return Response(None)
            return Response(self.get_serializer(resume).data)

        partial = request.method in {'PATCH', 'POST'}
        serializer = self.get_serializer(resume, data=request.data, partial=partial) if resume else self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decision, records = self._run_content_security_checks(serializer, pending_payload=_request_payload(request))
        if decision.result == 'review':
            return self._pending_response(decision)

        saved_resume = serializer.save(user=request.user) if resume is None else serializer.save()
        attach_object_id(records, saved_resume.id)
        create_system_message(
            recipient=request.user,
            title='简历已更新' if resume else '简历已保存',
            content='你的老师简历已更新。' if resume else '你的老师简历已保存。',
        )
        return Response(
            self.get_serializer(saved_resume).data,
            status=status.HTTP_200_OK if resume else status.HTTP_201_CREATED,
        )

    def create(self, request, *args, **kwargs):
        self._ensure_teacher()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decision, records = self._run_content_security_checks(serializer, pending_payload=_request_payload(request))
        if decision.result == 'review':
            return self._pending_response(decision)
        resume = serializer.save(user=request.user)
        attach_object_id(records, resume.id)
        create_system_message(
            recipient=request.user,
            title='简历已保存',
            content='你的老师简历已保存。',
        )
        return Response(self.get_serializer(resume).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        self._ensure_teacher()
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        decision, records = self._run_content_security_checks(serializer, pending_payload=_request_payload(request))
        if decision.result == 'review':
            return self._pending_response(decision)
        resume = serializer.save()
        attach_object_id(records, resume.id)
        create_system_message(
            recipient=request.user,
            title='简历已更新',
            content='你的老师简历已更新。',
        )
        return Response(self.get_serializer(resume).data)

    def perform_create(self, serializer):
        self._ensure_teacher()
        decision, records = self._run_content_security_checks(serializer)
        if decision.result == 'review':
            return
        resume = serializer.save(user=self.request.user)
        attach_object_id(records, resume.id)
        create_system_message(
            recipient=self.request.user,
            title='简历已创建',
            content=f'你的老师简历已保存，当前擅长学科：{"、".join(resume.subject_tags or []) or "未填写"}。',
        )

    def perform_update(self, serializer):
        self._ensure_teacher()
        decision, records = self._run_content_security_checks(serializer)
        if decision.result == 'review':
            return
        resume = serializer.save()
        attach_object_id(records, resume.id)
        create_system_message(
            recipient=self.request.user,
            title='简历已更新',
            content='你的老师简历信息刚刚更新成功。',
        )


class PublicProfileDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def _visible_posts_queryset(self, viewer, target_user):
        queryset = Post.objects.select_related('author').filter(
            author=target_user,
            is_active=True,
            review_status=Post.ReviewStatus.APPROVED,
            author__is_blacklisted=False,
        )

        if viewer.id == target_user.id:
            return annotate_post_queryset(queryset.order_by('-created_at'), viewer=viewer)

        if viewer.role == CustomUser.Role.TEACHER:
            return annotate_post_queryset(
                queryset.filter(
                    author__role=CustomUser.Role.EMPLOYER,
                    post_type=Post.PostType.PARENT,
                ).order_by('-created_at'),
                viewer=viewer,
            )

        return annotate_post_queryset(
            queryset.filter(
                author__role=CustomUser.Role.TEACHER,
                post_type=Post.PostType.STUDENT,
            ).order_by('-created_at'),
            viewer=viewer,
        )

    def _safe_related(self, user, attr_name):
        try:
            return getattr(user, attr_name)
        except Exception:
            return None

    def get(self, request, user_id):
        target_user = (
            CustomUser.objects.select_related('profile', 'resume')
            .filter(id=user_id, is_blacklisted=False)
            .first()
        )
        if not target_user:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        profile = self._safe_related(target_user, 'profile')
        resume = self._safe_related(target_user, 'resume')
        active_posts = self._visible_posts_queryset(request.user, target_user)

        return Response(
            {
                'user_summary': PublicUserSummarySerializer(target_user).data,
                'profile': PublicProfileSerializer(profile).data if profile else None,
                'resume': (
                    PublicResumeSerializer(resume).data
                    if target_user.role == CustomUser.Role.TEACHER and resume
                    else None
                ),
                'active_posts': PostSerializer(
                    active_posts,
                    many=True,
                    context={'request': request},
                ).data,
            }
        )
