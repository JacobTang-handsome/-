import hashlib
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.db.models import Avg, Q
from django.core.cache import cache
from django.utils import timezone

from django.conf import settings
from rest_framework.exceptions import ValidationError

from interactions.services import create_system_message, create_user_message
from posts.query import bump_post_list_cache_version
from users.platform import get_platform_settings
from users.ranking import enqueue_teacher_score_refresh_for_order
from users.models import CustomUser, InvitationBinding, ReferralProfile
from wallet.models import Wallet

from .decision_dispatch import dispatch_report_decision_notices
from .models import ContactUnlock, HireIntent, MatchOrder, OrderReport, OrderStatusLog, ReferralReward, RiskEvent, VerifiedReview, WalletLedger


COOLING_OFF_DAYS = 2
TEACHER_FREEZE_THRESHOLD = 2
TEACHER_FREEZE_DAYS = 7
REFERRAL_REWARD_RATE = Decimal(str(getattr(settings, 'REFERRAL_DEFAULT_COMMISSION_RATE', '0.20')))
REFERRAL_REWARD_HOLD_DAYS = int(getattr(settings, 'REFERRAL_REWARD_HOLD_DAYS', 3))
NEW_USER_ACTION_LIMIT = 2
NEW_USER_DAYS = 7
HIGH_UNLOCK_FEE_AMOUNT = Decimal('500.00')
RAPID_CONFIRM_WINDOW = timedelta(minutes=10)
PAYMENT_TIMEOUT_HOURS = 48
TASK_LOCK_TTL_SECONDS = 120
NOTIFY_DEDUP_TTL_SECONDS = 7 * 24 * 3600

ACTIVE_ORDER_STATUSES = {
    MatchOrder.Status.VIEWER_CONFIRM_PENDING,
    MatchOrder.Status.PAYMENT_PENDING,
    MatchOrder.Status.PUBLISHER_DEPOSIT_PAID,
    MatchOrder.Status.VIEWER_DEPOSIT_PAID,
    MatchOrder.Status.DEPOSITS_PAID,
    MatchOrder.Status.INFO_FEE_PENDING,
    MatchOrder.Status.INFO_FEE_PAID,
    MatchOrder.Status.CONTACT_RELEASED,
    MatchOrder.Status.PROTECTION_ACTIVE,
    MatchOrder.Status.COMPLAINT_OPENED,
    MatchOrder.Status.COMPLAINT_UNDER_REVIEW,
    MatchOrder.Status.COMPLAINT_EXTENDED,
    MatchOrder.Status.AWAITING_PUBLISHER_DEPOSIT,
    MatchOrder.Status.AWAITING_CANDIDATE_DEPOSIT,
    MatchOrder.Status.NEGOTIATING,
    MatchOrder.Status.PENDING_SUCCESS_CONFIRMATION,
    MatchOrder.Status.PENDING_FAIL_CONFIRMATION,
    MatchOrder.Status.COOLING_OFF,
    MatchOrder.Status.REPORTED,
}


def transition_order_status(*, order, to_status, actor_user=None, actor_type=OrderStatusLog.ActorType.SYSTEM, reason='', metadata=None):
    from_status = order.status or ''
    if from_status == to_status:
        return order
    order.status = to_status
    order.save(update_fields=['status', 'updated_at'])
    OrderStatusLog.objects.create(
        order=order,
        from_status=from_status,
        to_status=to_status,
        actor_user=actor_user,
        actor_type=actor_type,
        reason=reason,
        metadata=metadata or {},
    )
    return order


def schedule_user_metrics_refresh(*user_ids):
    unique_user_ids = [user_id for user_id in dict.fromkeys(user_ids) if user_id]
    if not unique_user_ids:
        return

    if settings.ASYNC_TASKS_ENABLED:
        from users.tasks import recompute_user_metrics_task

        for user_id in unique_user_ids:
            transaction.on_commit(lambda user_id=user_id: recompute_user_metrics_task.delay(user_id=user_id))
        return

    for user_id in unique_user_ids:
        user = CustomUser.objects.get(pk=user_id)
        recompute_user_metrics(user)


def refresh_teacher_freeze_state(user):
    platform_settings = get_platform_settings()
    if not platform_settings.enable_teacher_freeze_rule:
        return False
    if user.role != CustomUser.Role.TEACHER:
        return False
    if user.teacher_freeze_until and user.teacher_freeze_until <= timezone.now():
        user.teacher_freeze_until = None
        user.teacher_freeze_reason = ''
        user.save(update_fields=['teacher_freeze_until', 'teacher_freeze_reason'])
        return False
    return bool(user.teacher_freeze_until)


def is_teacher_temporarily_frozen(user):
    platform_settings = get_platform_settings()
    if not platform_settings.enable_teacher_freeze_rule:
        return False
    if user.role != CustomUser.Role.TEACHER:
        return False
    return refresh_teacher_freeze_state(user)


def _teacher_users_for_order(order):
    teachers = []
    if order.publisher_user.role == CustomUser.Role.TEACHER:
        teachers.append(order.publisher_user)
    if (
        order.candidate_user.role == CustomUser.Role.TEACHER
        and order.candidate_user_id != order.publisher_user_id
    ):
        teachers.append(order.candidate_user)
    return teachers


def record_teacher_failure(*, user, order):
    platform_settings = get_platform_settings()
    if not platform_settings.enable_teacher_freeze_rule:
        return
    if user.role != CustomUser.Role.TEACHER:
        return
    if not order.contact_unlocked_at or order.status != MatchOrder.Status.FAILED_REFUNDED or order.fraud_confirmed:
        return

    refresh_teacher_freeze_state(user)
    user.teacher_failure_streak = int(user.teacher_failure_streak or 0) + 1

    update_fields = ['teacher_failure_streak']
    if user.teacher_failure_streak >= TEACHER_FREEZE_THRESHOLD:
        freeze_until = timezone.now() + timedelta(days=TEACHER_FREEZE_DAYS)
        user.teacher_freeze_until = freeze_until
        user.teacher_freeze_reason = 'Account frozen for 7 days after two consecutive unlocked order failures.'
        update_fields.extend(['teacher_freeze_until', 'teacher_freeze_reason'])
    user.save(update_fields=update_fields)

    if user.teacher_failure_streak >= TEACHER_FREEZE_THRESHOLD:
        create_system_message(
            recipient=user,
            title='璐﹀彿宸茶繘鍏ュ喕缁撴湡',
            content=(
                f'浣犲凡杩炵画 {user.teacher_failure_streak} 娆″湪瑙ｉ攣鑱旂郴鏂瑰紡鍚庡崗鍟嗗け璐ワ紝'
                f'账号冻结至 {user.teacher_freeze_until.strftime("%Y-%m-%d %H:%M")}。完成真实订单后会清除失败记录。'
            ),
        )


