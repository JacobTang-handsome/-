from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.db.models import Avg, Q
from django.utils import timezone

from django.conf import settings

from interactions.services import create_system_message, create_user_message
from posts.query import bump_post_list_cache_version
from users.platform import get_platform_settings
from users.ranking import enqueue_teacher_score_refresh_for_order
from users.models import CustomUser
from wallet.models import Wallet

from .models import ContactUnlock, HireIntent, MatchOrder, OrderReport, ReferralReward, VerifiedReview, WalletLedger


COOLING_OFF_DAYS = 2
TEACHER_FREEZE_THRESHOLD = 2
TEACHER_FREEZE_DAYS = 7
REFERRAL_REWARD_RATE = Decimal('0.30')

ACTIVE_ORDER_STATUSES = {
    MatchOrder.Status.AWAITING_PUBLISHER_DEPOSIT,
    MatchOrder.Status.AWAITING_CANDIDATE_DEPOSIT,
    MatchOrder.Status.NEGOTIATING,
    MatchOrder.Status.PENDING_SUCCESS_CONFIRMATION,
    MatchOrder.Status.PENDING_FAIL_CONFIRMATION,
    MatchOrder.Status.COOLING_OFF,
    MatchOrder.Status.REPORTED,
}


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
        user.teacher_freeze_reason = '连续两次解锁联系方式后协商失败，账号已进入 7 天冻结期。'
        update_fields.extend(['teacher_freeze_until', 'teacher_freeze_reason'])
    user.save(update_fields=update_fields)

    if user.teacher_failure_streak >= TEACHER_FREEZE_THRESHOLD:
        create_system_message(
            recipient=user,
            title='账号已进入冻结期',
            content=(
                f'你已连续 {user.teacher_failure_streak} 次在解锁联系方式后协商失败，'
                f'账号将冻结至 {user.teacher_freeze_until.strftime("%Y-%m-%d %H:%M")}。完成真实订单后可立即清零。'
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
            title='冻结计数已清零',
            content='你已完成一笔真实订单，连续失败计数已经清零，如有冻结也已同步解除。',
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


def issue_referral_reward_for_order(order):
    invitee = order.candidate_user
    inviter = invitee.referred_by
    if not inviter:
        return None
    if order.fraud_confirmed or invitee.is_demo or inviter.is_demo or invitee.is_blacklisted or inviter.is_blacklisted:
        return None
    if inviter.id == invitee.id:
        return None
    if ReferralReward.objects.filter(invitee=invitee).exists():
        return None
    if ReferralReward.objects.filter(order=order).exists():
        return None

    info_fee_amount = Decimal(order.candidate_deposit_amount or 0).quantize(Decimal('0.01'))
    if info_fee_amount <= 0:
        return None
    reward_amount = (info_fee_amount * REFERRAL_REWARD_RATE).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    if reward_amount <= 0:
        return None

    inviter_wallet, _ = Wallet.objects.select_for_update().get_or_create(user=inviter)
    now = timezone.now()
    reward = ReferralReward.objects.create(
        inviter=inviter,
        invitee=invitee,
        order=order,
        info_fee_amount=info_fee_amount,
        reward_rate=REFERRAL_REWARD_RATE,
        reward_amount=reward_amount,
        status=ReferralReward.Status.ISSUED,
        issued_at=now,
    )
    inviter_wallet.balance += reward_amount
    inviter_wallet.save(update_fields=['balance', 'updated_at'])
    create_wallet_ledger(
        user=inviter,
        order=order,
        entry_type=WalletLedger.EntryType.REFERRAL_REWARD,
        amount=reward_amount,
        description='被邀请用户首次完成信息服务费支付，推荐奖励已发放。',
        metadata={
            'invitee_id': invitee.id,
            'reward_rate': str(REFERRAL_REWARD_RATE),
            'info_fee_amount': str(info_fee_amount),
        },
    )
    create_system_message(
        recipient=inviter,
        title='推荐奖励已到账',
        content=f'你邀请的用户已完成首笔信息服务费支付，推荐奖励 {reward_amount} 元已进入余额。',
    )
    return reward


def get_order_side(order, user):
    if user.id == order.publisher_user_id:
        return 'publisher'
    if user.id == order.candidate_user_id:
        return 'candidate'
    raise ValueError('Only order participants can perform this action.')


def _deposit_amount_for_side(order, side):
    if side == 'publisher':
        return Decimal(order.publisher_deposit_amount or 0)
    return Decimal(order.candidate_deposit_amount or 0)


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

    now = timezone.now()
    publisher_wallet, _ = Wallet.objects.select_for_update().get_or_create(user=order.publisher_user)
    candidate_wallet, _ = Wallet.objects.select_for_update().get_or_create(user=order.candidate_user)

    publisher_amount = Decimal(order.publisher_deposit_amount or 0)
    candidate_amount = Decimal(order.candidate_deposit_amount or 0)

    if order.publisher_deposit_paid_at:
        publisher_wallet.balance += publisher_amount
        create_wallet_ledger(
            user=order.publisher_user,
            order=order,
            entry_type=WalletLedger.EntryType.PUBLISHER_DEPOSIT_REFUND,
            amount=publisher_amount,
            description='订单协商失败，发布者押金已退回。',
        )
    if order.candidate_deposit_paid_at:
        candidate_wallet.balance += candidate_amount
        create_wallet_ledger(
            user=order.candidate_user,
            order=order,
            entry_type=WalletLedger.EntryType.CANDIDATE_DEPOSIT_REFUND,
            amount=candidate_amount,
            description='订单协商失败，竞选者押金已退回。',
        )

    publisher_wallet.save(update_fields=['balance', 'updated_at'])
    candidate_wallet.save(update_fields=['balance', 'updated_at'])

    order.status = MatchOrder.Status.FAILED_REFUNDED
    order.failure_finalized_at = now
    order.report_window_open = False
    order.save(update_fields=['status', 'failure_finalized_at', 'report_window_open', 'updated_at'])

    _restore_frozen_intents(order)
    bump_post_list_cache_version()

    for teacher in _teacher_users_for_order(order):
        record_teacher_failure(user=teacher, order=order)

    create_system_message(
        recipient=order.publisher_user,
        title='订单协商失败',
        content='系统已完成失败结算，双方押金已经退回，本次订单会计入失败记录。',
    )
    create_system_message(
        recipient=order.candidate_user,
        title='订单协商失败',
        content='系统已完成失败结算，双方押金已经退回，本次订单会计入失败记录。',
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
def select_hire_intent(*, intent, actor):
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
        status=MatchOrder.Status.AWAITING_PUBLISHER_DEPOSIT,
    )
    create_user_message(
        sender=actor,
        recipient=intent.candidate_user,
        title='你已进入订单确认阶段',
        content=f'你对《{intent.post.subject}》的竞选已被选中，请等待发布者先支付押金。',
    )
    touch_user_activity(actor)
    bump_post_list_cache_version()
    return order


@transaction.atomic
def pay_publisher_deposit(*, order, actor):
    order = MatchOrder.objects.select_for_update().select_related('publisher_user', 'candidate_user', 'post').get(pk=order.pk)
    ensure_order_is_current(order)

    if actor.id != order.publisher_user_id:
        raise ValueError('Only the publisher can pay the publisher deposit.')
    if order.status != MatchOrder.Status.AWAITING_PUBLISHER_DEPOSIT:
        raise ValueError('This order is not waiting for the publisher deposit.')

    wallet, _ = Wallet.objects.select_for_update().get_or_create(user=actor)
    amount = Decimal(order.publisher_deposit_amount)
    if wallet.balance < amount:
        raise ValueError('Insufficient wallet balance.')

    wallet.balance -= amount
    wallet.save(update_fields=['balance', 'updated_at'])

    order.publisher_deposit_paid_at = timezone.now()
    order.status = MatchOrder.Status.AWAITING_CANDIDATE_DEPOSIT
    order.save(update_fields=['publisher_deposit_paid_at', 'status', 'updated_at'])

    create_wallet_ledger(
        user=actor,
        order=order,
        entry_type=WalletLedger.EntryType.PUBLISHER_DEPOSIT_LOCK,
        amount=amount,
        description='发布者已支付押金，等待竞选者支付押金。',
    )
    create_system_message(
        recipient=order.publisher_user,
        title='发布者押金已支付',
        content='你已支付押金，请等待竞选者支付押金后解锁联系方式。',
    )
    create_system_message(
        recipient=order.candidate_user,
        title='请支付竞选者押金',
        content=f'发布者已为《{order.post.subject}》支付押金，现在轮到你支付押金。',
    )
    touch_user_activity(actor)
    bump_post_list_cache_version()
    return order


@transaction.atomic
def pay_candidate_deposit(*, order, actor):
    order = MatchOrder.objects.select_for_update().select_related('publisher_user', 'candidate_user', 'post').get(pk=order.pk)
    ensure_order_is_current(order)

    if actor.id != order.candidate_user_id:
        raise ValueError('Only the candidate can pay the candidate deposit.')
    if order.status != MatchOrder.Status.AWAITING_CANDIDATE_DEPOSIT:
        raise ValueError('This order is not waiting for the candidate deposit.')

    wallet, _ = Wallet.objects.select_for_update().get_or_create(user=actor)
    amount = Decimal(order.candidate_deposit_amount)
    if wallet.balance < amount:
        raise ValueError('Insufficient wallet balance.')

    wallet.balance -= amount
    wallet.save(update_fields=['balance', 'updated_at'])

    now = timezone.now()
    order.candidate_deposit_paid_at = now
    order.contact_unlocked_at = now
    order.status = MatchOrder.Status.NEGOTIATING
    order.save(update_fields=['candidate_deposit_paid_at', 'contact_unlocked_at', 'status', 'updated_at'])

    ContactUnlock.objects.update_or_create(
        order=order,
        defaults={
            'unlock_reason': 'both_deposits_paid',
            'publisher_contact_phone': order.publisher_user.phone or '',
            'candidate_contact_phone': order.candidate_user.phone or '',
        },
    )

    create_wallet_ledger(
        user=actor,
        order=order,
        entry_type=WalletLedger.EntryType.CANDIDATE_DEPOSIT_LOCK,
        amount=amount,
        description='竞选者已支付押金，双方联系方式已解锁。',
    )
    create_system_message(
        recipient=order.publisher_user,
        title='双方联系方式已解锁',
        content='双方押金都已支付，现在可以开始协商。',
    )
    create_system_message(
        recipient=order.candidate_user,
        title='双方联系方式已解锁',
        content='你已支付押金，双方联系方式已解锁，请在平台内同步协商结果。',
    )
    touch_user_activity(actor)
    bump_post_list_cache_version()
    return order


@transaction.atomic
def confirm_success(*, order, actor):
    order = MatchOrder.objects.select_for_update().select_related('publisher_user', 'candidate_user', 'post').get(pk=order.pk)
    ensure_order_is_current(order)

    if order.status not in {MatchOrder.Status.NEGOTIATING, MatchOrder.Status.PENDING_SUCCESS_CONFIRMATION}:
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

    if order.publisher_success_confirmed_at and order.candidate_success_confirmed_at:
        publisher_wallet, _ = Wallet.objects.select_for_update().get_or_create(user=order.publisher_user)
        publisher_wallet.balance += Decimal(order.publisher_deposit_amount or 0)
        publisher_wallet.save(update_fields=['balance', 'updated_at'])

        order.status = MatchOrder.Status.COMPLETED
        order.failure_finalized_at = now
        order.save(
            update_fields=[
                'publisher_success_confirmed_at',
                'candidate_success_confirmed_at',
                'publisher_fail_confirmed_at',
                'candidate_fail_confirmed_at',
                'cooling_off_until',
                'report_window_open',
                'status',
                'failure_finalized_at',
                'updated_at',
            ]
        )

        create_wallet_ledger(
            user=order.publisher_user,
            order=order,
            entry_type=WalletLedger.EntryType.PUBLISHER_DEPOSIT_REFUND,
            amount=order.publisher_deposit_amount,
            description='订单成交，发布者押金已退回。',
        )
        create_wallet_ledger(
            user=order.candidate_user,
            order=order,
            entry_type=WalletLedger.EntryType.CANDIDATE_DEPOSIT_BURN,
            amount=order.candidate_deposit_amount,
            description='订单成交，竞选者押金已转为信息费。',
        )
        create_wallet_ledger(
            user=None,
            order=order,
            entry_type=WalletLedger.EntryType.PLATFORM_INFO_FEE_INCOME,
            amount=order.candidate_deposit_amount,
            description='平台已收取本次订单的信息费。',
        )
        issue_referral_reward_for_order(order)

        order.post.is_active = False
        order.post.save(update_fields=['is_active', 'updated_at'])
        _close_other_intents_after_success(order)
        bump_post_list_cache_version()

        create_system_message(
            recipient=order.publisher_user,
            title='订单已完成',
            content='双方都已确认成交，发布者押金已退回，订单正式完成。',
        )
        create_system_message(
            recipient=order.candidate_user,
            title='订单已完成',
            content='双方都已确认成交，你的押金已作为信息费扣除，订单正式完成。',
        )
        schedule_user_metrics_refresh(order.publisher_user_id, order.candidate_user_id)
        for teacher in _teacher_users_for_order(order):
            record_teacher_success(user=teacher)
        enqueue_teacher_score_refresh_for_order(order, 'completed')
    else:
        order.status = MatchOrder.Status.PENDING_SUCCESS_CONFIRMATION
        order.save(
            update_fields=[
                'publisher_success_confirmed_at',
                'candidate_success_confirmed_at',
                'publisher_fail_confirmed_at',
                'candidate_fail_confirmed_at',
                'cooling_off_until',
                'report_window_open',
                'status',
                'updated_at',
            ]
        )
        counterparty = order.candidate_user if side == 'publisher' else order.publisher_user
        create_system_message(
            recipient=counterparty,
            title='请确认订单是否成交',
            content='对方已在平台确认协商成功，请尽快确认本次订单结果。',
        )

    touch_user_activity(actor)
    bump_post_list_cache_version()
    return order


@transaction.atomic
def confirm_fail(*, order, actor):
    order = MatchOrder.objects.select_for_update().select_related('publisher_user', 'candidate_user').get(pk=order.pk)
    ensure_order_is_current(order)

    if order.status not in {
        MatchOrder.Status.AWAITING_PUBLISHER_DEPOSIT,
        MatchOrder.Status.AWAITING_CANDIDATE_DEPOSIT,
        MatchOrder.Status.NEGOTIATING,
        MatchOrder.Status.PENDING_SUCCESS_CONFIRMATION,
        MatchOrder.Status.PENDING_FAIL_CONFIRMATION,
        MatchOrder.Status.COOLING_OFF,
        MatchOrder.Status.REPORTED,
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

    if order.publisher_fail_confirmed_at and order.candidate_fail_confirmed_at:
        order = _finalize_failed_order_locked(order)
    else:
        order.status = MatchOrder.Status.PENDING_FAIL_CONFIRMATION
        order.save(
            update_fields=[
                'publisher_success_confirmed_at',
                'candidate_success_confirmed_at',
                'publisher_fail_confirmed_at',
                'candidate_fail_confirmed_at',
                'report_window_open',
                'cooling_off_until',
                'status',
                'updated_at',
            ]
        )
        counterparty = order.candidate_user if side == 'publisher' else order.publisher_user
        create_system_message(
            recipient=counterparty,
            title='对方发起了协商失败确认',
            content='对方已在平台点击“协商失败”。你可以在 2 天内确认失败，或发起跳单举报。',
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
            order.status = MatchOrder.Status.PENDING_FAIL_CONFIRMATION
            order.save(update_fields=['status', 'updated_at'])
        return report

    reporter_side = get_order_side(order, report.reporter)
    reported_side = get_order_side(order, report.reported_user)

    reporter_wallet, _ = Wallet.objects.select_for_update().get_or_create(user=report.reporter)
    refund_amount = Decimal('0')
    reward_amount = Decimal('0')
    reported_amount = _deposit_amount_for_side(order, reported_side)

    if reporter_side == 'publisher' and order.publisher_deposit_paid_at:
        refund_amount = Decimal(order.publisher_deposit_amount or 0)
    elif reporter_side == 'candidate' and order.candidate_deposit_paid_at:
        refund_amount = Decimal(order.candidate_deposit_amount or 0)

    reward_amount = reported_amount * Decimal('0.5')
    if refund_amount or reward_amount:
        reporter_wallet.balance += refund_amount + reward_amount
        reporter_wallet.save(update_fields=['balance', 'updated_at'])

    if refund_amount:
        create_wallet_ledger(
            user=report.reporter,
            order=order,
            entry_type=_refund_entry_type(reporter_side),
            amount=refund_amount,
            description='举报成立后，已退回无过错方押金。',
        )

    if reward_amount:
        create_wallet_ledger(
            user=report.reporter,
            order=order,
            entry_type=WalletLedger.EntryType.REPORT_BOUNTY_REWARD,
            amount=reward_amount,
            description='举报成立后，获得对方押金 50% 的奖励。',
        )
        create_wallet_ledger(
            user=None,
            order=order,
            entry_type=WalletLedger.EntryType.PLATFORM_PENALTY_INCOME,
            amount=reported_amount - reward_amount,
            description='举报成立后，平台收取违规押金剩余部分。',
        )

    report.reported_user.is_blacklisted = True
    report.reported_user.blacklist_reason = decision or '订单跳单举报成立'
    report.reported_user.save(update_fields=['is_blacklisted', 'blacklist_reason'])

    order.status = MatchOrder.Status.CLOSED
    order.fraud_confirmed = True
    order.report_window_open = False
    order.failure_finalized_at = timezone.now()
    order.save(update_fields=['status', 'fraud_confirmed', 'report_window_open', 'failure_finalized_at', 'updated_at'])

    _restore_frozen_intents(order)
    bump_post_list_cache_version()

    create_system_message(
        recipient=report.reporter,
        title='举报已成立',
        content='平台已确认本次跳单举报成立，你的押金已退回，并获得了对方押金 50% 的奖励。',
    )
    create_system_message(
        recipient=report.reported_user,
        title='账号已被封禁',
        content='平台已确认本次跳单举报成立，你的账号已被封禁，请联系平台申诉。',
    )
    schedule_user_metrics_refresh(order.publisher_user_id, order.candidate_user_id)
    enqueue_teacher_score_refresh_for_order(order, 'report_confirmed')
    return report
