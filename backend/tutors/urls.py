from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import JobPostViewSet, TutorProfileViewSet


router = DefaultRouter()
router.register(r'tutor-profiles', TutorProfileViewSet, basename='tutor-profiles')
router.register(r'job-posts', JobPostViewSet, basename='job-posts')

urlpatterns = [
    path('', include(router.urls)),
]