def record_teacher_success(*, user):
    platform_settings = get_platform_settings()
    if not platform_settings.enable_teacher_freeze_rule:
        return
    if user.role != CustomUser.Role.TEACHER:
        return
    was_frozen = is_teacher_temporarily_frozen(user)
    had_streak = int(user.teacher_failure_streak or 0) > 0
    if not was_frozen and not had_streak and not user.teacher_freeze_reason:
        return

    user.teacher_failure_streak = 0
    user.teacher_freeze_until = None
    user.teacher_freeze_reason = ''
    user.save(update_fields=['teacher_failure_streak', 'teacher_freeze_until', 'teacher_freeze_reason'])

    if was_frozen or had_streak:
        create_system_message(
            recipient=user,
            title='冻结记录已清除',
            content='你已完成真实订单，失败记录和冻结状态已清除。',
        )


def touch_user_activity(user):
    user.recent_active_at = timezone.now()
    user.save(update_fields=['recent_active_at'])


def get_success_rate(user):
    completed_count = int(user.completed_order_count or 0)
    fail_count = int(user.cancel_or_fail_count or 0)
    ended = completed_count + fail_count
    if ended == 0:
        return Decimal('0')
    return round((Decimal(completed_count) / Decimal(ended)) * Decimal('100'), 2)


def recompute_user_metrics(user):
    completed_count = MatchOrder.objects.filter(
        status=MatchOrder.Status.COMPLETED,
    ).filter(Q(publisher_user=user) | Q(candidate_user=user)).count()

    failed_refunded_count = MatchOrder.objects.filter(
        status=MatchOrder.Status.FAILED_REFUNDED,
    ).filter(Q(publisher_user=user) | Q(candidate_user=user)).count()

    report_confirmed_count = OrderReport.objects.filter(
        reported_user=user,
        status=OrderReport.Status.CONFIRMED,
    ).count()

    fail_count = failed_refunded_count + report_confirmed_count
    success_rate = Decimal('0')
    if completed_count + fail_count:
        success_rate = (Decimal(completed_count) / Decimal(completed_count + fail_count)) * Decimal('100')

    reviews = VerifiedReview.objects.filter(reviewee=user, is_verified=True)
    review_count = reviews.count()
    avg_score = reviews.aggregate(avg=Avg('score'))['avg'] or Decimal('0')
    positive_count = reviews.filter(score__gte=4).count()
    positive_rate = Decimal('0')
    if review_count:
        positive_rate = (Decimal(positive_count) / Decimal(review_count)) * Decimal('100')

    exposure_score = (
        Decimal(completed_count) * Decimal('10')
        + Decimal(str(avg_score)) * Decimal('5')
        + positive_rate * Decimal('0.4')
        + success_rate * Decimal('0.2')
        - Decimal(report_confirmed_count) * Decimal('20')
        - Decimal(failed_refunded_count) * Decimal('2')
    )

    user.completed_order_count = completed_count
    user.verified_review_count = review_count
    user.verified_review_avg_score = round(Decimal(str(avg_score)), 2)
    user.positive_review_rate = round(positive_rate, 2)
    user.report_confirmed_count = report_confirmed_count
    user.cancel_or_fail_count = fail_count
    user.exposure_score = round(exposure_score, 2)
    user.recent_active_at = timezone.now()
    user.save(
        update_fields=[
            'completed_order_count',
            'verified_review_count',
            'verified_review_avg_score',
            'positive_review_rate',
            'report_confirmed_count',
            'cancel_or_fail_count',
            'exposure_score',
            'recent_active_at',
        ]
    )


def create_wallet_ledger(*, user=None, order=None, entry_type, amount, description='', metadata=None):
    return WalletLedger.objects.create(
        user=user,
        order=order,
        entry_type=entry_type,
        amount=Decimal(str(amount)),
        description=description,
        metadata=metadata or {},
    )


def _hash_risk_value(value):
    value = str(value or '').strip()
    if not value:
        return ''
    return hashlib.sha256(f'{settings.SECRET_KEY}:risk:{value}'.encode('utf-8')).hexdigest()


def extract_risk_metadata_from_request(request):
    if request is None:
        return {}
    forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR', '')
    remote_addr = request.META.get('REMOTE_ADDR', '')
    ip = (forwarded_for.split(',', 1)[0].strip() if forwarded_for else remote_addr).strip()
    device_id = request.headers.get('X-Device-Id') or ''
    if not device_id and hasattr(request, 'data'):
        device_id = request.data.get('device_id', '')
    return {
        'ip_hash': _hash_risk_value(ip),
        'device_hash': _hash_risk_value(device_id),
        'user_agent': (request.META.get('HTTP_USER_AGENT', '') or '')[:255],
    }


def record_risk_event(*, user=None, order=None, event_type, request=None, metadata=None):
    risk_metadata = extract_risk_metadata_from_request(request)
    return RiskEvent.objects.create(
        user=user,
        order=order,
        event_type=event_type,
        ip_hash=risk_metadata.get('ip_hash', ''),
        device_hash=risk_metadata.get('device_hash', ''),
        user_agent=risk_metadata.get('user_agent', ''),
        metadata=metadata or {},
    )


def assert_daily_action_limit(*, user, event_type, limit=NEW_USER_ACTION_LIMIT, count_queryset=None, detail=None):
    if not user or not user.date_joined:
        return
    if timezone.now() - user.date_joined > timedelta(days=NEW_USER_DAYS):
        return
    since = timezone.now() - timedelta(days=1)
    if count_queryset is None:
        count = RiskEvent.objects.filter(user=user, event_type=event_type, created_at__gte=since).count()
    else:
        count = count_queryset.filter(created_at__gte=since).count()
    if count >= limit:
        raise ValidationError({'detail': detail or 'New users can only perform this action twice per day.'})


def _add_risk(flags, flag, score):
    flags[flag] = max(flags.get(flag, 0), score)


def _order_amount_yuan(order, fen_attr, yuan_attr):
    fen_value = getattr(order, fen_attr, None)
    if fen_value is not None:
        return (Decimal(str(fen_value)) / Decimal('100')).quantize(Decimal('0.01'))
    return Decimal(getattr(order, yuan_attr, 0) or 0).quantize(Decimal('0.01'))


