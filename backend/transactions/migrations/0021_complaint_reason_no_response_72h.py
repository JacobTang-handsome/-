from django.db import migrations, models


def forwards(apps, schema_editor):
    OrderComplaint = apps.get_model("transactions", "OrderComplaint")
    OrderComplaint.objects.filter(complaint_type="no_response_2h").update(complaint_type="no_response_72h")


def backwards(apps, schema_editor):
    OrderComplaint = apps.get_model("transactions", "OrderComplaint")
    OrderComplaint.objects.filter(complaint_type="no_response_72h").update(complaint_type="no_response_2h")


class Migration(migrations.Migration):

    dependencies = [
        ("transactions", "0020_fix_phase_flow_defaults"),
    ]

    operations = [
        migrations.AlterField(
            model_name="ordercomplaint",
            name="complaint_type",
            field=models.CharField(
                choices=[
                    ("contact_invalid", "联系方式无效"),
                    ("not_same_person", "非本人联系"),
                    ("no_response_72h", "72小时内完全不回复"),
                    ("identity_fake", "身份明显不符/虚假"),
                    ("demand_fake", "需求或服务信息严重不实"),
                    ("off_platform_transfer", "诱导私下转账"),
                    ("harass_threat", "骚扰威胁"),
                    ("contact_exchanged_before_pay", "付款前交换联系方式"),
                    ("other_serious", "其他严重违规"),
                ],
                db_index=True,
                max_length=40,
                verbose_name="投诉类型",
            ),
        ),
        migrations.RunPython(forwards, backwards),
    ]
