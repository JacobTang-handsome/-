from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('posts', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='post',
            name='post_type',
            field=models.CharField(
                choices=[('parent', '雇主方找老师'), ('student', '老师找雇主方')],
                db_index=True,
                max_length=20,
            ),
        ),
    ]
