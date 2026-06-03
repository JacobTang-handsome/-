from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0017_usercoupon'),
        ('payments', '0003_paymentorder_amount_fen_refundorder_amount_fen'),
    ]

    operations = [
        migrations.AddField(
            model_name='paymentorder',
            name='coupon',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='payment_orders', to='users.usercoupon', verbose_name='优惠券'),
        ),
        migrations.AddField(
            model_name='paymentorder',
            name='discount_amount',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=10, verbose_name='优惠减免金额（元）'),
        ),
        migrations.AddField(
            model_name='paymentorder',
            name='discount_amount_fen',
            field=models.PositiveIntegerField(default=0, verbose_name='优惠减免金额（分）'),
        ),
        migrations.AddField(
            model_name='paymentorder',
            name='discount_rate',
            field=models.DecimalField(decimal_places=2, default=1, max_digits=4, verbose_name='折后支付比例'),
        ),
        migrations.AddField(
            model_name='paymentorder',
            name='original_amount',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=10, verbose_name='原始金额（元）'),
        ),
        migrations.AddField(
            model_name='paymentorder',
            name='original_amount_fen',
            field=models.PositiveIntegerField(default=0, verbose_name='原始金额（分）'),
        ),
    ]
