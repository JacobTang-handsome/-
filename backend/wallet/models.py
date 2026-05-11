from django.conf import settings
from django.db import models


class Wallet(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wallet',
        verbose_name='用户',
    )
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='余额')
    frozen_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name='冻结余额')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'wallet_wallet'
        verbose_name = '钱包'
        verbose_name_plural = '钱包'

    def __str__(self):
        return f'钱包({self.user_id})={self.balance}'
