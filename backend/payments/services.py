import secrets
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from interactions.services import create_system_message
from posts.query import bump_post_list_cache_version
from transactions.models import ContactUnlock, MatchOrder, WalletLedger
from transactions.services import create_wallet_ledger

from .gateways import get_wechat_pay_gateway
from .models import PaymentCallbackLog, PaymentOrder, RefundOrder


def create_wechat_prepay(*, order_id, actor, pay_type):
    with transaction.atomic():
        order = MatchOrder.objects.select_for_update().select_related(
            'publisher_user',
            'candidate_user',
            'post',
        ).get(pk=order_id)
        amount = _validate_deposit_prepay(order=order, actor=actor, pay_type=pay_type)

        paid_exists = PaymentOrder.objects.filter(
            match_order=order,
            pay_type=pay_type,
            status=PaymentOrder.Status.PAID,
        ).exists()
        if paid_exists:
            raise ValueError('This deposit has already been paid.')

        payment_order = PaymentOrder.objects.filter(
            match_order=order,
            pay_type=pay_type,
            user=actor,
            amount=amount,
            status=PaymentOrder.Status.PENDING,
        ).order_by('-created_at').first()
        if payment_order is None:
            payment_order = PaymentOrder.objects.create(
                user=actor,
                match_order=order,
                out_trade_no=_build_out_trade_no(order=order, pay_type=pay_type),
                amount=amount,
                pay_type=pay_type,
                status=PaymentOrder.Status.PENDING,
            )

    gateway = get_wechat_pay_gateway()
    payment_params = gateway.create_jsapi_prepay(
        payment_order=payment_order,
        openid=getattr(actor, 'wechat_openid', ''),
    )
    return {
        'payment_order_id': payment_order.id,
        'out_trade_no': payment_order.out_trade_no,
        'amount': str(payment_order.amount),
        'pay_type': payment_order.pay_type,
        'payment_params': payment_params,
    }


def handle_wechat_payment_notify(*, body, headers):
    log = PaymentCallbackLog.objects.create(
        event_type=PaymentCallbackLog.EventType.PAYMENT_NOTIFY,
        raw_body=_body_text(body),
        headers=_safe_headers(headers),
    )
    try:
        data = get_wechat_pay_gateway().parse_payment_notify(body=body, headers=headers)
        log.out_trade_no = data['out_trade_no']
        if not data['success']:
            raise ValueError('WeChat payment notify is not successful.')

        with transaction.atomic():
            payment_order = PaymentOrder.objects.select_for_update().select_related(
                'match_order',
                'user',
                'match_order__publisher_user',
                'match_order__candidate_user',
                'match_order__post',
            ).get(out_trade_no=data['out_trade_no'])
            order = MatchOrder.objects.select_for_update().select_related(
                'publisher_user',
                'candidate_user',
                'post',
            ).get(pk=payment_order.match_order_id)

            if payment_order.status == PaymentOrder.Status.PAID:
                log.processed = True
                log.save(update_fields=['out_trade_no', 'processed', 'error_message'])
                return {'code': 'SUCCESS', 'message': 'OK'}

            amount = Decimal(data['amount']).quantize(Decimal('0.01'))
            if amount != Decimal(payment_order.amount).quantize(Decimal('0.01')):
                raise ValueError('Payment amount mismatch.')

            expected_amount = _deposit_amount_for_pay_type(order, payment_order.pay_type)
            if amount != expected_amount.quantize(Decimal('0.01')):
                raise ValueError('Payment amount does not match the order deposit amount.')

            payment_order.status = PaymentOrder.Status.PAID
            payment_order.wechat_transaction_id = data['transaction_id']
            payment_order.paid_at = timezone.now()
            payment_order.raw_notify = data['raw']
            payment_order.save(
                update_fields=[
                    'status',
                    'wechat_transaction_id',
                    'paid_at',
                    'raw_notify',
                    'updated_at',
                ]
            )
            _apply_paid_deposit_locked(order=order, payment_order=payment_order)

        log.processed = True
        log.save(update_fields=['out_trade_no', 'processed', 'error_message'])
        return {'code': 'SUCCESS', 'message': 'OK'}
    except Exception as exc:
        log.error_message = str(exc)
        log.save(update_fields=['out_trade_no', 'processed', 'error_message'])
        raise


