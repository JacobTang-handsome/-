from rest_framework import permissions, viewsets

from .models import Job_Post, Tutor_Profile
from .serializers import JobPostSerializer, TutorProfileSerializer


class TutorProfileViewSet(viewsets.ModelViewSet):
    """
    小程序端：每个用户只能看到/维护自己的 Tutor_Profile。
    """

    serializer_class = TutorProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Tutor_Profile.objects.filter(user=self.request.user).order_by('-updated_at')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class JobPostViewSet(viewsets.ModelViewSet):
    """
    小程序端：默认只返回未删除且“发布中”的 Job_Post。
    创建/查看/列表均使用 JWT 身份（无 Cookie）。
    """

    serializer_class = JobPostSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Job_Post.objects.filter(is_deleted=False).select_related('publisher')

        # 可选：前端通过 query 过滤状态（比如仅查看发布中、草稿等）
        status = self.request.query_params.get('status')
        if status:
            qs = qs.filter(status=status)
        else:
            qs = qs.filter(status=Job_Post.JobStatus.PUBLISHED)

        return qs

    def perform_create(self, serializer):
        serializer.save(publisher=self.request.user)

    def destroy(self, request, *args, **kwargs):
        """
        软删除：把 is_deleted 置为 True，而不是物理删除。
        """
        instance = self.get_object()
        instance.is_deleted = True
        # 顺便把状态改成 closed，方便后端筛选
        instance.status = Job_Post.JobStatus.CLOSED
        instance.save(update_fields=['is_deleted', 'status', 'updated_at'])
        return None

