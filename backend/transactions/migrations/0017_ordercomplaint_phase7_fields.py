from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('transactions', '0016_matchorder_amount_fen'),
    ]

    operations = [
        migrations.AddField(
            model_name='ordercomplaint',
            name='respondent_reply',
            field=models.TextField(blank=True, default='', verbose_name='被投诉方回应'),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='respondent_replied_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='被投诉方回应时间'),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='respondent_deadline_at',
            field=models.DateTimeField(blank=True, db_index=True, null=True, verbose_name='被投诉方回应截止时间'),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='review_started_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='审核开始时间'),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='review_deadline_at',
            field=models.DateTimeField(blank=True, db_index=True, null=True, verbose_name='审核截止时间'),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='review_extended_once',
            field=models.BooleanField(default=False, verbose_name='是否已延期一次'),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='review_extended_until',
            field=models.DateTimeField(blank=True, null=True, verbose_name='延期截止时间'),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='resolution',
            field=models.CharField(blank=True, default='', max_length=64, verbose_name='处理结论'),
        ),
        migrations.AddField(
            model_name='ordercomplaint',
            name='resolved_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='结案时间'),
        ),
        migrations.AlterField(
            model_name='ordercomplaint',
            name='status',
            field=models.CharField(
                max_length=20,
                db_index=True,
                default='opened',
                choices=[
                    ('opened', '已创建'),
                    ('waiting_respondent', '待被投诉方回应'),
                    ('under_review', '审核中'),
                    ('resolved_valid', '投诉成立'),
                    ('resolved_invalid', '投诉不成立'),
                ],
                verbose_name='处理状态',
            ),
        ),
    ]
