from decimal import Decimal, ROUND_HALF_UP
from math import log2

from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, Q
from django.utils import timezone

from profiles.completion import ensure_user_profile
from profiles.models import Resume
from transactions.models import MatchOrder, OrderReport, VerifiedReview

from .models import CustomUser, TeacherScoreRefreshJob


ALPHA = Decimal('20')
BETA = Decimal('50')
GAMMA = Decimal('30')
R_BASE = Decimal('0.8')
AUTH_WEIGHT = Decimal('10')
RESPONSE_WEIGHT = Decimal('0')
PROFILE_WEIGHT_MAX = Decimal('5')
MAX_JOB_ATTEMPTS = 3

PROFILE_FIELDS = [
    'real_name',
    'location_text',
    'education',
    'school',
    'major',
    'expected_subject',
    'experience',
    'intro',
]


def _quantize(value, places='0.01'):
    return Decimal(value).quantize(Decimal(places), rounding=ROUND_HALF_UP)


def build_teacher_score_payload(user):
    if user.role != CustomUser.Role.TEACHER:
        return {
            'success_order_count': 0,
            'failed_order_count': 0,
            'rating_score_ratio': Decimal('0'),
            'auth_weight_score': Decimal('0'),
            'response_weight_score': Decimal('0'),
            'profile_weight_score': Decimal('0'),
            'total_score': Decimal('0'),
        }

    profile = ensure_user_profile(user)
    resume = Resume.objects.filter(user=user).first()

    success_order_count = MatchOrder.objects.filter(
        status=MatchOrder.Status.COMPLETED,
    ).filter(Q(publisher_user=user) | Q(candidate_user=user)).count()

    failed_refunded_count = MatchOrder.objects.filter(
        status=MatchOrder.Status.FAILED_REFUNDED,
        contact_unlocked_at__isnull=False,
    ).filter(Q(publisher_user=user) | Q(candidate_user=user)).count()

    confirmed_report_count = OrderReport.objects.filter(
        reported_user=user,
        status=OrderReport.Status.CONFIRMED,
    ).count()

    failed_order_count = failed_refunded_count + confirmed_report_count

    review_stats = VerifiedReview.objects.filter(reviewee=user, is_verified=True).aggregate(
        total=Count('id'),
        avg_score=Avg('score'),
        positive=Count('id', filter=Q(score__gte=4)),
    )
    total_reviews = int(review_stats['total'] or 0)
    positive_reviews = int(review_stats['positive'] or 0)
    rating_score_ratio = Decimal('0')
    if total_reviews:
        rating_score_ratio = Decimal(positive_reviews) / Decimal(total_reviews)

    completed_profile_fields = 0
    profile_values = {
        'real_name': profile.real_name,
        'location_text': profile.location_text,
        'education': getattr(resume, 'education', ''),
        'school': getattr(resume, 'school', ''),
        'major': getattr(resume, 'major', ''),
        'expected_subject': getattr(resume, 'expected_subject', ''),
        'experience': getattr(resume, 'experience', ''),
        'intro': getattr(resume, 'intro', ''),
    }
    for field in PROFILE_FIELDS:
        if profile_values.get(field):
            completed_profile_fields += 1

    info_ratio = Decimal(completed_profile_fields) / Decimal(len(PROFILE_FIELDS))
    info_weight = _quantize(PROFILE_WEIGHT_MAX * info_ratio)

    auth_weight = AUTH_WEIGHT if profile.is_chsi_verified else Decimal('0')
    response_weight = RESPONSE_WEIGHT
    profile_weight_score = _quantize(auth_weight + response_weight + info_weight)

    success_component = ALPHA * Decimal(str(log2(1 + success_order_count)))
    rating_component = BETA * (rating_score_ratio - R_BASE)
    fail_component = GAMMA * Decimal(failed_order_count)
    total_score = _quantize(success_component + rating_component - fail_component + profile_weight_score)

    return {
        'success_order_count': success_order_count,
        'failed_order_count': failed_order_count,
        'rating_score_ratio': _quantize(rating_score_ratio, '0.0001'),
        'auth_weight_score': _quantize(auth_weight),
        'response_weight_score': _quantize(response_weight),
        'profile_weight_score': profile_weight_score,
        'total_score': total_score,
    }


def refresh_teacher_score(user):
    payload = build_teacher_score_payload(user)
    update_fields = [
        'success_order_count',
        'failed_order_count',
        'rating_score_ratio',
        'auth_weight_score',
        'response_weight_score',
        'profile_weight_score',
        'total_score',
    ]
    for field, value in payload.items():
        setattr(user, field, value)
    user.save(update_fields=update_fields)
    return payload


def enqueue_teacher_score_refresh(user, trigger_reason='unknown'):
    if not user or user.role != CustomUser.Role.TEACHER:
        return None
    existing = TeacherScoreRefreshJob.objects.filter(
        teacher_user=user,
        status__in=[TeacherScoreRefreshJob.Status.PENDING, TeacherScoreRefreshJob.Status.PROCESSING],
    ).first()
    if existing:
        return existing
    try:
        return TeacherScoreRefreshJob.objects.create(teacher_user=user, trigger_reason=trigger_reason)
    except IntegrityError:
        return TeacherScoreRefreshJob.objects.filter(
            teacher_user=user,
            status__in=[TeacherScoreRefreshJob.Status.PENDING, TeacherScoreRefreshJob.Status.PROCESSING],
        ).first()


def enqueue_teacher_score_refresh_for_order(order, trigger_reason):
    jobs = []
    for user in [order.publisher_user, order.candidate_user]:
        if user.role == CustomUser.Role.TEACHER:
            job = enqueue_teacher_score_refresh(user, trigger_reason=trigger_reason)
            if job:
                jobs.append(job)
    return jobs


def process_pending_teacher_score_jobs(limit=50):
    processed = 0
    jobs = TeacherScoreRefreshJob.objects.select_related('teacher_user').filter(
        status=TeacherScoreRefreshJob.Status.PENDING,
    ).order_by('scheduled_at', 'id')[:limit]

    for job in jobs:
        with transaction.atomic():
            locked = TeacherScoreRefreshJob.objects.select_for_update().select_related('teacher_user').get(pk=job.pk)
            if locked.status != TeacherScoreRefreshJob.Status.PENDING:
                continue
            locked.status = TeacherScoreRefreshJob.Status.PROCESSING
            locked.started_at = timezone.now()
            locked.attempts = int(locked.attempts or 0) + 1
            locked.save(update_fields=['status', 'started_at', 'attempts'])

        try:
            refresh_teacher_score(locked.teacher_user)
        except Exception:
            with transaction.atomic():
                failed = TeacherScoreRefreshJob.objects.select_for_update().get(pk=locked.pk)
                failed.status = (
                    TeacherScoreRefreshJob.Status.FAILED
                    if failed.attempts >= MAX_JOB_ATTEMPTS
                    else TeacherScoreRefreshJob.Status.PENDING
                )
                failed.finished_at = timezone.now() if failed.status == TeacherScoreRefreshJob.Status.FAILED else None
                failed.save(update_fields=['status', 'finished_at'])
            continue

        with transaction.atomic():
            completed = TeacherScoreRefreshJob.objects.select_for_update().get(pk=locked.pk)
            completed.status = TeacherScoreRefreshJob.Status.COMPLETED
            completed.finished_at = timezone.now()
            completed.save(update_fields=['status', 'finished_at'])
        processed += 1

    return processed
