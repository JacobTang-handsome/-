from django.conf import settings
from django.core.cache import cache
from django.db import connections
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        database_ok = True
        cache_ok = True

        try:
            with connections["default"].cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception:
            database_ok = False

        try:
            cache.set("healthcheck", "ok", 5)
            cache_ok = cache.get("healthcheck") == "ok"
        except Exception:
            cache_ok = False

        overall_ok = database_ok and cache_ok
        return Response(
            {
                "status": "ok" if overall_ok else "degraded",
                "debug": settings.DEBUG,
                "environment": settings.DJANGO_ENV,
                "async_tasks_enabled": settings.ASYNC_TASKS_ENABLED,
                "celery_task_always_eager": settings.CELERY_TASK_ALWAYS_EAGER,
                "database": "ok" if database_ok else "error",
                "cache": "ok" if cache_ok else "error",
            },
            status=status.HTTP_200_OK if overall_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class BasicHealthView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"status": "ok"})
