from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('payments', '0002_alter_paymentcallbacklog_options_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='paymentorder',
            name='amount_fen',
            field=models.PositiveIntegerField(default=0, verbose_name='金额（分）'),
        ),
        migrations.AddField(
            model_name='refundorder',
            name='amount_fen',
            field=models.PositiveIntegerField(default=0, verbose_name='退款金额（分）'),
        ),
    ]
