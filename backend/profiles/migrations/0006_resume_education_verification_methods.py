from django.db import migrations, models


def normalize_resume_education(apps, schema_editor):
    Resume = apps.get_model("profiles", "Resume")
    mapping = {
        "本科生": "undergraduate_student",
        "本科在读": "undergraduate_student",
        "大学本科在读": "undergraduate_student",
        "本科": "bachelor",
        "学士": "bachelor",
        "硕士生": "master_student",
        "研究生": "master_student",
        "硕士在读": "master_student",
        "硕士研究生": "master_student",
        "硕士": "master",
        "博士生": "phd_student",
        "博士在读": "phd_student",
        "博士研究生": "phd_student",
        "博士": "phd",
    }
    for resume in Resume.objects.all().only("id", "education"):
        normalized = mapping.get((resume.education or "").strip())
        if normalized and normalized != resume.education:
            resume.education = normalized
            resume.save(update_fields=["education"])


class Migration(migrations.Migration):
    dependencies = [
        ("profiles", "0005_userprofile_location_details"),
    ]

    operations = [
        migrations.AddField(
            model_name="resume",
            name="cuhksz_identifier",
            field=models.CharField(blank=True, default="", max_length=100, verbose_name="港中深认证标识"),
        ),
        migrations.AddField(
            model_name="resume",
            name="education_verification_materials",
            field=models.JSONField(blank=True, default=list, verbose_name="学历认证材料"),
        ),
        migrations.AddField(
            model_name="resume",
            name="education_verification_method",
            field=models.CharField(
                blank=True,
                choices=[
                    ("student_card", "提交学生证"),
                    ("chsi_screenshot", "提交学信网截图"),
                    ("cuhksz_api", "港中深认证接口"),
                ],
                default="",
                max_length=32,
                verbose_name="学历认证方式",
            ),
        ),
        migrations.RunPython(normalize_resume_education, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="resume",
            name="education",
            field=models.CharField(
                blank=True,
                choices=[
                    ("undergraduate_student", "本科生"),
                    ("bachelor", "本科"),
                    ("master_student", "硕士生"),
                    ("master", "硕士"),
                    ("phd_student", "博士生"),
                    ("phd", "博士"),
                ],
                default="",
                max_length=32,
                verbose_name="学历",
            ),
        ),
        migrations.RemoveField(
            model_name="resume",
            name="education_proof_url",
        ),
    ]
