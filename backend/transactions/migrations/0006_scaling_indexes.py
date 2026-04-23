from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('transactions', '0005_alter_contactunlock_options_alter_hireintent_options_and_more'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='hireintent',
            index=models.Index(
                fields=['post', 'candidate_user', 'status'],
                name='hireintent_post_user_status',
            ),
        ),
        migrations.AddIndex(
            model_name='matchorder',
            index=models.Index(fields=['post', 'status'], name='matchord_post_status_idx'),
        ),
        migrations.AddIndex(
            model_name='matchorder',
            index=models.Index(fields=['publisher_user', 'status'], name='matchord_pub_status_idx'),
        ),
        migrations.AddIndex(
            model_name='matchorder',
            index=models.Index(fields=['candidate_user', 'status'], name='matchord_cand_status_idx'),
        ),
        migrations.AddIndex(
            model_name='verifiedreview',
            index=models.Index(fields=['reviewee', 'is_verified'], name='verireview_user_valid_idx'),
        ),
        migrations.AddIndex(
            model_name='orderreport',
            index=models.Index(fields=['reported_user', 'status'], name='ordreport_user_status_idx'),
        ),
    ]
