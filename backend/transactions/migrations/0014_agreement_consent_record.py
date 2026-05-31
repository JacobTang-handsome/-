from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('transactions', '0013_matchorder_phase2_state_machine_and_status_log'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='AgreementConsentRecord',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('agreement_type', models.CharField(choices=[('anti_fraud_deposit_agreement', '防欺诈保证金协议'), ('info_fee_agreement', '信息服务费协议')], db_index=True, max_length=64, verbose_name='协议类型')),
                ('agreement_version', models.CharField(db_index=True, max_length=20, verbose_name='协议版本')),
                ('agreed_at', models.DateTimeField(db_index=True, verbose_name='同意时间')),
                ('ip_address', models.CharField(blank=True, default='', max_length=64, verbose_name='IP地址')),
                ('user_agent', models.CharField(blank=True, default='', max_length=255, verbose_name='User-Agent')),
                ('scene', models.CharField(blank=True, default='', max_length=64, verbose_name='场景')),
                ('must_scroll_to_bottom', models.BooleanField(default=True, verbose_name='是否要求滚动到底')),
                ('scrolled_to_bottom_at', models.DateTimeField(blank=True, null=True, verbose_name='滚动到底时间')),
                ('checked_agreement_at', models.DateTimeField(blank=True, null=True, verbose_name='勾选时间')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='agreement_consents', to='transactions.matchorder', verbose_name='订单')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='agreement_consents', to=settings.AUTH_USER_MODEL, verbose_name='用户')),
            ],
            options={
                'verbose_name': '协议同意记录',
                'verbose_name_plural': '协议同意记录',
                'db_table': 'transactions_agreement_consent_record',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='agreementconsentrecord',
            index=models.Index(fields=['order', 'user', 'agreement_type'], name='agreeconsent_order_user_type_idx'),
        ),
        migrations.AddIndex(
            model_name='agreementconsentrecord',
            index=models.Index(fields=['agreement_type', '-agreed_at'], name='agreeconsent_type_agreed_idx'),
        ),
    ]
