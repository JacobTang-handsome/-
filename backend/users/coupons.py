from calendar import monthrange
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from interactions.services import create_system_message

from .models import InvitationBinding, UserCoupon


User = get_user_model()
COUPON_SCOPE_INFO_FEE = UserCoupon.Scope.INFO_FEE
COUPON_KIND_RATE_MAP = {
    UserCoupon.CouponKind.FREE: Decimal('0.00'),
    UserCoupon.CouponKind.HALF: Decimal('0.50'),
    UserCoupon.CouponKind.TWENTY_OFF: Decimal('0.80'),
}
COUPON_KIND_TITLE_MAP = {
    UserCoupon.CouponKind.FREE: '信息费全免券',
    UserCoupon.CouponKind.HALF: '信息费五折券',
    UserCoupon.CouponKind.TWENTY_OFF: '信息费八折券',
}
COUPON_KIND_LABEL_MAP = {
    UserCoupon.CouponKind.FREE: '全免券',
    UserCoupon.CouponKind.HALF: '五折券',
    UserCoupon.CouponKind.TWENTY_OFF: '八折券',
}


def add_months(value, months=3):
    current = timezone.localtime(value) if timezone.is_aware(value) else value
    month_index = current.month - 1 + months
    year = current.year + month_index // 12
    month = month_index % 12 + 1
    day = min(current.day, monthrange(year, month)[1])
    target = current.replace(year=year, month=month, day=day)
    if timezone.is_aware(value) and timezone.is_naive(target):
        return timezone.make_aware(target, timezone.get_current_timezone())
    return target


def expire_due_coupons(*, user=None):
    queryset = UserCoupon.objects.filter(
        status__in=[UserCoupon.Status.UNUSED, UserCoupon.Status.LOCKED],
        expires_at__lte=timezone.now(),
    )
    if user is not None:
        queryset = queryset.filter(user=user)
    return queryset.update(
        status=UserCoupon.Status.EXPIRED,
        locked_at=None,
        applied_order=None,
        applied_payment_order=None,
        updated_at=timezone.now(),
    )


def coupon_kind_label(coupon_kind):
    return COUPON_KIND_LABEL_MAP.get(coupon_kind, '优惠券')


