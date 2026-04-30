# Generated manually for the payments app.

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('transactions', '0008_ordercomplaint_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='PaymentCallbackLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('event_type', models.CharField(choices=[('payment_notify', 'Payment notify'), ('refund_notify', 'Refund notify')], db_index=True, max_length=32)),
                ('out_trade_no', models.CharField(blank=True, db_index=True, default='', max_length=64)),
                ('out_refund_no', models.CharField(blank=True, db_index=True, default='', max_length=64)),
                ('raw_body', models.TextField(blank=True, default='')),
                ('headers', models.JSONField(blank=True, default=dict)),
                ('processed', models.BooleanField(db_index=True, default=False)),
                ('error_message', models.TextField(blank=True, default='')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'db_table': 'payments_callback_log',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='PaymentOrder',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('out_trade_no', models.CharField(db_index=True, max_length=64, unique=True)),
                ('wechat_transaction_id', models.CharField(blank=True, default='', max_length=128)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=10)),
                ('pay_type', models.CharField(choices=[('publisher_deposit', 'Publisher deposit'), ('candidate_deposit', 'Candidate deposit'), ('info_fee', 'Info fee')], db_index=True, max_length=32)),
                ('status', models.CharField(choices=[('pending', 'Pending'), ('paid', 'Paid'), ('closed', 'Closed'), ('failed', 'Failed')], db_index=True, default='pending', max_length=20)),
                ('paid_at', models.DateTimeField(blank=True, null=True)),
                ('raw_notify', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('match_order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='payment_orders', to='transactions.matchorder')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='payment_orders', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'db_table': 'payments_payment_order',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='RefundOrder',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('out_refund_no', models.CharField(db_index=True, max_length=64, unique=True)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=10)),
                ('status', models.CharField(choices=[('pending', 'Pending'), ('processing', 'Processing'), ('success', 'Success'), ('failed', 'Failed')], db_index=True, default='pending', max_length=20)),
                ('wechat_refund_id', models.CharField(blank=True, default='', max_length=128)),
                ('raw_notify', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('payment_order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='refund_orders', to='payments.paymentorder')),
            ],
            options={
                'db_table': 'payments_refund_order',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='paymentorder',
            index=models.Index(fields=['match_order', 'pay_type', 'status'], name='payord_order_type_status'),
        ),
        migrations.AddIndex(
            model_name='paymentorder',
            index=models.Index(fields=['user', 'status'], name='payord_user_status'),
        ),
        migrations.AddIndex(
            model_name='refundorder',
            index=models.Index(fields=['payment_order', 'status'], name='refund_payment_status'),
        ),
    ]
