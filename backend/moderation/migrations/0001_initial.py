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
            name="ModerationRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("content_type", models.CharField(db_index=True, max_length=64)),
                ("object_id", models.CharField(blank=True, db_index=True, default="", max_length=64)),
                ("raw_text", models.TextField(blank=True, default="")),
                ("normalized_text", models.TextField(blank=True, default="")),
                ("result", models.CharField(choices=[("pass", "Pass"), ("review", "Review"), ("block", "Block")], db_index=True, max_length=12)),
                ("risk_level", models.CharField(choices=[("low", "Low"), ("medium", "Medium"), ("high", "High")], db_index=True, default="low", max_length=12)),
                ("risk_score_delta", models.IntegerField(default=0)),
                ("risk_tags", models.JSONField(blank=True, default=list)),
                ("matched_rules", models.JSONField(blank=True, default=list)),
                ("matched_keywords", models.JSONField(blank=True, default=list)),
                ("contact_type", models.CharField(blank=True, db_index=True, default="", max_length=32)),
                ("contact_leakage", models.BooleanField(db_index=True, default=False)),
                ("content_violation", models.BooleanField(db_index=True, default=False)),
                ("reason", models.CharField(blank=True, default="", max_length=255)),
                ("message", models.CharField(blank=True, default="", max_length=255)),
                ("manual_status", models.CharField(choices=[("none", "None"), ("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected"), ("false_positive", "False positive")], db_index=True, default="none", max_length=20)),
                ("manual_note", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("manual_reviewer", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="moderation_reviews", to=settings.AUTH_USER_MODEL)),
                ("user", models.ForeignKey(blank=True, db_index=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="moderation_records", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "db_table": "moderation_record",
                "ordering": ["-created_at", "-id"],
            },
        ),
        migrations.CreateModel(
            name="ModerationWhitelist",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("whitelist_type", models.CharField(choices=[("domain", "Domain"), ("url", "URL"), ("keyword", "Keyword"), ("email_domain", "Email domain")], db_index=True, max_length=24)),
                ("value", models.CharField(db_index=True, max_length=255)),
                ("content_type", models.CharField(blank=True, db_index=True, default="", max_length=64)),
                ("note", models.CharField(blank=True, default="", max_length=255)),
                ("is_active", models.BooleanField(db_index=True, default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "db_table": "moderation_whitelist",
            },
        ),
        migrations.CreateModel(
            name="UserRiskProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("score", models.IntegerField(db_index=True, default=0)),
                ("level", models.CharField(choices=[("normal", "Normal"), ("low", "Low"), ("medium", "Medium"), ("high", "High")], db_index=True, default="normal", max_length=16)),
                ("violation_count", models.PositiveIntegerField(default=0)),
                ("review_count", models.PositiveIntegerField(default=0)),
                ("restriction", models.CharField(blank=True, db_index=True, default="", max_length=64)),
                ("restriction_reason", models.CharField(blank=True, default="", max_length=255)),
                ("restricted_until", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.OneToOneField(db_index=True, on_delete=django.db.models.deletion.CASCADE, related_name="risk_profile", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "db_table": "moderation_user_risk_profile",
                "ordering": ["-score", "-updated_at"],
            },
        ),
        migrations.AddIndex(
            model_name="moderationrecord",
            index=models.Index(fields=["result", "manual_status", "-created_at"], name="modrec_result_manual_created"),
        ),
        migrations.AddIndex(
            model_name="moderationrecord",
            index=models.Index(fields=["content_type", "object_id"], name="modrec_target_idx"),
        ),
        migrations.AddIndex(
            model_name="moderationrecord",
            index=models.Index(fields=["user", "-created_at"], name="modrec_user_created_idx"),
        ),
        migrations.AddConstraint(
            model_name="moderationwhitelist",
            constraint=models.UniqueConstraint(fields=("whitelist_type", "value", "content_type"), name="uniq_moderation_whitelist"),
        ),
    ]
