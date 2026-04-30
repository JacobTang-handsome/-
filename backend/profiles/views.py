import base64
import binascii

from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from interactions.services import create_system_message
from posts.models import Post
from posts.query import annotate_post_queryset
from posts.serializers import PostSerializer
from users.models import CustomUser
from users.wechat_security import ensure_image_file_safe, ensure_no_public_contact_info, ensure_text_fields_safe

from .models import Resume, UserProfile
from .serializers import (
    PublicProfileSerializer,
    PublicResumeSerializer,
    PublicUserSummarySerializer,
    ResumeSerializer,
    UserProfileSerializer,
)
from .services import verify_education_identity


class UserProfileViewSet(viewsets.ModelViewSet):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserProfile.objects.filter(user=self.request.user).order_by('-updated_at')

    def _run_content_security_checks(self, serializer):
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
            'chsi_code': pick('chsi_code'),
            'location_text': location_payload.get('text') or pick('location_text'),
            'location_poi_name': location_payload.get('poi_name') or pick('location_poi_name'),
            'location_address': location_payload.get('address') or pick('location_address'),
            'employer_student_grade': pick('employer_student_grade'),
            'employer_target_subject': pick('employer_target_subject'),
            'employer_budget_note': pick('employer_budget_note'),
            'employer_requirements': pick('employer_requirements'),
        }
        ensure_text_fields_safe(fields)
        ensure_no_public_contact_info(fields)

    def perform_create(self, serializer):
        self._run_content_security_checks(serializer)
        serializer.save(user=self.request.user)

    def perform_update(self, serializer):
        self._run_content_security_checks(serializer)
        serializer.save()


class ResumeViewSet(viewsets.ModelViewSet):
    serializer_class = ResumeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def _ensure_teacher(self):
        if self.request.user.role != CustomUser.Role.TEACHER:
            raise permissions.PermissionDenied('Only teachers can manage resumes.')

    def get_queryset(self):
        self._ensure_teacher()
        return Resume.objects.filter(user=self.request.user)

    def _run_content_security_checks(self, serializer):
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
            'expected_subject': pick('expected_subject'),
            'subject_tags': pick('subject_tags', []),
            'intro': pick('intro'),
            'experience': pick('experience'),
            'teaching_cases': pick('teaching_cases'),
            'personality_traits': pick('personality_traits'),
            'hobbies': pick('hobbies'),
            'cuhksz_identifier': pick('cuhksz_identifier'),
        }
        ensure_text_fields_safe(fields)
        ensure_no_public_contact_info(fields)

    def perform_create(self, serializer):
        self._ensure_teacher()
        self._run_content_security_checks(serializer)
        resume = serializer.save(user=self.request.user)
        create_system_message(
            recipient=self.request.user,
            title='简历已创建',
            content=f'你的老师简历已保存，当前擅长学科：{resume.expected_subject or "未填写"}。',
        )

    def perform_update(self, serializer):
        self._ensure_teacher()
        self._run_content_security_checks(serializer)
        serializer.save()
        create_system_message(
            recipient=self.request.user,
            title='简历已更新',
            content='你的老师简历信息刚刚更新成功。',
        )

    def _build_inline_upload(self, request):
        file_base64 = (request.data.get('file_base64') or '').strip()
        if not file_base64:
            return None

        if ';base64,' in file_base64:
            file_base64 = file_base64.split(';base64,', 1)[1]

        file_name = (request.data.get('file_name') or 'verification-material.jpg').strip() or 'verification-material.jpg'
        content_type = (request.data.get('content_type') or 'image/jpeg').strip() or 'image/jpeg'

        try:
            file_bytes = base64.b64decode(file_base64, validate=True)
        except (binascii.Error, ValueError):
            raise ValueError('Invalid base64 image payload.')

        return SimpleUploadedFile(file_name, file_bytes, content_type=content_type)

    @action(detail=False, methods=['post'], parser_classes=[JSONParser, MultiPartParser, FormParser])
    def upload_verification_material(self, request):
        self._ensure_teacher()
        upload = request.FILES.get('file')
        if not upload:
            try:
                upload = self._build_inline_upload(request)
            except ValueError as exc:
                return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if not upload:
            return Response({'detail': '请上传认证材料图片。'}, status=status.HTTP_400_BAD_REQUEST)

        content_type = (upload.content_type or '').lower()
        if content_type and not content_type.startswith('image/'):
            return Response({'detail': '认证材料仅支持图片文件。'}, status=status.HTTP_400_BAD_REQUEST)

        ensure_image_file_safe(upload, field_name='verification_material')

        suffix = upload.name.rsplit('.', 1)[-1].lower() if '.' in upload.name else 'jpg'
        safe_suffix = suffix if suffix in {'jpg', 'jpeg', 'png', 'webp'} else 'jpg'
        filename = f'education_verifications/user_{request.user.id}/{timezone.now():%Y%m%d%H%M%S%f}.{safe_suffix}'
        stored_path = default_storage.save(filename, upload)
        url = default_storage.url(stored_path)
        if not url.startswith('http'):
            url = request.build_absolute_uri(url)
        return Response({'url': url, 'path': stored_path})

    @action(detail=False, methods=['post'])
    def verify_chsi(self, request):
        self._ensure_teacher()
        resume = Resume.objects.filter(user=request.user).first()
        if not resume:
            return Response({'detail': '请先完善个人简历后再进行学历认证。'}, status=status.HTTP_400_BAD_REQUEST)

        method = (request.data.get('method') or request.data.get('education_verification_method') or '').strip()
        verification_code = (request.data.get('verification_code') or '').strip()
        material_urls = request.data.get('material_urls') or request.data.get('education_verification_materials') or []
        cuhksz_identifier = (request.data.get('cuhksz_identifier') or '').strip()

        result = verify_education_identity(
            real_name=request.user.nickname or request.user.username,
            school=resume.school,
            graduation_year=resume.graduation_year,
            method=method,
            verification_code=verification_code,
            material_urls=material_urls,
            cuhksz_identifier=cuhksz_identifier,
        )

        resume.education_verification_method = method
        resume.education_verification_materials = material_urls if isinstance(material_urls, list) else []
        resume.cuhksz_identifier = cuhksz_identifier
        resume.chsi_verification_status = result['status']
        resume.chsi_verification_note = result['note']
        resume.chsi_last_verified_at = timezone.now()
        resume.chsi_payload = result['payload']
        resume.save(
            update_fields=[
                'education_verification_method',
                'education_verification_materials',
                'cuhksz_identifier',
                'chsi_verification_status',
                'chsi_verification_note',
                'chsi_last_verified_at',
                'chsi_payload',
                'updated_at',
            ]
        )

        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        profile.chsi_code = verification_code
        profile.is_chsi_verified = result['verified']
        profile.chsi_verified_at = timezone.now() if result['verified'] else None
        profile.chsi_result_payload = result['payload']
        profile.save(
            update_fields=[
                'chsi_code',
                'is_chsi_verified',
                'chsi_verified_at',
                'chsi_result_payload',
                'updated_at',
            ]
        )

        create_system_message(
            recipient=request.user,
            title='学历认证结果已更新',
            content=result['note'],
        )

        return Response(
            {
                'verified': result['verified'],
                'status': result['status'],
                'note': result['note'],
                'resume': self.get_serializer(resume).data,
            }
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
