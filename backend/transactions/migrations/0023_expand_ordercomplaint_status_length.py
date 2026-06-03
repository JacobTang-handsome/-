from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('transactions', '0022_complaint_resolution_statuses'),
    ]

    operations = [
        migrations.AlterField(
            model_name='ordercomplaint',
            name='status',
            field=models.CharField(
                choices=[
                    ('opened', '已创建'),
                    ('waiting_respondent', '待被投诉方回应'),
                    ('under_review', '审核中'),
                    ('resolved_valid', '投诉成立'),
                    ('resolved_invalid', '投诉不成立'),
                    ('resolved_both_fault', '双方均违规'),
                    ('resolved_unable_to_determine', '无法认定'),
                ],
                db_index=True,
                default='opened',
                max_length=32,
                verbose_name='处理状态',
            ),
        ),
    ]
