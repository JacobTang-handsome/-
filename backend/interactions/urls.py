from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import FavoriteViewSet, UnlockRecordViewSet, UserMessageViewSet


router = DefaultRouter()
router.register(r'unlock-records', UnlockRecordViewSet, basename='unlock-records')
router.register(r'favorites', FavoriteViewSet, basename='favorites')
router.register(r'messages', UserMessageViewSet, basename='messages')

urlpatterns = [
    path('', include(router.urls)),
]

