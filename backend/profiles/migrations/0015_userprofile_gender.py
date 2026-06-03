from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("profiles", "0014_email_only_verification_labels"),
    ]

    operations = [
        migrations.AddField(
            model_name="userprofile",
            name="gender",
            field=models.CharField(
                blank=True,
                choices=[("female", "女"), ("male", "男")],
                default="",
                max_length=16,
                verbose_name="性别",
            ),
        ),
        migrations.AddIndex(
            model_name="userprofile",
            index=models.Index(fields=["gender"], name="profile_gender_idx"),
        ),
    ]
