from decimal import Decimal

from django.db import migrations, models


def backfill_referral_reward_fields(apps, schema_editor):
    ReferralReward = apps.get_model('transactions', 'ReferralReward')
    for reward in ReferralReward.objects.all().iterator():
        update_fields = []
        if not reward.reward_base_amount:
            reward.reward_base_amount = reward.info_fee_amount
            update_fields.append('reward_base_amount')
        if not reward.commission_rate:
            reward.commission_rate = reward.reward_rate
            update_fields.append('commission_rate')
        if reward.status == 'pending':
            reward.status = 'frozen'
            update_fields.append('status')
        if update_fields:
            reward.save(update_fields=update_fields)


class Migration(migrations.Migration):

    dependencies = [
        ('transactions', '0010_matchorder_matchord_pub_created_idx_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='referralreward',
            name='reward_base_amount',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=10, verbose_name='奖励计算基数'),
        ),
        migrations.AddField(
            model_name='referralreward',
            name='commission_rate',
            field=models.DecimalField(decimal_places=4, default=Decimal('0.20'), max_digits=5, verbose_name='固化奖励比例'),
        ),
        migrations.AddField(
            model_name='referralreward',
            name='settled_at',
            field=models.DateTimeField(blank=True, db_index=True, null=True, verbose_name='结算时间'),
        ),
        migrations.AddField(
            model_name='referralreward',
            name='reason',
            field=models.TextField(blank=True, default='', verbose_name='状态原因'),
        ),
        migrations.AlterField(
            model_name='referralreward',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', '待解冻'),
                    ('frozen', '冻结中'),
                    ('available', '可用'),
                    ('cancelled', '已取消'),
                    ('paid', '已发放'),
                    ('reversed', '已冲正'),
                ],
                db_index=True,
                default='pending',
                max_length=20,
                verbose_name='状态',
            ),
        ),
        migrations.RunPython(backfill_referral_reward_fields, migrations.RunPython.noop),
    ]
