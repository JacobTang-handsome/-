from django.db import migrations, models


def seed_school_email_rules(apps, schema_editor):
    SchoolEmailRule = apps.get_model("profiles", "SchoolEmailRule")
    SchoolEmailRule.objects.update_or_create(
        school_code="cuhksz",
        defaults={
            "school_name": "香港中文大学（深圳）",
            "school_type": "university",
            "domains": ["link.cuhk.edu.cn"],
            "local_part_regex": "^[0-9]{9}$",
            "student_id_extract_regex": "^([0-9]{9})$",
            "education_level": None,
            "example": "123456789@link.cuhk.edu.cn",
            "is_active": True,
        },
    )


class Migration(migrations.Migration):

    dependencies = [
        ("profiles", "0009_resume_current_grade_remove_direction_cases"),
    ]

    operations = [
        migrations.CreateModel(
            name="SchoolEmailRule",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("school_code", models.CharField(db_index=True, max_length=64, unique=True)),
                ("school_name", models.CharField(max_length=120)),
                ("school_type", models.CharField(blank=True, default="university", max_length=40)),
                ("domains", models.JSONField(default=list)),
                ("local_part_regex", models.CharField(blank=True, default="", max_length=255)),
                ("student_id_extract_regex", models.CharField(blank=True, default="", max_length=255)),
                ("education_level", models.CharField(blank=True, max_length=32, null=True)),
                ("example", models.EmailField(blank=True, default="", max_length=254)),
                ("is_active", models.BooleanField(db_index=True, default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "学校邮箱规则",
                "verbose_name_plural": "学校邮箱规则",
                "db_table": "school_email_rule",
            },
        ),
        migrations.CreateModel(
            name="StudentEmailVerificationCode",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("email", models.EmailField(db_index=True, max_length=254)),
                ("code_hash", models.CharField(max_length=128)),
                ("school_code", models.CharField(db_index=True, max_length=64)),
                ("school_name", models.CharField(blank=True, default="", max_length=120)),
                ("expires_at", models.DateTimeField(db_index=True)),
                ("used_at", models.DateTimeField(blank=True, db_index=True, null=True)),
                ("request_ip", models.GenericIPAddressField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
            options={
                "verbose_name": "学生邮箱验证码",
                "verbose_name_plural": "学生邮箱验证码",
                "db_table": "student_email_verification_code",
            },
        ),
        migrations.AddField(
            model_name="userprofile",
            name="is_student_verified",
            field=models.BooleanField(db_index=True, default=False, verbose_name="学生身份已认证"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="student_id",
            field=models.CharField(blank=True, db_index=True, default="", max_length=64, verbose_name="学号"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="student_verified_at",
            field=models.DateTimeField(blank=True, null=True, verbose_name="学生认证时间"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="student_verified_method",
            field=models.CharField(blank=True, default="", max_length=32, verbose_name="学生认证方式"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="verified_school_code",
            field=models.CharField(blank=True, db_index=True, default="", max_length=64, verbose_name="认证学校编码"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="verified_school_email",
            field=models.EmailField(blank=True, db_index=True, default="", max_length=254, verbose_name="认证学校邮箱"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="verified_school_name",
            field=models.CharField(blank=True, default="", max_length=120, verbose_name="认证学校"),
        ),
        migrations.AlterField(
            model_name="resume",
            name="education_verification_method",
            field=models.CharField(
                blank=True,
                choices=[("student_card", "提交学生证"), ("school_email", "学校邮箱认证")],
                default="",
                max_length=32,
                verbose_name="瀛﹀巻璁よ瘉鏂瑰紡",
            ),
        ),
        migrations.AddIndex(
            model_name="schoolemailrule",
            index=models.Index(fields=["school_code"], name="school_email_code_idx"),
        ),
        migrations.AddIndex(
            model_name="schoolemailrule",
            index=models.Index(fields=["is_active"], name="school_email_active_idx"),
        ),
        migrations.AddIndex(
            model_name="studentemailverificationcode",
            index=models.Index(fields=["email", "-created_at"], name="student_email_code_idx"),
        ),
        migrations.AddIndex(
            model_name="studentemailverificationcode",
            index=models.Index(fields=["school_code", "-created_at"], name="student_email_school_idx"),
        ),
        migrations.RunPython(seed_school_email_rules, migrations.RunPython.noop),
    ]
