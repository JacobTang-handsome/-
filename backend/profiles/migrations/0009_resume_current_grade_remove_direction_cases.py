from django.db import migrations, models


def copy_graduation_year_to_current_grade(apps, schema_editor):
    Resume = apps.get_model("profiles", "Resume")
    for resume in Resume.objects.exclude(graduation_year__isnull=True).only("id", "graduation_year"):
        resume.current_grade = str(resume.graduation_year)
        resume.save(update_fields=["current_grade"])


class Migration(migrations.Migration):

    dependencies = [
        ("profiles", "0008_userprofile_region_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="resume",
            name="current_grade",
            field=models.CharField(blank=True, default="", max_length=40, verbose_name="就读年级"),
        ),
        migrations.RunPython(copy_graduation_year_to_current_grade, migrations.RunPython.noop),
        migrations.RemoveIndex(
            model_name="resume",
            name="resume_subject_idx",
        ),
        migrations.RemoveField(
            model_name="resume",
            name="graduation_year",
        ),
        migrations.RemoveField(
            model_name="resume",
            name="expected_subject",
        ),
        migrations.RemoveField(
            model_name="resume",
            name="teaching_cases",
        ),
    ]
