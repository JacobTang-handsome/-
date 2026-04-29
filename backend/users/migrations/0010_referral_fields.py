import secrets

from django.db import migrations, models
import django.db.models.deletion


def backfill_invite_codes(apps, schema_editor):
    CustomUser = apps.get_model('users', 'CustomUser')
    used_codes = set(CustomUser.objects.exclude(invite_code__isnull=True).values_list('invite_code', flat=True))
    for user in CustomUser.objects.filter(invite_code__isnull=True).order_by('id'):
        code = secrets.token_urlsafe(9).replace('-', '').replace('_', '')[:10]
        while code in used_codes:
            code = secrets.token_urlsafe(9).replace('-', '').replace('_', '')[:10]
        used_codes.add(code)
        user.invite_code = code
        user.save(update_fields=['invite_code'])


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0009_platformsettings_userloginbinding_phoneverificationcode'),
    ]

    operations = [
        migrations.AddField(
            model_name='customuser',
            name='invite_code',
            field=models.CharField(blank=True, db_index=True, max_length=24, null=True, unique=True, verbose_name='邀请码'),
        ),
        migrations.AddField(
            model_name='customuser',
            name='referred_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='被邀请时间'),
        ),
        migrations.AddField(
            model_name='customuser',
            name='referred_by',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='referred_users', to='users.customuser', verbose_name='邀请人'),
        ),
        migrations.RunPython(backfill_invite_codes, migrations.RunPython.noop),
    ]
