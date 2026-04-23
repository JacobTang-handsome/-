from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('posts', '0005_post_goal_text_post_location_text_and_more'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='post',
            index=models.Index(
                fields=['review_status', 'is_active', 'post_type', '-created_at'],
                name='post_rev_act_type_created',
            ),
        ),
        migrations.AddIndex(
            model_name='post',
            index=models.Index(fields=['author', '-created_at'], name='post_author_created_idx'),
        ),
    ]
