from django.db import migrations, models


def populate_role_from_existing_data(apps, schema_editor):
    CustomUser = apps.get_model('users', 'CustomUser')
    Resume = apps.get_model('profiles', 'Resume')
    UserProfile = apps.get_model('profiles', 'UserProfile')

    teacher_ids = set(Resume.objects.values_list('user_id', flat=True))
    verified_ids = set(UserProfile.objects.filter(is_chsi_verified=True).values_list('user_id', flat=True))
    teacher_ids.update(verified_ids)

    if teacher_ids:
        CustomUser.objects.filter(id__in=teacher_ids).update(role='teacher')
    CustomUser.objects.exclude(id__in=teacher_ids).update(role='employer')


class Migration(migrations.Migration):
    dependencies = [
        ('users', '0002_customuser_blacklist_reason_and_more'),
        ('profiles', '0002_resume_profile_enhancements'),
    ]

    operations = [
        migrations.AddField(
            model_name='customuser',
            name='role',
            field=models.CharField(
                choices=[('teacher', '老师'), ('employer', '雇主方')],
                db_index=True,
                default='employer',
                max_length=20,
            ),
        ),
        migrations.RunPython(populate_role_from_existing_data, migrations.RunPython.noop),
    ]
