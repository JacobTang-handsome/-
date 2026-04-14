from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0004_customuser_is_demo'),
    ]

    operations = [
        migrations.AddField(
            model_name='customuser',
            name='teacher_failure_streak',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='customuser',
            name='teacher_freeze_reason',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AddField(
            model_name='customuser',
            name='teacher_freeze_until',
            field=models.DateTimeField(blank=True, db_index=True, null=True),
        ),
    ]
