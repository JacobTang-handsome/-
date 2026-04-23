import hashlib

from django.conf import settings
from django.core.cache import cache
from django.db.models import BooleanField, CharField, Count, Exists, IntegerField, OuterRef, Subquery, Value
from django.db.models.functions import Coalesce


POST_LIST_CACHE_VERSION_KEY = 'posts:list:version'
POST_LIST_CACHE_VERSION_DEFAULT = 1


def annotate_post_queryset(queryset, *, viewer=None):
    from transactions.models import HireIntent, MatchOrder
    from transactions.services import ACTIVE_ORDER_STATUSES

    active_candidate_count = HireIntent.objects.filter(
        post=OuterRef('pk'),
        status__in=[
            HireIntent.Status.PENDING,
            HireIntent.Status.SELECTED,
            HireIntent.Status.FROZEN,
        ],
    ).values('post').annotate(total=Count('id')).values('total')[:1]

    queryset = queryset.annotate(
        active_candidate_count=Coalesce(
            Subquery(active_candidate_count, output_field=IntegerField()),
            Value(0),
        ),
        has_active_order=Exists(
            MatchOrder.objects.filter(
                post=OuterRef('pk'),
                status__in=ACTIVE_ORDER_STATUSES,
            )
        ),
    )

    if viewer and getattr(viewer, 'is_authenticated', False):
        viewer_intent_status = HireIntent.objects.filter(
            post=OuterRef('pk'),
            candidate_user=viewer,
        ).order_by('-created_at').values('status')[:1]
        return queryset.annotate(
            viewer_intent_status=Coalesce(
                Subquery(viewer_intent_status, output_field=CharField()),
                Value(''),
            )
        )

    return queryset.annotate(
        viewer_intent_status=Value('', output_field=CharField()),
    )


def get_post_list_cache_key(request):
    version = cache.get_or_set(POST_LIST_CACHE_VERSION_KEY, POST_LIST_CACHE_VERSION_DEFAULT, None)
    full_path = request.get_full_path()
    identity = 'anonymous'
    if getattr(request.user, 'is_authenticated', False):
        identity = f'{request.user.id}:{request.user.role}'
    digest = hashlib.sha256(f'{full_path}|{identity}|v{version}'.encode('utf-8')).hexdigest()
    return f'posts:list:{digest}'


def get_post_list_cache_ttl():
    return max(int(getattr(settings, 'POST_LIST_CACHE_TTL', 0) or 0), 0)


def bump_post_list_cache_version():
    try:
        cache.incr(POST_LIST_CACHE_VERSION_KEY)
    except ValueError:
        cache.set(POST_LIST_CACHE_VERSION_KEY, POST_LIST_CACHE_VERSION_DEFAULT + 1, None)
