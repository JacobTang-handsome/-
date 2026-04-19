from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('posts', '0002_alter_post_post_type'),
    ]

    operations = [
        migrations.AddField(
            model_name='post',
            name='review_note',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AddField(
            model_name='post',
            name='review_status',
            field=models.CharField(
                choices=[
                    ('pending_review', '待审核'),
                    ('approved', '已通过'),
                    ('rejected', '已驳回'),
                    ('removed', '已下架'),
                ],
                db_index=True,
                default='pending_review',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='post',
            name='reviewed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
