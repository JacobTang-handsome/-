# Generated manually for first-pass risk controls.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0010_referral_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="customuser",
            name="manual_review_required",
            field=models.BooleanField(default=False, db_index=True, verbose_name="需要人工审核"),
        ),
        migrations.AddField(
            model_name="customuser",
            name="manual_review_reason",
            field=models.CharField(blank=True, default="", max_length=255, verbose_name="人工审核原因"),
        ),
    ]
