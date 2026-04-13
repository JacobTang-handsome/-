from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('profiles', '0002_resume_profile_enhancements'),
    ]

    operations = [
        migrations.AddField(
            model_name='userprofile',
            name='employer_budget_note',
            field=models.CharField(blank=True, default='', max_length=120),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='employer_requirements',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='employer_student_grade',
            field=models.CharField(blank=True, default='', max_length=120),
        ),
        migrations.AddField(
            model_name='userprofile',
            name='employer_target_subject',
            field=models.CharField(blank=True, default='', max_length=120),
        ),
    ]
