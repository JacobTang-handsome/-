from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="FileAsset",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("file_key", models.CharField(max_length=512, unique=True)),
                ("file_url", models.URLField(max_length=1024)),
                ("file_type", models.CharField(choices=[("avatar", "Avatar"), ("credential", "Credential"), ("post", "Post"), ("report", "Report")], db_index=True, max_length=32)),
                ("mime_type", models.CharField(blank=True, default="", max_length=128)),
                ("size", models.PositiveBigIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("owner_user", models.ForeignKey(db_index=True, on_delete=django.db.models.deletion.CASCADE, related_name="files", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "db_table": "files",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="fileasset",
            index=models.Index(fields=["owner_user", "file_type"], name="files_owner_type_idx"),
        ),
        migrations.AddIndex(
            model_name="fileasset",
            index=models.Index(fields=["file_type", "-created_at"], name="files_type_created_idx"),
        ),
    ]