def _users_share_recent_signal(first_user_id, second_user_id, field_name):
    since = timezone.now() - timedelta(days=30)
    values = set(
        RiskEvent.objects.filter(user_id=first_user_id, created_at__gte=since)
        .exclude(**{field_name: ''})
        .values_list(field_name, flat=True)
    )
    if not values:
        return False
    return RiskEvent.objects.filter(
        user_id=second_user_id,
        created_at__gte=since,
        **{f'{field_name}__in': values},
    ).exists()


def evaluate_order_risk(order, event='order_update'):
    order = MatchOrder.objects.select_related('publisher_user', 'candidate_user', 'post').get(pk=order.pk)
    flags = {}

    if order.publisher_user.is_blacklisted or order.candidate_user.is_blacklisted:
        _add_risk(flags, 'blacklisted_user_involved', 90)
    if order.publisher_user.is_demo or order.candidate_user.is_demo:
        _add_risk(flags, 'demo_user_involved', 80)
    if order.publisher_user.manual_review_required or order.candidate_user.manual_review_required:
        _add_risk(flags, 'user_manual_review_required', 60)
    if order.publisher_user.referred_by_id and order.publisher_user.referred_by_id == order.candidate_user.referred_by_id:
        _add_risk(flags, 'suspicious_same_inviter', 35)
    if order.publisher_user.referred_by_id == order.candidate_user_id or order.candidate_user.referred_by_id == order.publisher_user_id:
        _add_risk(flags, 'suspicious_direct_invite_chain', 45)
    if order.publisher_user.phone and order.publisher_user.phone == order.candidate_user.phone:
        _add_risk(flags, 'suspicious_same_phone', 90)
    if _users_share_recent_signal(order.publisher_user_id, order.candidate_user_id, 'ip_hash'):
        _add_risk(flags, 'suspicious_same_ip', 35)
    if _users_share_recent_signal(order.publisher_user_id, order.candidate_user_id, 'device_hash'):
        _add_risk(flags, 'suspicious_same_device', 60)

    amount = _order_amount_yuan(order, 'candidate_deposit_amount_fen', 'candidate_deposit_amount')
    if amount <= 0:
        amount = _order_amount_yuan(order, 'publisher_deposit_amount_fen', 'publisher_deposit_amount')
    if amount >= HIGH_UNLOCK_FEE_AMOUNT:
        _add_risk(flags, 'high_unlock_fee', 20)
    if order.publisher_success_confirmed_at and order.candidate_success_confirmed_at and order.contact_unlocked_at:
        last_confirmed_at = max(order.publisher_success_confirmed_at, order.candidate_success_confirmed_at)
        if last_confirmed_at - order.contact_unlocked_at <= RAPID_CONFIRM_WINDOW:
            _add_risk(flags, 'suspicious_rapid_success_confirmation', 35)
    if int(order.publisher_user.report_confirmed_count or 0) or int(order.candidate_user.report_confirmed_count or 0):
        _add_risk(flags, 'user_has_confirmed_reports', 25)
    if int(order.publisher_user.cancel_or_fail_count or 0) >= 2 or int(order.candidate_user.cancel_or_fail_count or 0) >= 2:
        _add_risk(flags, 'frequent_failed_orders', 20)

    risk_score = sum(flags.values())
    risk_level = 'high' if risk_score >= 80 else 'medium' if risk_score >= 40 else 'normal'
    order.risk_score = risk_score
    order.risk_flags = sorted(flags.keys())
    order.risk_level = risk_level
    order.manual_review_required = risk_score >= 60
    order.save(update_fields=['risk_score', 'risk_flags', 'risk_level', 'manual_review_required', 'updated_at'])
    return order


def issue_referral_reward_for_order(order):
    invitee = order.candidate_user
    binding = InvitationBinding.objects.select_related('inviter', 'inviter__referral_profile').filter(invitee=invitee).first()
    inviter = binding.inviter if binding else invitee.referred_by
    if not inviter:
        return None
    if order.fraud_confirmed or invitee.is_demo or inviter.is_demo or invitee.is_blacklisted or inviter.is_blacklisted:
        return None
    if inviter.id == invitee.id:
        return None
    if getattr(settings, 'REFERRAL_FIRST_ORDER_ONLY', True) and ReferralReward.objects.filter(invitee=invitee).exists():
        return None
    if ReferralReward.objects.filter(order=order).exists():
        return None
    profile = ReferralProfile.objects.filter(user=inviter).first()
    if profile and not profile.is_referral_enabled:
        return None

    info_fee_amount = _order_amount_yuan(order, 'info_fee_amount_fen', 'info_fee_amount')
    if info_fee_amount <= 0:
        return None
    commission_rate = Decimal(profile.commission_rate if profile else REFERRAL_REWARD_RATE).quantize(Decimal('0.0001'))
    if commission_rate <= 0:
        return None
    reward_amount = (info_fee_amount * commission_rate).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    if reward_amount <= 0:
        return None

    now = timezone.now()
    reward = ReferralReward.objects.create(
        inviter=inviter,
        invitee=invitee,
        order=order,
        info_fee_amount=info_fee_amount,
        reward_base_amount=info_fee_amount,
        reward_rate=commission_rate,
        commission_rate=commission_rate,
        reward_amount=reward_amount,
        status=ReferralReward.Status.FROZEN,
        available_at=now + timedelta(days=REFERRAL_REWARD_HOLD_DAYS),
        reason='order_completed_waiting_hold_period',
        risk_flags=list(order.risk_flags or []),
    )
    record_risk_event(
        user=inviter,
        order=order,
        event_type=RiskEvent.EventType.REFERRAL_REWARD_CREATED,
        metadata={'reward_id': reward.id, 'available_at': reward.available_at.isoformat()},
    )
    create_system_message(
        recipient=inviter,
        title='邀请奖励待审核',
        content=f'你的邀请奖励 {reward_amount} 元正在等待审核。',
    )
    return reward


