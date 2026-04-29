from decimal import Decimal

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('users', '0010_referral_fields'),
        ('transactions', '0006_scaling_indexes'),
    ]

    operations = [
        migrations.AlterField(
            model_name='walletledger',
            name='entry_type',
            field=models.CharField(
                choices=[
                    ('publisher_deposit_lock', '发布方押金锁定'),
                    ('candidate_deposit_lock', '接单方押金锁定'),
                    ('publisher_deposit_refund', '发布方押金退回'),
                    ('candidate_deposit_refund', '接单方押金退回'),
                    ('candidate_deposit_burn', '接单方押金扣除'),
                    ('platform_info_fee_income', '平台信息费收入'),
                    ('report_bounty_reward', '举报奖励'),
                    ('referral_reward', '推荐奖励'),
                    ('platform_penalty_income', '平台罚没收入'),
                    ('manual_adjustment', '人工调账'),
                ],
                db_index=True,
                max_length=40,
                verbose_name='流水类型',
            ),
        ),
        migrations.CreateModel(
            name='ReferralReward',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('info_fee_amount', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='信息服务费')),
                ('reward_rate', models.DecimalField(decimal_places=4, default=Decimal('0.3'), max_digits=5, verbose_name='奖励比例')),
                ('reward_amount', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='奖励金额')),
                ('status', models.CharField(choices=[('issued', '已发放'), ('cancelled', '已取消')], db_index=True, default='issued', max_length=20, verbose_name='状态')),
                ('issued_at', models.DateTimeField(blank=True, db_index=True, null=True, verbose_name='发放时间')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
                ('invitee', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='referral_reward', to=settings.AUTH_USER_MODEL, verbose_name='被邀请人')),
                ('inviter', models.ForeignKey(db_index=True, on_delete=django.db.models.deletion.CASCADE, related_name='referral_rewards', to=settings.AUTH_USER_MODEL, verbose_name='邀请人')),
                ('order', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='referral_reward', to='transactions.matchorder', verbose_name='关联订单')),
            ],
            options={
                'verbose_name': '推荐奖励',
                'verbose_name_plural': '推荐奖励',
                'db_table': 'transactions_referral_reward',
                'ordering': ['-created_at'],
            },
        ),
    ]
