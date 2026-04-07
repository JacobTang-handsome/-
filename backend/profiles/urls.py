from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ResumeViewSet, UserProfileViewSet


router = DefaultRouter()
router.register(r'user-profiles', UserProfileViewSet, basename='user-profiles')
router.register(r'resumes', ResumeViewSet, basename='resumes')

urlpatterns = [
    path('', include(router.urls)),
]