def cancel_pending_referral_rewards_for_order(order, reason='order_risk'):
    rewards = ReferralReward.objects.select_for_update().filter(
        order=order,
        status__in=[ReferralReward.Status.PENDING, ReferralReward.Status.FROZEN],
    )
    now = timezone.now()
    count = 0
    for reward in rewards:
        flags = list(reward.risk_flags or [])
        if reason not in flags:
            flags.append(reason)
        reward.status = ReferralReward.Status.CANCELLED
        reward.cancelled_at = now
        reward.risk_flags = flags
        reward.reason = reason
        reward.save(update_fields=['status', 'cancelled_at', 'risk_flags', 'reason', 'updated_at'])
        record_risk_event(
            user=reward.inviter,
            order=order,
            event_type=RiskEvent.EventType.REFERRAL_REWARD_CANCELLED,
            metadata={'reward_id': reward.id, 'reason': reason},
        )
        count += 1
    return count


def release_pending_referral_reward(reward):
    reward = ReferralReward.objects.select_for_update().select_related('inviter', 'invitee', 'order').get(pk=reward.pk)
    if reward.status not in {ReferralReward.Status.PENDING, ReferralReward.Status.FROZEN}:
        return False
    if reward.available_at and reward.available_at > timezone.now():
        return False
    if (
        reward.order.fraud_confirmed
        or reward.order.manual_review_required
        or reward.inviter.is_blacklisted
        or reward.invitee.is_blacklisted
        or reward.inviter.manual_review_required
        or reward.invitee.manual_review_required
    ):
        reward.status = ReferralReward.Status.CANCELLED
        reward.cancelled_at = timezone.now()
        reward.reason = 'release_blocked_by_risk'
        reward.risk_flags = sorted(set(list(reward.risk_flags or []) + ['release_blocked_by_risk']))
        reward.save(update_fields=['status', 'cancelled_at', 'reason', 'risk_flags', 'updated_at'])
        record_risk_event(
            user=reward.inviter,
            order=reward.order,
            event_type=RiskEvent.EventType.REFERRAL_REWARD_CANCELLED,
            metadata={'reward_id': reward.id, 'reason': 'release_blocked_by_risk'},
        )
        return False

    inviter_wallet, _ = Wallet.objects.select_for_update().get_or_create(user=reward.inviter)
    inviter_wallet.balance += reward.reward_amount
    inviter_wallet.save(update_fields=['balance', 'updated_at'])
    reward.status = ReferralReward.Status.AVAILABLE
    reward.issued_at = timezone.now()
    reward.settled_at = reward.issued_at
    reward.reason = 'hold_period_released'
    reward.save(update_fields=['status', 'issued_at', 'settled_at', 'reason', 'updated_at'])
    create_wallet_ledger(
        user=reward.inviter,
        order=reward.order,
        entry_type=WalletLedger.EntryType.REFERRAL_REWARD,
        amount=reward.reward_amount,
        description='Referral reward released after the review period.',
        metadata={
            'invitee_id': reward.invitee_id,
            'commission_rate': str(reward.commission_rate or reward.reward_rate),
            'reward_base_amount': str(reward.reward_base_amount or reward.info_fee_amount),
        },
    )
    record_risk_event(
        user=reward.inviter,
        order=reward.order,
        event_type=RiskEvent.EventType.REFERRAL_REWARD_RELEASED,
        metadata={'reward_id': reward.id},
    )
    create_system_message(
        recipient=reward.inviter,
        title='閭€璇峰鍔卞凡鍒拌处',
        content=f'邀请奖励 {reward.reward_amount} 元已到账。',
    )
    return True


def release_pending_referral_rewards(now=None):
    now = now or timezone.now()
    queryset = ReferralReward.objects.filter(
        status__in=[ReferralReward.Status.PENDING, ReferralReward.Status.FROZEN],
        available_at__lte=now,
    )
    released = 0
    cancelled = 0
    for reward in queryset.select_related('inviter', 'invitee', 'order'):
        with transaction.atomic():
            if release_pending_referral_reward(reward):
                released += 1
            else:
                locked = ReferralReward.objects.get(pk=reward.pk)
                if locked.status == ReferralReward.Status.CANCELLED:
                    cancelled += 1
    return {'released': released, 'cancelled': cancelled}


def get_order_side(order, user):
    if user.id == order.publisher_user_id:
        return 'publisher'
    if user.id == order.candidate_user_id:
        return 'candidate'
    raise ValueError('Only order participants can perform this action.')


def _deposit_amount_for_side(order, side):
    if side == 'publisher':
        return _order_amount_yuan(order, 'publisher_deposit_amount_fen', 'publisher_deposit_amount')
    return _order_amount_yuan(order, 'candidate_deposit_amount_fen', 'candidate_deposit_amount')


def _refund_entry_type(side):
    if side == 'publisher':
        return WalletLedger.EntryType.PUBLISHER_DEPOSIT_REFUND
    return WalletLedger.EntryType.CANDIDATE_DEPOSIT_REFUND


def _restore_frozen_intents(order):
    HireIntent.objects.filter(
        post=order.post,
        status=HireIntent.Status.FROZEN,
    ).exclude(id=order.intent_id).update(status=HireIntent.Status.PENDING)
    bump_post_list_cache_version()


def _close_other_intents_after_success(order):
    HireIntent.objects.filter(
        post=order.post,
        status__in=[HireIntent.Status.PENDING, HireIntent.Status.FROZEN],
    ).exclude(id=order.intent_id).update(status=HireIntent.Status.CLOSED_DUE_TO_OTHER_SUCCESS)
    bump_post_list_cache_version()


def _finalize_failed_order_locked(order):
    if order.failure_finalized_at:
        return order

    from payments.models import PaymentOrder
    from payments.services import create_deposit_refund

    now = timezone.now()

    if order.publisher_deposit_paid_at:
        create_deposit_refund(
            order=order,
            pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT,
            reason='order_failed',
        )
    if order.candidate_deposit_paid_at:
        create_deposit_refund(
            order=order,
            pay_type=PaymentOrder.PayType.CANDIDATE_DEPOSIT,
            reason='order_failed',
        )

    order.failure_finalized_at = now
    order.report_window_open = False
    order.save(update_fields=['failure_finalized_at', 'report_window_open', 'updated_at'])
    transition_order_status(
        order=order,
        to_status=MatchOrder.Status.FAILED_REFUNDED,
        actor_type=OrderStatusLog.ActorType.SYSTEM,
        reason='finalize_failed_order',
    )

    _restore_frozen_intents(order)
    bump_post_list_cache_version()

    for teacher in _teacher_users_for_order(order):
        record_teacher_failure(user=teacher, order=order)

    create_system_message(
        recipient=order.publisher_user,
        title='璁㈠崟鍗忓晢澶辫触',
        content='系统已提交微信原路退款申请，实际退款进度以退款记录为准，本次订单会计入失败记录。',
    )
    create_system_message(
        recipient=order.candidate_user,
        title='璁㈠崟鍗忓晢澶辫触',
        content='系统已提交微信原路退款申请，实际退款进度以退款记录为准，本次订单会计入失败记录。',
    )
    schedule_user_metrics_refresh(order.publisher_user_id, order.candidate_user_id)
    enqueue_teacher_score_refresh_for_order(order, 'failed_refunded')
    return order

