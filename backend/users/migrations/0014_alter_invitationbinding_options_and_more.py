import django.db.models.deletion
import users.models
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0013_referralprofile_invitationbinding'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='invitationbinding',
            options={'ordering': ['-created_at'], 'verbose_name': '邀请绑定', 'verbose_name_plural': '邀请绑定'},
        ),
        migrations.AlterModelOptions(
            name='referralprofile',
            options={'ordering': ['-created_at'], 'verbose_name': '邀请资料', 'verbose_name_plural': '邀请资料'},
        ),
        migrations.AlterField(
            model_name='invitationbinding',
            name='created_at',
            field=models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='绑定时间'),
        ),
        migrations.AlterField(
            model_name='invitationbinding',
            name='invite_code',
            field=models.CharField(db_index=True, max_length=24, verbose_name='邀请码'),
        ),
        migrations.AlterField(
            model_name='invitationbinding',
            name='invitee',
            field=models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='invitation_binding', to=settings.AUTH_USER_MODEL, verbose_name='被邀请人'),
        ),
        migrations.AlterField(
            model_name='invitationbinding',
            name='inviter',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='invitation_bindings_sent', to=settings.AUTH_USER_MODEL, verbose_name='邀请人'),
        ),
        migrations.AlterField(
            model_name='invitationbinding',
            name='source',
            field=models.CharField(blank=True, db_index=True, default='mini_program', max_length=40, verbose_name='来源'),
        ),
        migrations.AlterField(
            model_name='referralprofile',
            name='commission_rate',
            field=models.DecimalField(decimal_places=4, default=users.models.default_referral_commission_rate, max_digits=5, verbose_name='奖励比例'),
        ),
        migrations.AlterField(
            model_name='referralprofile',
            name='created_at',
            field=models.DateTimeField(auto_now_add=True, verbose_name='创建时间'),
        ),
        migrations.AlterField(
            model_name='referralprofile',
            name='invite_code',
            field=models.CharField(db_index=True, max_length=24, unique=True, verbose_name='邀请码'),
        ),
        migrations.AlterField(
            model_name='referralprofile',
            name='is_referral_enabled',
            field=models.BooleanField(db_index=True, default=True, verbose_name='启用邀请奖励'),
        ),
        migrations.AlterField(
            model_name='referralprofile',
            name='qrcode_url',
            field=models.URLField(blank=True, default='', verbose_name='小程序码地址'),
        ),
        migrations.AlterField(
            model_name='referralprofile',
            name='updated_at',
            field=models.DateTimeField(auto_now=True, verbose_name='更新时间'),
        ),
        migrations.AlterField(
            model_name='referralprofile',
            name='user',
            field=models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='referral_profile', to=settings.AUTH_USER_MODEL, verbose_name='用户'),
        ),
    ]