def create_deposit_refund(*, order, pay_type, reason):
    payment_order = PaymentOrder.objects.filter(
        match_order=order,
        pay_type=pay_type,
        status=PaymentOrder.Status.PAID,
    ).order_by('-paid_at', '-created_at').first()
    if payment_order is None:
        return None

    refund_order = RefundOrder.objects.filter(
        payment_order=payment_order,
        amount=payment_order.amount,
    ).exclude(status=RefundOrder.Status.FAILED).order_by('-created_at').first()
    if refund_order is not None:
        return refund_order

    refund_order = RefundOrder.objects.create(
        payment_order=payment_order,
        out_refund_no=_build_out_refund_no(payment_order=payment_order),
        amount=payment_order.amount,
        status=RefundOrder.Status.PENDING,
    )
    result = get_wechat_pay_gateway().create_refund(refund_order=refund_order)
    refund_order.status = RefundOrder.Status.PROCESSING
    refund_order.wechat_refund_id = result.get('refund_id', '')
    refund_order.raw_notify = {'create_refund': result, 'reason': reason}
    refund_order.save(update_fields=['status', 'wechat_refund_id', 'raw_notify', 'updated_at'])
    return refund_order


def handle_wechat_refund_notify(*, body, headers):
    log = PaymentCallbackLog.objects.create(
        event_type=PaymentCallbackLog.EventType.REFUND_NOTIFY,
        raw_body=_body_text(body),
        headers=_safe_headers(headers),
    )
    try:
        data = get_wechat_pay_gateway().parse_refund_notify(body=body, headers=headers)
        log.out_trade_no = data.get('out_trade_no', '')
        log.out_refund_no = data['out_refund_no']
        if not data['success']:
            raise ValueError('WeChat refund notify is not successful.')

        with transaction.atomic():
            refund_order = RefundOrder.objects.select_for_update().select_related(
                'payment_order',
                'payment_order__match_order',
                'payment_order__user',
            ).get(out_refund_no=data['out_refund_no'])
            payment_order = PaymentOrder.objects.select_for_update().select_related('match_order').get(
                pk=refund_order.payment_order_id
            )
            order = MatchOrder.objects.select_for_update().get(pk=payment_order.match_order_id)

            if refund_order.status == RefundOrder.Status.SUCCESS:
                log.processed = True
                log.save(update_fields=['out_trade_no', 'out_refund_no', 'processed', 'error_message'])
                return {'code': 'SUCCESS', 'message': 'OK'}

            amount = Decimal(data['amount']).quantize(Decimal('0.01'))
            if amount != Decimal(refund_order.amount).quantize(Decimal('0.01')):
                raise ValueError('Refund amount mismatch.')

            refund_order.status = RefundOrder.Status.SUCCESS
            refund_order.wechat_refund_id = data['refund_id']
            refund_order.raw_notify = data['raw']
            refund_order.save(update_fields=['status', 'wechat_refund_id', 'raw_notify', 'updated_at'])
            _write_refund_ledger(order=order, payment_order=payment_order, refund_order=refund_order)

        log.processed = True
        log.save(update_fields=['out_trade_no', 'out_refund_no', 'processed', 'error_message'])
        return {'code': 'SUCCESS', 'message': 'OK'}
    except Exception as exc:
        log.error_message = str(exc)
        log.save(update_fields=['out_trade_no', 'out_refund_no', 'processed', 'error_message'])
        raise


def _validate_deposit_prepay(*, order, actor, pay_type):
    if pay_type == PaymentOrder.PayType.PUBLISHER_DEPOSIT:
        if actor.id != order.publisher_user_id:
            raise ValueError('Only the publisher can pay the publisher deposit.')
        if order.status != MatchOrder.Status.AWAITING_PUBLISHER_DEPOSIT:
            raise ValueError('This order is not waiting for the publisher deposit.')
        return Decimal(order.publisher_deposit_amount or 0).quantize(Decimal('0.01'))

    if pay_type == PaymentOrder.PayType.CANDIDATE_DEPOSIT:
        if actor.id != order.candidate_user_id:
            raise ValueError('Only the candidate can pay the candidate deposit.')
        if order.status != MatchOrder.Status.AWAITING_CANDIDATE_DEPOSIT:
            raise ValueError('This order is not waiting for the candidate deposit.')
        if not order.publisher_deposit_paid_at:
            raise ValueError('The publisher deposit must be paid first.')
        return Decimal(order.candidate_deposit_amount or 0).quantize(Decimal('0.01'))

    raise ValueError('Unsupported pay_type.')


def _deposit_amount_for_pay_type(order, pay_type):
    if pay_type == PaymentOrder.PayType.PUBLISHER_DEPOSIT:
        return Decimal(order.publisher_deposit_amount or 0)
    if pay_type == PaymentOrder.PayType.CANDIDATE_DEPOSIT:
        return Decimal(order.candidate_deposit_amount or 0)
    raise ValueError('Unsupported deposit pay_type.')


