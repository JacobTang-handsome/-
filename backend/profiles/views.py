from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from interactions.services import create_system_message

from .models import Resume, UserProfile
from .serializers import ResumeSerializer, UserProfileSerializer
from .services import verify_chsi_identity


class UserProfileViewSet(viewsets.ModelViewSet):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserProfile.objects.filter(user=self.request.user).order_by('-updated_at')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ResumeViewSet(viewsets.ModelViewSet):
    serializer_class = ResumeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Resume.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        resume = serializer.save(user=self.request.user)
        create_system_message(
            recipient=self.request.user,
            title='简历已创建',
            content=f'你的简历已保存，当前擅长科目：{resume.expected_subject or "未填写"}。',
        )

    def perform_update(self, serializer):
        resume = serializer.save()
        create_system_message(
            recipient=self.request.user,
            title='简历已更新',
            content='你的个人简历信息刚刚更新成功。',
        )

    @action(detail=False, methods=['post'])
    def verify_chsi(self, request):
        resume = Resume.objects.filter(user=request.user).first()
        if not resume:
            return Response({'detail': '请先完善个人简历后再进行学历认证。'}, status=status.HTTP_400_BAD_REQUEST)

        verification_code = (request.data.get('verification_code') or '').strip()
        result = verify_chsi_identity(
            real_name=request.user.nickname or request.user.username,
            school=resume.school,
            graduation_year=resume.graduation_year,
            verification_code=verification_code,
        )

        resume.chsi_verification_status = result['status']
        resume.chsi_verification_note = result['note']
        resume.chsi_last_verified_at = timezone.now()
        resume.chsi_payload = result['payload']
        resume.save(
            update_fields=[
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
            title='学历认证结果更新',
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
