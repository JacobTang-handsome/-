from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('profiles', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='userprofile',
            name='location_text',
            field=models.CharField(blank=True, default='', max_length=120),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='chsi_verified_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='chsi_result_payload',
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddField(
            model_name='resume',
            name='subject_tags',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name='resume',
            name='teaching_cases',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='resume',
            name='teaching_years',
            field=models.PositiveIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='resume',
            name='personality_traits',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AddField(
            model_name='resume',
            name='hobbies',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AddField(
            model_name='resume',
            name='education_proof_url',
            field=models.URLField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='resume',
            name='chsi_verification_status',
            field=models.CharField(
                choices=[
                    ('not_submitted', '未提交'),
                    ('pending', '审核中'),
                    ('verified', '已认证'),
                    ('rejected', '未通过'),
                ],
                db_index=True,
                default='not_submitted',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='resume',
            name='chsi_verification_note',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AddField(
            model_name='resume',
            name='chsi_last_verified_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='resume',
            name='chsi_payload',
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