def finalize_expired_orders(queryset=None):
    base_queryset = queryset or MatchOrder.objects.all()
    stale_orders = base_queryset.select_related('publisher_user', 'candidate_user', 'post').filter(
        status__in=[MatchOrder.Status.PENDING_FAIL_CONFIRMATION, MatchOrder.Status.COOLING_OFF],
        report_window_open=True,
        failure_finalized_at__isnull=True,
        cooling_off_until__lte=timezone.now(),
    )
    for order in stale_orders:
        with transaction.atomic():
            locked = MatchOrder.objects.select_for_update().get(pk=order.pk)
            if locked.failure_finalized_at or locked.status not in {
                MatchOrder.Status.PENDING_FAIL_CONFIRMATION,
                MatchOrder.Status.COOLING_OFF,
            }:
                continue
            _finalize_failed_order_locked(locked)


def finalize_expired_orders_for_user(user):
    finalize_expired_orders(
        MatchOrder.objects.filter(Q(publisher_user=user) | Q(candidate_user=user))
    )


def _acquire_task_lock(lock_key, ttl_seconds=TASK_LOCK_TTL_SECONDS):
    return cache.add(lock_key, timezone.now().isoformat(), timeout=ttl_seconds)


def _release_task_lock(lock_key):
    cache.delete(lock_key)


def _notify_order_participants(order, *, title, publisher_content, candidate_content=None):
    candidate_content = candidate_content or publisher_content
    publisher_key = f'notify:order:{order.id}:user:{order.publisher_user_id}:{title}:{publisher_content}'
    candidate_key = f'notify:order:{order.id}:user:{order.candidate_user_id}:{title}:{candidate_content}'
    if cache.add(publisher_key, '1', timeout=NOTIFY_DEDUP_TTL_SECONDS):
        create_system_message(recipient=order.publisher_user, title=title, content=publisher_content)
    if cache.add(candidate_key, '1', timeout=NOTIFY_DEDUP_TTL_SECONDS):
        create_system_message(recipient=order.candidate_user, title=title, content=candidate_content)


def _mark_order_refund_state_locked(order, reason, mutate_status=True):
    from payments.models import PaymentOrder, RefundOrder
    from payments.services import create_deposit_refund

    created_any = False
    refundable_types = (
        PaymentOrder.PayType.PUBLISHER_DEPOSIT,
        PaymentOrder.PayType.CANDIDATE_DEPOSIT,
    )
    for pay_type in refundable_types:
        refund = create_deposit_refund(
            order=order,
            pay_type=pay_type,
            reason=reason,
        )
        if refund is not None:
            created_any = True

    non_failed_refunds = RefundOrder.objects.filter(
        payment_order__match_order=order,
    ).exclude(status=RefundOrder.Status.FAILED)
    has_pending_refund = non_failed_refunds.exclude(status=RefundOrder.Status.SUCCESS).exists()
    has_success_refund = non_failed_refunds.filter(status=RefundOrder.Status.SUCCESS).exists()

    if mutate_status and has_pending_refund:
        transition_order_status(
            order=order,
            to_status=MatchOrder.Status.REFUNDING,
            actor_type=OrderStatusLog.ActorType.SYSTEM,
            reason=f'{reason}_refund_processing',
        )
        return

    if mutate_status and (has_success_refund or created_any):
        transition_order_status(
            order=order,
            to_status=MatchOrder.Status.REFUNDED,
            actor_type=OrderStatusLog.ActorType.SYSTEM,
            reason=f'{reason}_refund_done',
        )


def process_payment_timeout_orders(now=None):
    lock_key = 'task_lock:transactions:process_payment_timeout_orders'
    if not _acquire_task_lock(lock_key):
        return {'processed': 0, 'skipped_locked': True}

    now = now or timezone.now()
    processed = 0
    payment_wait_statuses = {
        MatchOrder.Status.AWAITING_PUBLISHER_DEPOSIT,
        MatchOrder.Status.AWAITING_CANDIDATE_DEPOSIT,
        MatchOrder.Status.DEPOSITS_PAID,
        MatchOrder.Status.INFO_FEE_PENDING,
    }
    try:
        queryset = MatchOrder.objects.filter(
            status__in=payment_wait_statuses,
            payment_deadline_at__isnull=False,
            payment_deadline_at__lte=now,
            contact_unlocked_at__isnull=True,
            has_complaint=False,
        ).only(
            'id',
            'status',
            'payment_deadline_at',
            'publisher_deposit_paid_at',
            'candidate_deposit_paid_at',
            'cancelled_at',
            'cancel_reason',
        )

        for row in queryset.iterator():
            with transaction.atomic():
                order = MatchOrder.objects.select_for_update().get(pk=row.pk)
                if order.status not in payment_wait_statuses:
                    continue
                if not order.payment_deadline_at or order.payment_deadline_at > now:
                    continue
                if order.contact_unlocked_at or order.has_complaint:
                    continue

                if order.cancelled_at is None:
                    order.cancelled_at = now
                    order.cancel_reason = 'payment_timeout_48h'
                    order.save(update_fields=['cancelled_at', 'cancel_reason', 'updated_at'])

                transition_order_status(
                    order=order,
                    to_status=MatchOrder.Status.EXPIRED_BEFORE_PAYMENT,
                    actor_type=OrderStatusLog.ActorType.SYSTEM,
                    reason='payment_timeout_48h',
                )
                _mark_order_refund_state_locked(order, reason='payment_timeout_48h')
                _notify_order_participants(
                    order,
                    title='璁㈠崟宸插洜瓒呮椂鍙栨秷',
                    publisher_content='该订单已超过48小时付款时限，系统已自动取消。已支付的防欺诈保证金将按原路退回。',
                    candidate_content='该订单已超过48小时付款时限，系统已自动取消。已支付的防欺诈保证金将按原路退回。',
                )
                processed += 1
        return {'processed': processed, 'skipped_locked': False}
    finally:
        _release_task_lock(lock_key)


