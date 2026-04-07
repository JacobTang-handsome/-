from django.db import migrations, models


def backfill_message_type(apps, schema_editor):
    UserMessage = apps.get_model('interactions', 'UserMessage')
    UserMessage.objects.filter(sender__isnull=True).update(message_type='system')
    UserMessage.objects.filter(sender__isnull=False).update(message_type='user')


class Migration(migrations.Migration):
    dependencies = [
        ('interactions', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='usermessage',
            name='message_type',
            field=models.CharField(
                choices=[('system', '系统消息'), ('user', '用户消息')],
                db_index=True,
                default='system',
                max_length=20,
            ),
        ),
        migrations.RunPython(backfill_message_type, migrations.RunPython.noop),
    ]
