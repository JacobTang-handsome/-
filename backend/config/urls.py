from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from .views import BasicHealthView, HealthCheckView


def _superuser_admin_permission(request):
    return request.user.is_active and request.user.is_superuser


admin.site.has_permission = _superuser_admin_permission
admin.site.site_header = '家教平台后台管理系统'
admin.site.site_title = '家教平台后台管理系统'
admin.site.index_title = '运营与审核中心'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('health', BasicHealthView.as_view(), name='health'),
    path('health/', BasicHealthView.as_view(), name='health-slash'),
    path('api/health/', HealthCheckView.as_view(), name='api-health'),
    path('api/', include('users.urls')),
    path('api/student-verification/', include('profiles.student_verification_urls')),
    path('api/notifications/', include('notifications.urls')),
    path('api/upload/', include('files.urls')),
    path('api/', include('wallet.urls')),
    path('api/v1/', include('locations.urls')),
    path('api/v1/', include('profiles.urls')),
    path('api/v1/', include('posts.urls')),
    path('api/v1/', include('interactions.urls')),
    path('api/v1/', include('transactions.urls')),
    path('api/v1/', include('payments.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