def auto_complete_protection_orders(now=None):
    lock_key = 'task_lock:transactions:auto_complete_protection_orders'
    if not _acquire_task_lock(lock_key):
        return {'processed': 0, 'skipped_locked': True}

    now = now or timezone.now()
    processed = 0
    try:
        queryset = MatchOrder.objects.filter(
            status=MatchOrder.Status.PROTECTION_ACTIVE,
            protection_deadline_at__isnull=False,
            protection_deadline_at__lte=now,
            has_complaint=False,
        ).only('id', 'status', 'completed_at', 'protection_deadline_at', 'publisher_deposit_paid_at', 'candidate_deposit_paid_at')

        for row in queryset.iterator():
            with transaction.atomic():
                order = MatchOrder.objects.select_for_update().get(pk=row.pk)
                if order.status != MatchOrder.Status.PROTECTION_ACTIVE:
                    continue
                if not order.protection_deadline_at or order.protection_deadline_at > now:
                    continue
                if order.has_complaint:
                    continue

                _mark_order_refund_state_locked(
                    order,
                    reason='protection_auto_complete_72h',
                    mutate_status=False,
                )
                order.completed_at = order.completed_at or now
                order.save(update_fields=['completed_at', 'updated_at'])
                transition_order_status(
                    order=order,
                    to_status=MatchOrder.Status.COMPLETED,
                    actor_type=OrderStatusLog.ActorType.SYSTEM,
                    reason='protection_auto_complete_72h',
                )
                _notify_order_participants(
                    order,
                    title='72灏忔椂淇濋殰鏈熷凡瀹屾垚',
                    publisher_content='订单在72小时有效联系保障期内无投诉，系统已自动完成。双方防欺诈保证金将按原路退回。',
                    candidate_content='订单在72小时有效联系保障期内无投诉，系统已自动完成。双方防欺诈保证金将按原路退回。',
                )
                processed += 1
        return {'processed': processed, 'skipped_locked': False}
    finally:
        _release_task_lock(lock_key)


def process_complaint_response_timeouts(now=None):
    lock_key = 'task_lock:transactions:process_complaint_response_timeouts'
    if not _acquire_task_lock(lock_key):
        return {'processed': 0, 'skipped_locked': True}

    from .models import OrderComplaint
    now = now or timezone.now()
    processed = 0
    try:
        queryset = OrderComplaint.objects.filter(
            status=OrderComplaint.Status.WAITING_RESPONDENT,
            respondent_deadline_at__isnull=False,
            respondent_deadline_at__lte=now,
        ).select_related('order')[:200]
        for complaint in queryset:
            with transaction.atomic():
                locked = OrderComplaint.objects.select_for_update().select_related('order').get(pk=complaint.pk)
                if locked.status != OrderComplaint.Status.WAITING_RESPONDENT:
                    continue
                if not locked.respondent_deadline_at or locked.respondent_deadline_at > now:
                    continue
                locked.status = OrderComplaint.Status.UNDER_REVIEW
                locked.review_started_at = now
                locked.review_deadline_at = now + timedelta(hours=48)
                locked.save(update_fields=['status', 'review_started_at', 'review_deadline_at', 'updated_at'])
                transition_order_status(
                    order=locked.order,
                    to_status=MatchOrder.Status.COMPLAINT_UNDER_REVIEW,
                    actor_type=OrderStatusLog.ActorType.SYSTEM,
                    reason='complaint_response_timeout_auto_review',
                    metadata={'complaint_id': locked.id},
                )
                processed += 1
        return {'processed': processed, 'skipped_locked': False}
    finally:
        _release_task_lock(lock_key)

def ensure_order_is_current(order):
    if order.status in {MatchOrder.Status.PENDING_FAIL_CONFIRMATION, MatchOrder.Status.COOLING_OFF} and (
        order.report_window_open and order.cooling_off_until and order.cooling_off_until <= timezone.now()
    ):
        with transaction.atomic():
            locked = MatchOrder.objects.select_for_update().get(pk=order.pk)
            if locked.failure_finalized_at is None and locked.status in {
                MatchOrder.Status.PENDING_FAIL_CONFIRMATION,
                MatchOrder.Status.COOLING_OFF,
            }:
                _finalize_failed_order_locked(locked)
            order.refresh_from_db()
    return order


@transaction.atomic
def select_hire_intent(*, intent, actor, request=None):
    platform_settings = get_platform_settings()
    if actor.id != intent.publisher_user_id:
        raise ValueError('Only the publisher can select a candidate.')
    if actor.is_blacklisted:
        raise ValueError('Blacklisted users cannot create orders.')
    if platform_settings.demo_accounts_read_only and (
        actor.is_demo or intent.candidate_user.is_demo or intent.publisher_user.is_demo
    ):
        raise ValueError('Demo profiles are view-only and cannot enter the order flow.')

    if intent.status not in {HireIntent.Status.PENDING, HireIntent.Status.FROZEN}:
        raise ValueError('Only pending candidates can be selected.')
    if MatchOrder.objects.filter(post=intent.post, status__in=ACTIVE_ORDER_STATUSES).exists():
        raise ValueError('This post already has an active order.')

    intent.status = HireIntent.Status.SELECTED
    intent.save(update_fields=['status', 'updated_at'])

    HireIntent.objects.filter(post=intent.post, status=HireIntent.Status.PENDING).exclude(id=intent.id).update(
        status=HireIntent.Status.FROZEN
    )

    amount = Decimal(intent.post.unlock_fee)
    order = MatchOrder.objects.create(
        post=intent.post,
        intent=intent,
        publisher_user=intent.publisher_user,
        candidate_user=intent.candidate_user,
        publisher_deposit_amount=amount,
        candidate_deposit_amount=amount,
        publisher_deposit_amount_fen=int((amount * Decimal('100')).quantize(Decimal('1'))),
        candidate_deposit_amount_fen=int((amount * Decimal('100')).quantize(Decimal('1'))),
        info_fee_amount_fen=2990,
        publisher_confirmed_at=timezone.now(),
        payment_deadline_at=timezone.now() + timedelta(hours=PAYMENT_TIMEOUT_HOURS),
        status=MatchOrder.Status.AWAITING_PUBLISHER_DEPOSIT,
    )
    OrderStatusLog.objects.create(
        order=order,
        from_status='',
        to_status=order.status,
        actor_user=actor,
        actor_type=OrderStatusLog.ActorType.USER,
        reason='publisher_selected_intent_create_order',
        metadata={'intent_id': intent.id},
    )
    record_risk_event(user=actor, order=order, event_type=RiskEvent.EventType.ORDER_SELECTED, request=request)
    evaluate_order_risk(order, event='order_selected')
    create_user_message(
        sender=actor,
        recipient=intent.candidate_user,
        title='订单确认已开始',
        content=f'你申请的《{intent.post.subject}》已被选中，请等待发布方支付防欺诈保证金。',
    )
    touch_user_activity(actor)
    bump_post_list_cache_version()
    return order


