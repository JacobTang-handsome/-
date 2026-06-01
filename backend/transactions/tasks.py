from celery import shared_task

from payments.services import sync_processing_refunds
from .decision_dispatch import retry_pending_decision_notices

from .services import (
    auto_complete_protection_orders,
    finalize_expired_orders,
    process_complaint_response_timeouts,
    process_payment_timeout_orders,
    release_pending_referral_rewards,
)


@shared_task(name='transactions.finalize_expired_orders')
def finalize_expired_orders_task():
    finalize_expired_orders()


@shared_task(name='transactions.release_pending_referral_rewards')
def release_pending_referral_rewards_task():
    return release_pending_referral_rewards()


@shared_task(name='transactions.process_payment_timeout_orders')
def process_payment_timeout_orders_task():
    return process_payment_timeout_orders()


@shared_task(name='transactions.auto_complete_protection_orders')
def auto_complete_protection_orders_task():
    return auto_complete_protection_orders()


@shared_task(name='transactions.sync_processing_refunds')
def sync_processing_refunds_task():
    return sync_processing_refunds()


@shared_task(name='transactions.retry_pending_decision_notices')
def retry_pending_decision_notices_task():
    return retry_pending_decision_notices()


@shared_task(name='transactions.process_complaint_response_timeouts')
def process_complaint_response_timeouts_task():
    return process_complaint_response_timeouts()
