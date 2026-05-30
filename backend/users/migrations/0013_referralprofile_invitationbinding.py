from decimal import Decimal

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def create_referral_profiles_and_bindings(apps, schema_editor):
    CustomUser = apps.get_model('users', 'CustomUser')
    ReferralProfile = apps.get_model('users', 'ReferralProfile')
    InvitationBinding = apps.get_model('users', 'InvitationBinding')
    default_rate = Decimal(str(getattr(settings, 'REFERRAL_DEFAULT_COMMISSION_RATE', '0.20')))

    for user in CustomUser.objects.all().order_by('id'):
        code = user.invite_code or f'U{user.id}'
        profile, _ = ReferralProfile.objects.get_or_create(
            user_id=user.id,
            defaults={
                'invite_code': code,
                'commission_rate': default_rate,
                'is_referral_enabled': True,
            },
        )
        if user.invite_code != profile.invite_code:
            user.invite_code = profile.invite_code
            user.save(update_fields=['invite_code'])

    for user in CustomUser.objects.exclude(referred_by_id__isnull=True).order_by('id'):
        inviter_profile = ReferralProfile.objects.filter(user_id=user.referred_by_id).first()
        invite_code = inviter_profile.invite_code if inviter_profile else ''
        InvitationBinding.objects.get_or_create(
            invitee_id=user.id,
            defaults={
                'inviter_id': user.referred_by_id,
                'invite_code': invite_code or user.invite_code or '',
                'source': 'legacy',
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0012_mediaauditrecord'),
    ]

    operations = [
        migrations.CreateModel(
            name='ReferralProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('invite_code', models.CharField(max_length=24, unique=True, db_index=True, verbose_name='邀请码')),
                ('qrcode_url', models.URLField(blank=True, default='', verbose_name='小程序码地址')),
                ('commission_rate', models.DecimalField(decimal_places=4, default=Decimal('0.20'), max_digits=5, verbose_name='奖励比例')),
                ('is_referral_enabled', models.BooleanField(default=True, db_index=True, verbose_name='启用邀请奖励')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='更新时间')),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='referral_profile', to=settings.AUTH_USER_MODEL, verbose_name='用户')),
            ],
            options={
                'verbose_name': '邀请资料',
                'verbose_name_plural': '邀请资料',
                'db_table': 'users_referral_profile',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='InvitationBinding',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('invite_code', models.CharField(max_length=24, db_index=True, verbose_name='邀请码')),
                ('source', models.CharField(blank=True, db_index=True, default='mini_program', max_length=40, verbose_name='来源')),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='绑定时间')),
                ('invitee', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='invitation_binding', to=settings.AUTH_USER_MODEL, verbose_name='被邀请人')),
                ('inviter', models.ForeignKey(db_index=True, on_delete=django.db.models.deletion.CASCADE, related_name='invitation_bindings_sent', to=settings.AUTH_USER_MODEL, verbose_name='邀请人')),
            ],
            options={
                'verbose_name': '邀请绑定',
                'verbose_name_plural': '邀请绑定',
                'db_table': 'users_invitation_binding',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddConstraint(
            model_name='invitationbinding',
            constraint=models.CheckConstraint(check=models.Q(('inviter', models.F('invitee')), _negated=True), name='invitation_no_self_invite'),
        ),
        migrations.RunPython(create_referral_profiles_and_bindings, migrations.RunPython.noop),
    ]