@transaction.atomic
def pay_publisher_deposit(*, order, actor, request=None):
    from payments.models import PaymentOrder
    from payments.services import create_wechat_prepay

    payload = create_wechat_prepay(
        order_id=order.pk,
        actor=actor,
        pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT,
    )
    record_risk_event(user=actor, order=order, event_type=RiskEvent.EventType.PAY_PUBLISHER_DEPOSIT, request=request)
    touch_user_activity(actor)
    return payload

@transaction.atomic
def pay_candidate_deposit(*, order, actor, request=None):
    from payments.models import PaymentOrder
    from payments.services import create_wechat_prepay

    payload = create_wechat_prepay(
        order_id=order.pk,
        actor=actor,
        pay_type=PaymentOrder.PayType.CANDIDATE_DEPOSIT,
    )
    record_risk_event(user=actor, order=order, event_type=RiskEvent.EventType.PAY_CANDIDATE_DEPOSIT, request=request)
    touch_user_activity(actor)
    return payload


@transaction.atomic
def pay_info_fee(*, order, actor, request=None):
    from payments.models import PaymentOrder
    from payments.services import create_wechat_prepay

    payload = create_wechat_prepay(
        order_id=order.pk,
        actor=actor,
        pay_type=PaymentOrder.PayType.INFO_FEE,
    )
    record_risk_event(
        user=actor,
        order=order,
        event_type=RiskEvent.EventType.PAY_INFO_FEE,
        request=request,
        metadata={'pay_type': PaymentOrder.PayType.INFO_FEE},
    )
    touch_user_activity(actor)
    return payload

@transaction.atomic
def confirm_success(*, order, actor, request=None):
    order = MatchOrder.objects.select_for_update().select_related('publisher_user', 'candidate_user', 'post').get(pk=order.pk)
    ensure_order_is_current(order)

    if order.status not in {
        MatchOrder.Status.CONTACT_RELEASED,
        MatchOrder.Status.PROTECTION_ACTIVE,
        MatchOrder.Status.PENDING_SUCCESS_CONFIRMATION,
    }:
        raise ValueError('This order is not ready for success confirmation.')
    if not order.publisher_deposit_paid_at or not order.candidate_deposit_paid_at:
        raise ValueError('Both deposits must be paid before confirming success.')

    side = get_order_side(order, actor)
    now = timezone.now()
    order.report_window_open = False
    order.publisher_fail_confirmed_at = None
    order.candidate_fail_confirmed_at = None
    order.cooling_off_until = None

    if side == 'publisher':
        order.publisher_success_confirmed_at = now
    else:
        order.candidate_success_confirmed_at = now
    record_risk_event(user=actor, order=order, event_type=RiskEvent.EventType.CONFIRM_SUCCESS, request=request)

    if order.publisher_success_confirmed_at and order.candidate_success_confirmed_at:
        from payments.models import PaymentOrder
        from payments.services import create_deposit_refund

        order.failure_finalized_at = now
        order.save(
            update_fields=[
                'publisher_success_confirmed_at',
                'candidate_success_confirmed_at',
                'publisher_fail_confirmed_at',
                'candidate_fail_confirmed_at',
                'cooling_off_until',
                'report_window_open',
                'failure_finalized_at',
                'updated_at',
            ]
        )
        transition_order_status(
            order=order,
            to_status=MatchOrder.Status.COMPLETED,
            actor_user=actor,
            actor_type=OrderStatusLog.ActorType.USER,
            reason='both_sides_confirm_success',
        )
        order = evaluate_order_risk(order, event='completed')

        create_deposit_refund(
            order=order,
            pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT,
            reason='order_completed',
        )
        issue_referral_reward_for_order(order)

        order.post.is_active = False
        order.post.save(update_fields=['is_active', 'updated_at'])
        _close_other_intents_after_success(order)
        bump_post_list_cache_version()

        create_system_message(
            recipient=order.publisher_user,
            title='订单已完成',
            content='双方已确认成功，发布方防欺诈保证金已发起退款。',
        )
        create_system_message(
            recipient=order.candidate_user,
            title='订单已完成',
            content='双方已确认成功，你的防欺诈保证金已转为平台信息服务费。',
        )
        schedule_user_metrics_refresh(order.publisher_user_id, order.candidate_user_id)
        for teacher in _teacher_users_for_order(order):
            record_teacher_success(user=teacher)
        enqueue_teacher_score_refresh_for_order(order, 'completed')
    else:
        order.save(
            update_fields=[
                'publisher_success_confirmed_at',
                'candidate_success_confirmed_at',
                'publisher_fail_confirmed_at',
                'candidate_fail_confirmed_at',
                'cooling_off_until',
                'report_window_open',
                'updated_at',
            ]
        )
        transition_order_status(
            order=order,
            to_status=MatchOrder.Status.PENDING_SUCCESS_CONFIRMATION,
            actor_user=actor,
            actor_type=OrderStatusLog.ActorType.USER,
            reason='single_side_confirm_success',
        )
        order = evaluate_order_risk(order, event='pending_success_confirmation')
        counterparty = order.candidate_user if side == 'publisher' else order.publisher_user
        create_system_message(
            recipient=counterparty,
            title='请确认订单结果',
            content='对方已确认订单成功，请尽快确认结果。',
        )

    touch_user_activity(actor)
    bump_post_list_cache_version()
    return order


