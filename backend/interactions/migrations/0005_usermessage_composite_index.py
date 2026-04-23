from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('interactions', '0004_alter_favorite_options_alter_unlockrecord_options_and_more'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='usermessage',
            index=models.Index(
                fields=['recipient', 'message_type', 'is_read', '-created_at'],
                name='usermsg_rec_type_read_idx',
            ),
        ),
    ]
