from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import PublicProfileDetailView, ResumeViewSet, UserProfileViewSet


router = DefaultRouter()
router.register(r'user-profiles', UserProfileViewSet, basename='user-profiles')
router.register(r'resumes', ResumeViewSet, basename='resumes')

urlpatterns = [
    path('public-profiles/<int:user_id>/', PublicProfileDetailView.as_view(), name='public-profile-detail'),
    path('', include(router.urls)),
]
