# Generated manually to transfer model state from tutors to domain apps.

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ('profiles', '0001_initial'),
        ('posts', '0001_initial'),
        ('interactions', '0001_initial'),
        ('tutors', '0003_favorite_resume_usermessage_and_more'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.DeleteModel(name='Favorite'),
                migrations.DeleteModel(name='Resume'),
                migrations.DeleteModel(name='UnlockRecord'),
                migrations.DeleteModel(name='UserMessage'),
                migrations.DeleteModel(name='Post'),
                migrations.DeleteModel(name='UserProfile'),
            ],
        ),
    ]
