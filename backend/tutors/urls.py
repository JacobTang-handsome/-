from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    FavoriteViewSet,
    PostViewSet,
    ResumeViewSet,
    UnlockRecordViewSet,
    UserMessageViewSet,
    UserProfileViewSet,
)


router = DefaultRouter()
router.register(r'user-profiles', UserProfileViewSet, basename='user-profiles')
router.register(r'posts', PostViewSet, basename='posts')
router.register(r'unlock-records', UnlockRecordViewSet, basename='unlock-records')
router.register(r'favorites', FavoriteViewSet, basename='favorites')
router.register(r'messages', UserMessageViewSet, basename='messages')
router.register(r'resumes', ResumeViewSet, basename='resumes')

urlpatterns = [
    path('', include(router.urls)),
]

