from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('payments', '0003_paymentorder_amount_fen_refundorder_amount_fen'),
        ('transactions', '0023_expand_ordercomplaint_status_length'),
        ('users', '0016_rename_legacy_verification_mode_label'),
    ]

    operations = [
        migrations.CreateModel(
            name='UserCoupon',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('coupon_kind', models.CharField(choices=[('free', '全免券'), ('half', '五折券'), ('twenty_off', '八折券')], db_index=True, max_length=24, verbose_name='券种')),
                ('title', models.CharField(default='', max_length=80, verbose_name='券标题')),
                ('discount_rate', models.DecimalField(decimal_places=2, max_digits=4, verbose_name='支付比例')),
                ('scope', models.CharField(choices=[('info_fee', '信息服务费')], db_index=True, default='info_fee', max_length=20, verbose_name='适用范围')),
                ('status', models.CharField(choices=[('unused', '未使用'), ('locked', '已锁定'), ('used', '已使用'), ('expired', '已过期'), ('revoked', '已作废')], db_index=True, default='unused', max_length=20, verbose_name='状态')),
                ('source_type', models.CharField(choices=[('system_first_100_free', '历史前100全免券'), ('referral_bind_inviter_20off', '邀请人绑定八折券'), ('referral_bind_invitee_50off', '被邀请人绑定五折券'), ('referral_first_order_inviter_50off', '邀请人首单成交五折券'), ('admin_grant', '后台派券')], db_index=True, max_length=50, verbose_name='来源类型')),
                ('source_ref', models.CharField(default='', max_length=80, verbose_name='来源幂等标识')),
                ('grant_note', models.CharField(blank=True, default='', max_length=255, verbose_name='发放备注')),
                ('issued_at', models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='发放时间')),
                ('valid_from', models.DateTimeField(db_index=True, verbose_name='生效时间')),
                ('expires_at', models.DateTimeField(db_index=True, verbose_name='过期时间')),
                ('used_at', models.DateTimeField(blank=True, null=True, verbose_name='使用时间')),
                ('revoked_at', models.DateTimeField(blank=True, null=True, verbose_name='作废时间')),
                ('locked_at', models.DateTimeField(blank=True, null=True, verbose_name='锁定时间')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
                ('applied_order', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='applied_coupons', to='transactions.matchorder', verbose_name='使用订单')),
                ('applied_payment_order', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='applied_coupons', to='payments.paymentorder', verbose_name='关联支付单')),
                ('related_invitee', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='coupon_related_invitee_set', to='users.customuser', verbose_name='关联被邀请人')),
                ('related_inviter', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='coupon_related_inviter_set', to='users.customuser', verbose_name='关联邀请人')),
                ('related_order', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='coupon_records', to='transactions.matchorder', verbose_name='关联订单')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='coupons', to='users.customuser', verbose_name='用户')),
            ],
            options={
                'verbose_name': '用户优惠券',
                'verbose_name_plural': '用户优惠券',
                'db_table': 'users_user_coupon',
                'ordering': ['-issued_at', '-id'],
            },
        ),
        migrations.AddIndex(
            model_name='usercoupon',
            index=models.Index(fields=['user', 'status', 'expires_at'], name='usercoupon_user_status_exp'),
        ),
        migrations.AddIndex(
            model_name='usercoupon',
            index=models.Index(fields=['scope', 'status', 'expires_at'], name='usercoupon_scope_status_exp'),
        ),
        migrations.AddConstraint(
            model_name='usercoupon',
            constraint=models.UniqueConstraint(fields=('user', 'source_type', 'source_ref'), name='uniq_user_coupon_source_ref'),
        ),
    ]
