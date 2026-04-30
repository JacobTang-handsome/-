from celery import shared_task

from .services import finalize_expired_orders, release_pending_referral_rewards


@shared_task(name='transactions.finalize_expired_orders')
def finalize_expired_orders_task():
    finalize_expired_orders()


@shared_task(name='transactions.release_pending_referral_rewards')
def release_pending_referral_rewards_task():
    return release_pending_referral_rewards()
