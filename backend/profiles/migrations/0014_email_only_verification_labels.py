from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("profiles", "0013_expand_school_email_rules"),
    ]

    operations = [
        migrations.AlterField(
            model_name="resume",
            name="education_verification_method",
            field=models.CharField(
                blank=True,
                choices=[("school_email", "学校邮箱认证")],
                default="",
                max_length=32,
                verbose_name="学历认证方式",
            ),
        ),
        migrations.AlterField(
            model_name="resume",
            name="chsi_verification_status",
            field=models.CharField(
                choices=[
                    ("not_submitted", "未提交"),
                    ("pending", "审核中"),
                    ("verified", "已认证"),
                    ("rejected", "未通过"),
                ],
                db_index=True,
                default="not_submitted",
                max_length=20,
                verbose_name="认证状态",
            ),
        ),
        migrations.AlterField(
            model_name="userprofile",
            name="chsi_code",
            field=models.CharField(blank=True, default="", max_length=50, verbose_name="旧认证验证码"),
        ),
        migrations.AlterField(
            model_name="userprofile",
            name="is_chsi_verified",
            field=models.BooleanField(db_index=True, default=False, verbose_name="旧认证状态"),
        ),
    ]
