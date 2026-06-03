from django.db import migrations


def restore_cuhksz_school_email_rule(apps, schema_editor):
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
        ("profiles", "0015_userprofile_gender"),
    ]

    operations = [
        migrations.RunPython(restore_cuhksz_school_email_rule, migrations.RunPython.noop),
    ]