def serialize_coupon(coupon, *, order_amount=None):
    original_amount = Decimal(str(order_amount if order_amount is not None else '0.00')).quantize(Decimal('0.01'))
    discount_amount = (original_amount * (Decimal('1.00') - coupon.discount_rate)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    payable_amount = (original_amount - discount_amount).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return {
        'id': coupon.id,
        'coupon_kind': coupon.coupon_kind,
        'coupon_kind_label': coupon_kind_label(coupon.coupon_kind),
        'title': coupon.title,
        'scope': coupon.scope,
        'status': coupon.status,
        'discount_rate': str(coupon.discount_rate),
        'discount_label': _discount_label(coupon),
        'issued_at': coupon.issued_at,
        'valid_from': coupon.valid_from,
        'expires_at': coupon.expires_at,
        'used_at': coupon.used_at,
        'grant_note': coupon.grant_note,
        'source_type': coupon.source_type,
        'applied_order': coupon.applied_order_id,
        'applied_payment_order': coupon.applied_payment_order_id,
        'original_amount': str(original_amount),
        'discount_amount': str(discount_amount),
        'payable_amount': str(payable_amount),
    }


def list_available_info_fee_coupons(*, user, order):
    expire_due_coupons(user=user)
    queryset = UserCoupon.objects.filter(
        user=user,
        scope=COUPON_SCOPE_INFO_FEE,
        status=UserCoupon.Status.UNUSED,
        valid_from__lte=timezone.now(),
        expires_at__gt=timezone.now(),
    ).filter(Q(applied_order__isnull=True) | Q(applied_order=order))
    return list(queryset.order_by('expires_at', 'issued_at', 'id'))


def recommend_coupon_for_order(*, user, order):
    coupons = list_available_info_fee_coupons(user=user, order=order)
    order_amount = Decimal(str(order.info_fee_amount or 0)).quantize(Decimal('0.01'))
    serialized = [serialize_coupon(coupon, order_amount=order_amount) for coupon in coupons]
    if not serialized:
        return {
            'original_amount': str(order_amount),
            'recommended_coupon_id': None,
            'recommended_payable_amount': str(order_amount),
            'coupons': [],
        }
    coupons_with_cost = sorted(
        serialized,
        key=lambda item: (
            Decimal(item['payable_amount']),
            _as_ts(item['expires_at']),
            _as_ts(item['issued_at']),
            item['id'],
        ),
    )
    recommended = coupons_with_cost[0]
    return {
        'original_amount': str(order_amount),
        'recommended_coupon_id': recommended['id'],
        'recommended_payable_amount': recommended['payable_amount'],
        'coupons': coupons_with_cost,
    }


def issue_coupon(
    *,
    user,
    coupon_kind,
    source_type,
    source_ref,
    grant_note='',
    related_inviter=None,
    related_invitee=None,
    related_order=None,
    months_valid=3,
    valid_days=None,
):
    if coupon_kind not in COUPON_KIND_RATE_MAP:
        raise ValueError('invalid coupon_kind')
    if not source_ref:
        raise ValueError('source_ref is required')

    now = timezone.now()
    coupon, created = UserCoupon.objects.get_or_create(
        user=user,
        source_type=source_type,
        source_ref=source_ref,
        defaults={
            'coupon_kind': coupon_kind,
            'title': COUPON_KIND_TITLE_MAP[coupon_kind],
            'discount_rate': COUPON_KIND_RATE_MAP[coupon_kind],
            'scope': COUPON_SCOPE_INFO_FEE,
            'status': UserCoupon.Status.UNUSED,
            'grant_note': grant_note or '',
            'valid_from': now,
            'expires_at': (now + timedelta(days=valid_days)) if valid_days else add_months(now, months_valid),
            'related_inviter': related_inviter,
            'related_invitee': related_invitee,
            'related_order': related_order,
        },
    )
    if created:
        create_system_message(
            recipient=user,
            title='收到新的优惠券',
            content=f'你获得了1张{coupon_kind_label(coupon_kind)}，可用于支付信息服务费。',
        )
    return coupon, created


@transaction.atomic
def issue_referral_bind_coupons(binding):
    if not binding:
        return []
    inviter = binding.inviter
    invitee = binding.invitee
    if not inviter or not invitee:
        return []
    if inviter.is_demo or invitee.is_demo or inviter.is_blacklisted or invitee.is_blacklisted:
        return []

    source_ref = f'binding:{binding.id}'
    issued = []
    inviter_coupon, inviter_created = issue_coupon(
        user=inviter,
        coupon_kind=UserCoupon.CouponKind.TWENTY_OFF,
        source_type=UserCoupon.SourceType.REFERRAL_BIND_INVITER_20OFF,
        source_ref=source_ref,
        grant_note='邀请新用户成功绑定邀请码',
        related_inviter=inviter,
        related_invitee=invitee,
    )
    if inviter_created:
        issued.append(inviter_coupon)
    invitee_coupon, invitee_created = issue_coupon(
        user=invitee,
        coupon_kind=UserCoupon.CouponKind.HALF,
        source_type=UserCoupon.SourceType.REFERRAL_BIND_INVITEE_50OFF,
        source_ref=source_ref,
        grant_note='通过邀请码完成注册绑定',
        related_inviter=inviter,
        related_invitee=invitee,
    )
    if invitee_created:
        issued.append(invitee_coupon)
    return issued


@transaction.atomic
def issue_referral_coupon_for_completed_order(order):
    binding = InvitationBinding.objects.select_related('inviter', 'invitee').filter(invitee=order.candidate_user).first()
    if not binding:
        return None
    inviter = binding.inviter
    invitee = binding.invitee
    if inviter.is_demo or invitee.is_demo or inviter.is_blacklisted or invitee.is_blacklisted:
        return None
    first_completed = (
        order.__class__.objects.filter(candidate_user=invitee, status=order.__class__.Status.COMPLETED)
        .order_by('completed_at', 'id')
        .values_list('id', flat=True)
        .first()
    )
    if first_completed != order.id:
        return None
    coupon, created = issue_coupon(
        user=inviter,
        coupon_kind=UserCoupon.CouponKind.HALF,
        source_type=UserCoupon.SourceType.REFERRAL_FIRST_ORDER_INVITER_50OFF,
        source_ref=f'first_order:{invitee.id}',
        grant_note='被邀请用户首单成交完成',
        related_inviter=inviter,
        related_invitee=invitee,
        related_order=order,
    )
    return coupon if created else None


@transaction.atomic
def issue_launch_first_100_free_coupon_for_new_user(*, user):
    if not user or user.is_demo or user.is_staff or user.is_superuser or user.is_blacklisted or not user.is_active:
        return None

    existing_coupon = UserCoupon.objects.filter(
        user=user,
        source_type=UserCoupon.SourceType.LAUNCH_FIRST_100_FREE,
    ).first()
    if existing_coupon:
        return existing_coupon

    granted_count = (
        UserCoupon.objects.select_for_update()
        .filter(source_type=UserCoupon.SourceType.LAUNCH_FIRST_100_FREE)
        .count()
    )
    if granted_count >= 100:
        return None

    coupon, created = issue_coupon(
        user=user,
        coupon_kind=UserCoupon.CouponKind.FREE,
        source_type=UserCoupon.SourceType.LAUNCH_FIRST_100_FREE,
        source_ref=f'launch_first100:{user.id}',
        grant_note='上线后前100新用户自动发放',
    )
    return coupon if created else None


@transaction.atomic
def grant_first_100_free_coupons(*, actor=None):
    expire_due_coupons()
    queryset = User.objects.filter(
        is_demo=False,
        is_staff=False,
        is_superuser=False,
        is_blacklisted=False,
        is_active=True,
    ).order_by('date_joined', 'id')[:100]
    granted = 0
    skipped = 0
    for user in queryset:
        _, created = issue_coupon(
            user=user,
            coupon_kind=UserCoupon.CouponKind.FREE,
            source_type=UserCoupon.SourceType.SYSTEM_FIRST_100_FREE,
            source_ref=f'first100:{user.id}',
            grant_note='历史前100真实用户补发',
        )
        if created:
            granted += 1
        else:
            skipped += 1
    return {'granted': granted, 'skipped': skipped, 'scanned': queryset.count(), 'actor_id': getattr(actor, 'id', None)}


@transaction.atomic
def lock_coupon_for_order(*, user, order, coupon_id=None, payment_order=None):
    expire_due_coupons(user=user)
    release_locked_coupon_for_order(user=user, order=order, keep_coupon_id=coupon_id)
    if not coupon_id:
        return None

    coupon = UserCoupon.objects.select_for_update().get(pk=coupon_id, user=user)
    if coupon.scope != COUPON_SCOPE_INFO_FEE:
        raise ValueError('该优惠券不可用于信息服务费')
    if coupon.status != UserCoupon.Status.UNUSED:
        raise ValueError('该优惠券当前不可用')
    if coupon.valid_from > timezone.now() or coupon.expires_at <= timezone.now():
        coupon.status = UserCoupon.Status.EXPIRED
        coupon.save(update_fields=['status', 'updated_at'])
        raise ValueError('该优惠券已过期')

    coupon.status = UserCoupon.Status.LOCKED
    coupon.locked_at = timezone.now()
    coupon.applied_order = order
    coupon.applied_payment_order = payment_order
    coupon.save(update_fields=['status', 'locked_at', 'applied_order', 'applied_payment_order', 'updated_at'])
    return coupon


@transaction.atomic
def bind_coupon_to_payment_order(*, coupon, payment_order):
    if not coupon:
        return None
    coupon = UserCoupon.objects.select_for_update().get(pk=coupon.pk)
    coupon.applied_payment_order = payment_order
    coupon.save(update_fields=['applied_payment_order', 'updated_at'])
    return coupon


@transaction.atomic
def release_locked_coupon_for_order(*, user, order, keep_coupon_id=None):
    queryset = UserCoupon.objects.select_for_update().filter(
        user=user,
        status=UserCoupon.Status.LOCKED,
        applied_order=order,
    )
    if keep_coupon_id:
        queryset = queryset.exclude(pk=keep_coupon_id)
    return queryset.update(
        status=UserCoupon.Status.UNUSED,
        locked_at=None,
        applied_order=None,
        applied_payment_order=None,
        updated_at=timezone.now(),
    )


@transaction.atomic
def consume_coupon_for_payment(*, payment_order):
    coupon = UserCoupon.objects.select_for_update().filter(applied_payment_order=payment_order).first()
    if not coupon:
        return None
    if coupon.status not in {UserCoupon.Status.LOCKED, UserCoupon.Status.UNUSED}:
        return coupon
    coupon.status = UserCoupon.Status.USED
    coupon.used_at = timezone.now()
    coupon.locked_at = None
    coupon.applied_order = payment_order.match_order
    coupon.save(update_fields=['status', 'used_at', 'locked_at', 'applied_order', 'updated_at'])
    return coupon


@transaction.atomic
def release_coupon_for_payment_order(*, payment_order):
    coupon = UserCoupon.objects.select_for_update().filter(applied_payment_order=payment_order).first()
    if not coupon:
        return None
    if coupon.status == UserCoupon.Status.USED:
        return coupon
    coupon.status = UserCoupon.Status.UNUSED
    coupon.locked_at = None
    coupon.applied_order = None
    coupon.applied_payment_order = None
    coupon.save(update_fields=['status', 'locked_at', 'applied_order', 'applied_payment_order', 'updated_at'])
    return coupon


def _discount_label(coupon):
    if coupon.coupon_kind == UserCoupon.CouponKind.FREE:
        return '全免'
    if coupon.coupon_kind == UserCoupon.CouponKind.HALF:
        return '五折'
    if coupon.coupon_kind == UserCoupon.CouponKind.TWENTY_OFF:
        return '八折'
    return '优惠券'


def _as_ts(value):
    if isinstance(value, datetime):
        return value.timestamp()
    return 0
