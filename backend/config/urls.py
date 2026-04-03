from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('users.urls')),
    path('api/', include('wallet.urls')),
    # v1：新业务接口统一走版本号，方便后续演进
    path('api/v1/', include('tutors.urls')),
]

# 开发环境：提供媒体文件访问路由，方便小程序展示上传的学生证/头像等
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
