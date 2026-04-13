from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0003_add_role_field"),
    ]

    operations = [
        migrations.AddField(
            model_name="customuser",
            name="is_demo",
            field=models.BooleanField(db_index=True, default=False),
        ),
    ]
