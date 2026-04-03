"""
资金与核心资产变更：使用 transaction.atomic + select_for_update 避免并发与脏读。
列表查询涉及外键时优先 select_related / prefetch_related 避免 N+1。
"""
from decimal import Decimal

from django.db import transaction

from .models import Wallet


@transaction.atomic
def transfer_between_users(from_user_id: int, to_user_id: int, amount) -> None:
    """
    示例：用户间划转余额。按 user_id 排序加锁，降低死锁概率。
    """
    amount = Decimal(str(amount))
    if amount <= 0:
        raise ValueError('金额必须大于 0')
    if from_user_id == to_user_id:
        raise ValueError('转出与转入不能为同一用户')

    first, second = sorted([from_user_id, to_user_id])
    w_first = Wallet.objects.select_for_update().get(user_id=first)
    w_second = Wallet.objects.select_for_update().get(user_id=second)
    wallets = {first: w_first, second: w_second}
    w_from = wallets[from_user_id]
    w_to = wallets[to_user_id]

    if w_from.balance < amount:
        raise ValueError('余额不足')

    w_from.balance -= amount
    w_to.balance += amount
    w_from.save(update_fields=['balance', 'updated_at'])
    w_to.save(update_fields=['balance', 'updated_at'])
