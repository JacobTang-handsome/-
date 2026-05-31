from decimal import Decimal

from django.db import migrations, models


def backfill_match_order_fen(apps, schema_editor):
    MatchOrder = apps.get_model('transactions', 'MatchOrder')
    for item in MatchOrder.objects.all().only('id', 'publisher_deposit_amount', 'candidate_deposit_amount', 'info_fee_amount'):
        pub = Decimal(str(item.publisher_deposit_amount or 0))
        cand = Decimal(str(item.candidate_deposit_amount or 0))
        info = Decimal(str(item.info_fee_amount or 0))
        item.publisher_deposit_amount_fen = int((pub * Decimal('100')).quantize(Decimal('1')))
        item.candidate_deposit_amount_fen = int((cand * Decimal('100')).quantize(Decimal('1')))
        item.info_fee_amount_fen = int((info * Decimal('100')).quantize(Decimal('1')))
        item.save(update_fields=['publisher_deposit_amount_fen', 'candidate_deposit_amount_fen', 'info_fee_amount_fen'])


class Migration(migrations.Migration):

    dependencies = [
        ('transactions', '0015_violation_decision_notice'),
    ]

    operations = [
        migrations.AddField(
            model_name='matchorder',
            name='publisher_deposit_amount_fen',
            field=models.PositiveIntegerField(default=0, verbose_name='发布方防欺诈保证金（分）'),
        ),
        migrations.AddField(
            model_name='matchorder',
            name='candidate_deposit_amount_fen',
            field=models.PositiveIntegerField(default=0, verbose_name='浏览方防欺诈保证金（分）'),
        ),
        migrations.AddField(
            model_name='matchorder',
            name='info_fee_amount_fen',
            field=models.PositiveIntegerField(default=2990, verbose_name='信息服务费（分）'),
        ),
        migrations.RunPython(backfill_match_order_fen, migrations.RunPython.noop),
    ]