@transaction.atomic
def confirm_fail(*, order, actor, request=None):
    order = MatchOrder.objects.select_for_update().select_related('publisher_user', 'candidate_user').get(pk=order.pk)
    ensure_order_is_current(order)

    if order.status not in {
        MatchOrder.Status.AWAITING_PUBLISHER_DEPOSIT,
        MatchOrder.Status.AWAITING_CANDIDATE_DEPOSIT,
        MatchOrder.Status.DEPOSITS_PAID,
        MatchOrder.Status.INFO_FEE_PENDING,
        MatchOrder.Status.PENDING_SUCCESS_CONFIRMATION,
    }:
        raise ValueError('This order cannot be marked as failed.')

    side = get_order_side(order, actor)
    now = timezone.now()

    order.publisher_success_confirmed_at = None
    order.candidate_success_confirmed_at = None
    order.report_window_open = True
    order.cooling_off_until = order.cooling_off_until or (now + timedelta(days=COOLING_OFF_DAYS))

    if side == 'publisher':
        order.publisher_fail_confirmed_at = now
    else:
        order.candidate_fail_confirmed_at = now
    record_risk_event(user=actor, order=order, event_type=RiskEvent.EventType.CONFIRM_FAIL, request=request)

    if order.publisher_fail_confirmed_at and order.candidate_fail_confirmed_at:
        order = _finalize_failed_order_locked(order)
    else:
        order.save(
            update_fields=[
                'publisher_success_confirmed_at',
                'candidate_success_confirmed_at',
                'publisher_fail_confirmed_at',
                'candidate_fail_confirmed_at',
                'report_window_open',
                'cooling_off_until',
                'updated_at',
            ]
        )
        transition_order_status(
            order=order,
            to_status=MatchOrder.Status.PENDING_FAIL_CONFIRMATION,
            actor_user=actor,
            actor_type=OrderStatusLog.ActorType.USER,
            reason='single_side_confirm_fail',
        )
        evaluate_order_risk(order, event='pending_fail_confirmation')
        counterparty = order.candidate_user if side == 'publisher' else order.publisher_user
        create_system_message(
            recipient=counterparty,
            title='瀵规柟鏍囪璁㈠崟澶辫触',
            content='对方已将此订单标记为失败，你可以在72小时内确认失败或提交举报。',
        )

    touch_user_activity(actor)
    bump_post_list_cache_version()
    return order


@transaction.atomic
def resolve_report(*, report, actor, approved, decision):
    if not actor.is_staff:
        raise ValueError('Only staff can resolve reports.')

    report = OrderReport.objects.select_for_update().select_related(
        'order',
        'reporter',
        'reported_user',
        'order__publisher_user',
        'order__candidate_user',
        'order__post',
    ).get(pk=report.pk)

    if report.status != OrderReport.Status.PENDING:
        raise ValueError('The report has already been resolved.')

    order = MatchOrder.objects.select_for_update().get(pk=report.order_id)
    report.status = OrderReport.Status.CONFIRMED if approved else OrderReport.Status.REJECTED
    report.decision = decision
    report.resolved_at = timezone.now()
    report.save(update_fields=['status', 'decision', 'resolved_at'])

    if not approved:
        if order.cooling_off_until and order.cooling_off_until <= timezone.now():
            _finalize_failed_order_locked(order)
        else:
            transition_order_status(
                order=order,
                to_status=MatchOrder.Status.PENDING_FAIL_CONFIRMATION,
                actor_user=actor,
                actor_type=OrderStatusLog.ActorType.ADMIN,
                reason='report_rejected_back_to_fail_confirmation',
            )
        dispatch_report_decision_notices(report=report, approved=False, decision=decision)
        return report

    reporter_side = get_order_side(order, report.reporter)
    reported_side = get_order_side(order, report.reported_user)

    from payments.models import PaymentOrder
    from payments.services import create_deposit_refund

    reported_amount = _deposit_amount_for_side(order, reported_side)
    reward_amount = reported_amount * Decimal('0.5')

    if reporter_side == 'publisher' and order.publisher_deposit_paid_at:
        create_deposit_refund(
            order=order,
            pay_type=PaymentOrder.PayType.PUBLISHER_DEPOSIT,
            reason='report_approved_innocent_refund',
        )
    elif reporter_side == 'candidate' and order.candidate_deposit_paid_at:
        create_deposit_refund(
            order=order,
            pay_type=PaymentOrder.PayType.CANDIDATE_DEPOSIT,
            reason='report_approved_innocent_refund',
        )

    if reward_amount:
        reporter_wallet, _ = Wallet.objects.select_for_update().get_or_create(user=report.reporter)
        reporter_wallet.balance += reward_amount
        reporter_wallet.save(update_fields=['balance', 'updated_at'])
        create_wallet_ledger(
            user=report.reporter,
            order=order,
            entry_type=WalletLedger.EntryType.REPORT_BOUNTY_REWARD,
            amount=reward_amount,
            description='举报成立后，获得对方防欺诈保证金 50% 的奖励。',
            metadata={'reward_status': 'available', 'source': 'report_approved'},
        )
        create_wallet_ledger(
            user=None,
            order=order,
            entry_type=WalletLedger.EntryType.PLATFORM_PENALTY_INCOME,
            amount=reported_amount - reward_amount,
            description='举报成立后，平台收取违规防欺诈保证金剩余部分。',
            metadata={'reported_user_id': report.reported_user_id},
        )
    report.reported_user.is_blacklisted = True
    report.reported_user.blacklist_reason = decision or '璁㈠崟涓炬姤鎴愮珛'
    report.reported_user.save(update_fields=['is_blacklisted', 'blacklist_reason'])

    order.fraud_confirmed = True
    order.report_window_open = False
    order.failure_finalized_at = timezone.now()
    order.save(update_fields=['fraud_confirmed', 'report_window_open', 'failure_finalized_at', 'updated_at'])
    transition_order_status(
        order=order,
        to_status=MatchOrder.Status.CLOSED,
        actor_user=actor,
        actor_type=OrderStatusLog.ActorType.ADMIN,
        reason='report_confirmed_close_order',
    )
    cancel_pending_referral_rewards_for_order(order, reason='report_confirmed')
    evaluate_order_risk(order, event='report_confirmed')

    _restore_frozen_intents(order)
    bump_post_list_cache_version()

    create_system_message(
        recipient=report.reporter,
        title='涓炬姤宸查€氳繃',
        content='举报已通过，你的防欺诈保证金已发起退款，奖励已发放。',
    )
    create_system_message(
        recipient=report.reported_user,
        title='璐﹀彿宸茶灏佺',
        content='举报已通过，你的账号已被加入黑名单。如需申诉，请联系平台客服。',
    )
    dispatch_report_decision_notices(report=report, approved=True, decision=decision)
    schedule_user_metrics_refresh(order.publisher_user_id, order.candidate_user_id)
    enqueue_teacher_score_refresh_for_order(order, 'report_confirmed')
    return report


