from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('transactions', '0018_phase8_appeal_and_restriction'),
    ]

    operations = [
        migrations.AddField(
            model_name='matchorder',
            name='candidate_result_feedback',
            field=models.CharField(blank=True, db_index=True, default='', max_length=20),
        ),
        migrations.AddField(
            model_name='matchorder',
            name='candidate_result_feedback_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='matchorder',
            name='publisher_result_feedback',
            field=models.CharField(blank=True, db_index=True, default='', max_length=20),
        ),
        migrations.AddField(
            model_name='matchorder',
            name='publisher_result_feedback_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