def _apply_paid_deposit_locked(*, order, payment_order):
    metadata = {
        'payment_order_id': payment_order.id,
        'out_trade_no': payment_order.out_trade_no,
        'wechat_transaction_id': payment_order.wechat_transaction_id,
        'payment_channel': 'wechat',
    }
    now = timezone.now()

    if payment_order.pay_type == PaymentOrder.PayType.PUBLISHER_DEPOSIT:
        if order.publisher_deposit_paid_at:
            return
        order.publisher_deposit_paid_at = now
        order.status = MatchOrder.Status.AWAITING_CANDIDATE_DEPOSIT
        order.save(update_fields=['publisher_deposit_paid_at', 'status', 'updated_at'])
        _create_unique_ledger(
            order=order,
            user=payment_order.user,
            entry_type=WalletLedger.EntryType.PUBLISHER_DEPOSIT_LOCK,
            amount=payment_order.amount,
            description='Publisher deposit paid via WeChat Pay and locked.',
            metadata=metadata,
        )
        create_system_message(
            recipient=order.publisher_user,
            title='Publisher deposit paid',
            content='Your deposit has been paid through WeChat Pay. Please wait for the candidate deposit.',
        )
        create_system_message(
            recipient=order.candidate_user,
            title='Please pay your deposit',
            content='The publisher deposit has been paid. Please pay your deposit to unlock contact details.',
        )
    elif payment_order.pay_type == PaymentOrder.PayType.CANDIDATE_DEPOSIT:
        if order.candidate_deposit_paid_at:
            return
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
        _create_unique_ledger(
            order=order,
            user=payment_order.user,
            entry_type=WalletLedger.EntryType.CANDIDATE_DEPOSIT_LOCK,
            amount=payment_order.amount,
            description='Candidate deposit paid via WeChat Pay and contact details unlocked.',
            metadata=metadata,
        )
        create_system_message(
            recipient=order.publisher_user,
            title='Contact details unlocked',
            content='Both deposits have been paid. You can now negotiate with the candidate.',
        )
        create_system_message(
            recipient=order.candidate_user,
            title='Contact details unlocked',
            content='Your deposit has been paid and both sides can now see contact details.',
        )
    bump_post_list_cache_version()


def _write_refund_ledger(*, order, payment_order, refund_order):
    if payment_order.pay_type == PaymentOrder.PayType.PUBLISHER_DEPOSIT:
        entry_type = WalletLedger.EntryType.PUBLISHER_DEPOSIT_REFUND
        description = 'Publisher deposit refunded to original WeChat payment channel.'
    elif payment_order.pay_type == PaymentOrder.PayType.CANDIDATE_DEPOSIT:
        entry_type = WalletLedger.EntryType.CANDIDATE_DEPOSIT_REFUND
        description = 'Candidate deposit refunded to original WeChat payment channel.'
    else:
        return

    _create_unique_ledger(
        user=payment_order.user,
        order=order,
        entry_type=entry_type,
        amount=refund_order.amount,
        description=description,
        metadata={
            'refund_channel': 'wechat_original',
            'payment_order_id': payment_order.id,
            'refund_order_id': refund_order.id,
            'out_trade_no': payment_order.out_trade_no,
            'out_refund_no': refund_order.out_refund_no,
            'wechat_refund_id': refund_order.wechat_refund_id,
            'refund_status': refund_order.status,
        },
    )


def _create_unique_ledger(*, user, order, entry_type, amount, description, metadata):
    if WalletLedger.objects.filter(
        order=order,
        entry_type=entry_type,
        metadata__payment_order_id=metadata.get('payment_order_id'),
        metadata__refund_order_id=metadata.get('refund_order_id'),
    ).exists():
        return None
    return create_wallet_ledger(
        user=user,
        order=order,
        entry_type=entry_type,
        amount=amount,
        description=description,
        metadata=metadata,
    )


def _build_out_trade_no(*, order, pay_type):
    prefix = 'PD' if pay_type == PaymentOrder.PayType.PUBLISHER_DEPOSIT else 'CD'
    return f'{prefix}{order.id}{timezone.now():%Y%m%d%H%M%S}{secrets.token_hex(4)}'


def _build_out_refund_no(*, payment_order):
    return f'RF{payment_order.id}{timezone.now():%Y%m%d%H%M%S}{secrets.token_hex(4)}'


def _body_text(body):
    if isinstance(body, bytes):
        return body.decode('utf-8', errors='replace')
    return str(body or '')


def _safe_headers(headers):
    return {str(key): str(value) for key, value in dict(headers).items()}
