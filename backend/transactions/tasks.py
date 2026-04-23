from celery import shared_task

from .services import finalize_expired_orders


@shared_task(name='transactions.finalize_expired_orders')
def finalize_expired_orders_task():
    finalize_expired_orders()
