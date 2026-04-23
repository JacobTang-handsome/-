try:
    from .celery import app as celery_app
except ImportError:  # pragma: no cover - fallback for environments without Celery installed yet.
    celery_app = None

__all__ = ("celery_app",)
