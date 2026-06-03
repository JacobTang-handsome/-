from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("profiles", "0011_remove_userprofile_location_address_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="userprofile",
            name="employer_identity",
            field=models.CharField(
                blank=True,
                choices=[("parent", "家长"), ("student", "学生")],
                default="",
                max_length=20,
                verbose_name="家长/学生身份",
            ),
        ),
    ]
