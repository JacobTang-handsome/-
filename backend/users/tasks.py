from celery import shared_task
from django.contrib.auth import get_user_model

from transactions.services import recompute_user_metrics
from users.ranking import process_pending_teacher_score_jobs


User = get_user_model()


@shared_task(name='users.recompute_user_metrics')
def recompute_user_metrics_task(*, user_id):
    user = User.objects.get(pk=user_id)
    recompute_user_metrics(user)


@shared_task(name='users.process_teacher_score_jobs')
def process_teacher_score_jobs_task(*, limit=50):
    return process_pending_teacher_score_jobs(limit=limit)
