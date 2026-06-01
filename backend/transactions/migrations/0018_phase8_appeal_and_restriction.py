from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('transactions', '0017_ordercomplaint_phase7_fields'),
    ]

    operations = [
        migrations.AddField(
            model_name='ordercomplaint',
            name='appeal_admin_reply',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='appeal_count',
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='appeal_evidence_urls',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='appeal_reason',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='appeal_resolved_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='appeal_status',
            field=models.CharField(choices=[('none', 'none'), ('pending', 'pending'), ('resolved_upheld', 'resolved_upheld'), ('resolved_reversed', 'resolved_reversed')], db_index=True, default='none', max_length=24),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='appeal_submitted_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='penalty_finalized_at',
            field=models.DateTimeField(blank=True, db_index=True, null=True),
        ),
        migrations.CreateModel(
            name='AccountRestriction',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('restriction_type', models.CharField(choices=[('warning', 'warning'), ('contact_limit', 'contact_limit'), ('publish_limit', 'publish_limit'), ('exposure_downgrade', 'exposure_downgrade'), ('suspended', 'suspended'), ('banned', 'banned')], db_index=True, max_length=32)),
                ('source_type', models.CharField(choices=[('complaint', 'complaint'), ('report', 'report'), ('manual', 'manual'), ('system', 'system')], db_index=True, default='system', max_length=20)),
                ('reason', models.CharField(blank=True, default='', max_length=255)),
                ('metadata', models.JSONField(blank=True, default=dict)),
                ('active', models.BooleanField(db_index=True, default=True)),
                ('starts_at', models.DateTimeField(auto_now_add=True)),
                ('ends_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('complaint', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='account_restrictions', to='transactions.ordercomplaint')),
                ('order', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='account_restrictions', to='transactions.matchorder')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='account_restrictions', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'transactions_account_restriction',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='accountrestriction',
            index=models.Index(fields=['user', 'active'], name='acctrestr_user_active_idx'),
        ),
        migrations.AddIndex(
            model_name='accountrestriction',
            index=models.Index(fields=['restriction_type', 'active'], name='acctrestr_type_active_idx'),
        ),
    ]
