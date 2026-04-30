from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    HireIntentViewSet,
    MatchOrderViewSet,
    OrderComplaintViewSet,
    OrderReportViewSet,
    VerifiedReviewViewSet,
    WalletLedgerViewSet,
)


router = DefaultRouter()
router.register(r'hire-intents', HireIntentViewSet, basename='hire-intents')
router.register(r'match-orders', MatchOrderViewSet, basename='match-orders')
router.register(r'order-complaints', OrderComplaintViewSet, basename='order-complaints')
router.register(r'reviews', VerifiedReviewViewSet, basename='reviews')
router.register(r'reports', OrderReportViewSet, basename='reports')
router.register(r'wallet-ledgers', WalletLedgerViewSet, basename='wallet-ledgers')

urlpatterns = [
    path('', include(router.urls)),
]
