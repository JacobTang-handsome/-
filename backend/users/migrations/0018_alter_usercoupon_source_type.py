from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0017_usercoupon'),
    ]

    operations = [
        migrations.AlterField(
            model_name='usercoupon',
            name='source_type',
            field=models.CharField(
                choices=[
                    ('system_first_100_free', '历史前100全免券'),
                    ('launch_first_100_free', '上线后前100新用户全免券'),
                    ('referral_bind_inviter_20off', '邀请人绑定八折券'),
                    ('referral_bind_invitee_50off', '被邀请人绑定五折券'),
                    ('referral_first_order_inviter_50off', '邀请人首单成交五折券'),
                    ('admin_grant', '后台派券'),
                ],
                db_index=True,
                max_length=50,
                verbose_name='来源类型',
            ),
        ),
    ]
