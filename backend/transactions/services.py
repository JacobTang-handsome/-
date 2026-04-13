from decimal import Decimal

from django.db import transaction
from django.db.models import Avg, Q
from django.utils import timezone

from interactions.services import create_system_message
from users.models import CustomUser
from wallet.models import Wallet

from .models import ContactUnlock, MatchOrder, OrderReport, VerifiedReview, WalletLedger


def touch_user_activity(user):
    user.recent_active_at = timezone.now()
    user.save(update_fields=['recent_active_at'])


def recompute_user_metrics(user):
    completed_count = MatchOrder.objects.filter(
        status=MatchOrder.Status.COMPLETED,
    ).filter(Q(teacher_user=user) | Q(parent_user=user)).count()

    reviews = VerifiedReview.objects.filter(reviewee=user, is_verified=True)
    review_count = reviews.count()
    avg_score = reviews.aggregate(avg=Avg('score'))['avg'] or Decimal('0')
    positive_count = reviews.filter(score__gte=4).count()
    positive_rate = Decimal('0')
    if review_count:
        positive_rate = (Decimal(positive_count) / Decimal(review_count)) * Decimal('100')

    report_confirmed_count = OrderReport.objects.filter(reported_user=user, status=OrderReport.Status.CONFIRMED).count()
    fail_count = MatchOrder.objects.filter(
        Q(teacher_user=user) | Q(parent_user=user),
        status__in=[
            MatchOrder.Status.NOT_DEAL_DECLARED,
            MatchOrder.Status.DEPOSIT_REFUNDED,
            MatchOrder.Status.DEPOSIT_RESERVED,
            MatchOrder.Status.CLOSED,
        ],
    ).count()

    exposure_score = (
        Decimal(completed_count) * Decimal('10')
        + Decimal(str(avg_score)) * Decimal('5')
        + positive_rate * Decimal('0.5')
        - Decimal(report_confirmed_count) * Decimal('20')
        - Decimal(fail_count) * Decimal('2')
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


def ensure_teacher_role(user):
    if user.role != CustomUser.Role.TEACHER:
        raise ValueError('Only the teacher side can perform this action.')


def ensure_employer_role(user):
    if user.role != CustomUser.Role.EMPLOYER:
        raise ValueError('Only the employer side can perform this action.')


@transaction.atomic
def lock_teacher_deposit(*, order, actor):
    if actor.id != order.teacher_user_id:
        raise ValueError('Only the teacher can pay the deposit.')
    ensure_teacher_role(actor)
    if order.parent_user.role != CustomUser.Role.EMPLOYER:
        raise ValueError('The order does not have a valid employer side.')
    if order.status != MatchOrder.Status.AWAITING_TEACHER_DEPOSIT:
        raise ValueError('This order is not awaiting a teacher deposit.')

    wallet, _ = Wallet.objects.select_for_update().get_or_create(user=actor)
    amount = Decimal(order.teacher_deposit_amount)
    if wallet.balance < amount:
        raise ValueError('Insufficient wallet balance.')

    wallet.balance -= amount
    wallet.save(update_fields=['balance', 'updated_at'])

    order.teacher_deposit_paid_at = timezone.now()
    order.contact_unlocked_at = timezone.now()
    order.status = MatchOrder.Status.CONTACT_UNLOCKED
    order.save(update_fields=['teacher_deposit_paid_at', 'contact_unlocked_at', 'status', 'updated_at'])

    ContactUnlock.objects.update_or_create(
        order=order,
        defaults={
            'unlock_by_user': actor,
            'unlock_reason': 'teacher_deposit_paid',
            'unlocked_contact_phone': order.parent_user.phone or '',
        },
    )

    create_wallet_ledger(
        user=actor,
        order=order,
        entry_type=WalletLedger.EntryType.TEACHER_DEPOSIT_LOCK,
        amount=amount,
        description='Teacher deposit locked for contact unlock.',
    )

    create_system_message(
        recipient=order.teacher_user,
        title='押金已锁定',
        content='你已成功支付押金并获得雇主方联系方式。',
    )
    create_system_message(
        recipient=order.parent_user,
        title='联系方式已解锁',
        content='老师已支付押金并获得你的联系方式。',
    )
    touch_user_activity(actor)


@transaction.atomic
def mark_order_deal_declared(*, order, actor):
    if actor.id not in {order.teacher_user_id, order.parent_user_id}:
        raise ValueError('Only order participants can declare a deal.')
    if order.status not in {
        MatchOrder.Status.CONTACT_UNLOCKED,
        MatchOrder.Status.NEGOTIATING,
        MatchOrder.Status.DEAL_CONFIRM_PENDING,
    }:
        raise ValueError('This order cannot be moved into deal confirmation.')

    now = timezone.now()
    if actor.id == order.teacher_user_id:
        ensure_teacher_role(actor)
        order.teacher_deal_declared_at = now
    else:
        ensure_employer_role(actor)
        order.parent_deal_declared_at = now
    order.status = MatchOrder.Status.DEAL_CONFIRM_PENDING
    order.save(
        update_fields=[
            'teacher_deal_declared_at',
            'parent_deal_declared_at',
            'status',
            'updated_at',
        ]
    )
    create_system_message(
        recipient=order.teacher_user if actor.id == order.parent_user_id else order.parent_user,
        title='订单待确认',
        content='对方已声明协商达成，请尽快完成订单确认。',
    )


@transaction.atomic
def charge_parent_info_fee_and_complete(*, order, actor):
    if actor.id != order.parent_user_id:
        raise ValueError('Only the employer side can pay the information fee.')
    ensure_employer_role(actor)
    if order.teacher_user.role != CustomUser.Role.TEACHER:
        raise ValueError('The order does not have a valid teacher side.')
    if order.status != MatchOrder.Status.DEAL_CONFIRM_PENDING:
        raise ValueError('The order is not ready for information fee payment.')
    if not order.teacher_deposit_paid_at:
        raise ValueError('Teacher deposit has not been paid yet.')

    parent_wallet, _ = Wallet.objects.select_for_update().get_or_create(user=order.parent_user)
    teacher_wallet, _ = Wallet.objects.select_for_update().get_or_create(user=order.teacher_user)
    info_fee = Decimal(order.parent_info_fee_amount)
    deposit = Decimal(order.teacher_deposit_amount)

    if parent_wallet.balance < info_fee:
        raise ValueError('Insufficient employer wallet balance.')

    parent_wallet.balance -= info_fee
    teacher_wallet.balance += deposit
    parent_wallet.save(update_fields=['balance', 'updated_at'])
    teacher_wallet.save(update_fields=['balance', 'updated_at'])

    order.parent_info_fee_paid_at = timezone.now()
    order.status = MatchOrder.Status.COMPLETED
    order.save(update_fields=['parent_info_fee_paid_at', 'status', 'updated_at'])

    create_wallet_ledger(
        user=order.parent_user,
        order=order,
        entry_type=WalletLedger.EntryType.PARENT_INFO_FEE_PAY,
        amount=info_fee,
        description='Employer paid information fee.',
    )
    create_wallet_ledger(
        user=None,
        order=order,
        entry_type=WalletLedger.EntryType.PLATFORM_FEE_INCOME,
        amount=info_fee,
        description='Platform recognized information fee income.',
    )
    create_wallet_ledger(
        user=order.teacher_user,
        order=order,
        entry_type=WalletLedger.EntryType.TEACHER_DEPOSIT_REFUND,
        amount=deposit,
        description='Teacher deposit refunded after successful deal.',
    )

    create_system_message(recipient=order.teacher_user, title='订单完成', content='订单已完成，押金已退回。')
    create_system_message(recipient=order.parent_user, title='订单完成', content='你已完成信息费支付，本次订单已完成。')
    recompute_user_metrics(order.teacher_user)
    recompute_user_metrics(order.parent_user)


@transaction.atomic
def declare_no_deal(*, order, actor):
    if actor.id not in {order.teacher_user_id, order.parent_user_id}:
        raise ValueError('Only order participants can declare no-deal.')
    if order.status not in {
        MatchOrder.Status.CONTACT_UNLOCKED,
        MatchOrder.Status.NEGOTIATING,
        MatchOrder.Status.DEAL_CONFIRM_PENDING,
        MatchOrder.Status.AWAITING_TEACHER_DEPOSIT,
    }:
        raise ValueError('This order cannot be marked as no-deal.')

    if actor.id == order.teacher_user_id:
        ensure_teacher_role(actor)
    else:
        ensure_employer_role(actor)

    order.no_deal_declared_by = actor
    order.status = (
        MatchOrder.Status.DEPOSIT_RESERVED if order.teacher_deposit_paid_at else MatchOrder.Status.NOT_DEAL_DECLARED
    )
    order.save(update_fields=['no_deal_declared_by', 'status', 'updated_at'])
    create_system_message(
        recipient=order.teacher_user if actor.id == order.parent_user_id else order.parent_user,
        title='订单未成交',
        content='对方已声明本次订单未成交。',
    )
    recompute_user_metrics(order.teacher_user)
    recompute_user_metrics(order.parent_user)


@transaction.atomic
def refund_reserved_deposit(*, order, actor):
    if actor.id != order.teacher_user_id:
        raise ValueError('Only the teacher can request the reserved deposit refund.')
    ensure_teacher_role(actor)
    if order.status != MatchOrder.Status.DEPOSIT_RESERVED:
        raise ValueError('This order does not have a reserved deposit to refund.')

    wallet, _ = Wallet.objects.select_for_update().get_or_create(user=order.teacher_user)
    amount = Decimal(order.teacher_deposit_amount)
    wallet.balance += amount
    wallet.save(update_fields=['balance', 'updated_at'])

    order.status = MatchOrder.Status.DEPOSIT_REFUNDED
    order.save(update_fields=['status', 'updated_at'])

    create_wallet_ledger(
        user=order.teacher_user,
        order=order,
        entry_type=WalletLedger.EntryType.TEACHER_DEPOSIT_REFUND,
        amount=amount,
        description='Reserved teacher deposit refunded.',
    )
    create_system_message(recipient=order.teacher_user, title='押金已退款', content='平台已退回该订单的老师押金。')
    recompute_user_metrics(order.teacher_user)


@transaction.atomic
def resolve_report(*, report, actor, approved, decision):
    if not actor.is_staff:
        raise ValueError('Only staff can resolve reports.')
    if report.status != OrderReport.Status.PENDING:
        raise ValueError('The report has already been resolved.')

    order = report.order
    report.status = OrderReport.Status.CONFIRMED if approved else OrderReport.Status.REJECTED
    report.decision = decision
    report.resolved_at = timezone.now()
    report.save(update_fields=['status', 'decision', 'resolved_at'])

    if approved:
        bounty_amount = Decimal(order.teacher_deposit_amount or 0)
        reporter_wallet, _ = Wallet.objects.get_or_create(user=report.reporter)
        if bounty_amount > 0:
            reporter_wallet.balance += bounty_amount
            reporter_wallet.save(update_fields=['balance', 'updated_at'])
            create_wallet_ledger(
                user=report.reporter,
                order=order,
                entry_type=WalletLedger.EntryType.BOUNTY_REWARD,
                amount=bounty_amount,
                description='Reward for confirmed bypass-trade report.',
            )
            create_wallet_ledger(
                user=order.teacher_user,
                order=order,
                entry_type=WalletLedger.EntryType.TEACHER_DEPOSIT_BURN,
                amount=bounty_amount,
                description='Teacher deposit burned due to confirmed bypass-trade report.',
            )

        report.reported_user.is_blacklisted = True
        report.reported_user.blacklist_reason = decision or 'Confirmed bypass-trade fraud.'
        report.reported_user.save(update_fields=['is_blacklisted', 'blacklist_reason'])

        order.fraud_confirmed = True
        order.status = MatchOrder.Status.CLOSED
        order.save(update_fields=['fraud_confirmed', 'status', 'updated_at'])
        create_system_message(recipient=report.reporter, title='举报成立', content='平台已确认举报成立，赏金已发放。')
    else:
        order.status = MatchOrder.Status.DEPOSIT_RESERVED if order.teacher_deposit_paid_at else MatchOrder.Status.NOT_DEAL_DECLARED
        order.save(update_fields=['status', 'updated_at'])
        create_system_message(recipient=report.reporter, title='举报未通过', content='平台未认定对方存在跳单行为。')

    recompute_user_metrics(order.teacher_user)
    recompute_user_metrics(order.parent_user)
    recompute_user_metrics(report.reported_user)
    recompute_user_metrics(report.reporter)
