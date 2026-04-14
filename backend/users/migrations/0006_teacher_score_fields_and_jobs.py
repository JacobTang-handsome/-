from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0005_customuser_teacher_freeze_fields'),
    ]

    operations = [
        migrations.AddField(
            model_name='customuser',
            name='auth_weight_score',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=6),
        ),
        migrations.AddField(
            model_name='customuser',
            name='failed_order_count',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='customuser',
            name='profile_weight_score',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=6),
        ),
        migrations.AddField(
            model_name='customuser',
            name='rating_score_ratio',
            field=models.DecimalField(decimal_places=4, default=0, max_digits=5),
        ),
        migrations.AddField(
            model_name='customuser',
            name='response_weight_score',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=6),
        ),
        migrations.AddField(
            model_name='customuser',
            name='success_order_count',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='customuser',
            name='total_score',
            field=models.DecimalField(db_index=True, decimal_places=2, default=0, max_digits=10),
        ),
        migrations.CreateModel(
            name='TeacherScoreRefreshJob',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('pending', '待处理'), ('processing', '处理中'), ('completed', '已完成'), ('failed', '失败')], db_index=True, default='pending', max_length=20)),
                ('trigger_reason', models.CharField(db_index=True, default='unknown', max_length=50)),
                ('scheduled_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('started_at', models.DateTimeField(blank=True, null=True)),
                ('finished_at', models.DateTimeField(blank=True, null=True)),
                ('attempts', models.PositiveIntegerField(default=0)),
                ('teacher_user', models.ForeignKey(on_delete=models.deletion.CASCADE, related_name='teacher_score_refresh_jobs', to='users.customuser')),
            ],
            options={
                'db_table': 'users_teacher_score_refresh_job',
                'ordering': ['scheduled_at', 'id'],
            },
        ),
        migrations.AddConstraint(
            model_name='teacherscorerefreshjob',
            constraint=models.UniqueConstraint(condition=Q(('status__in', ['pending', 'processing'])), fields=('teacher_user',), name='uniq_open_teacher_score_job'),
        ),
    ]
