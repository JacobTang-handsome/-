from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0015_alter_adminauditlog_options_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="platformsettings",
            name="chsi_verification_mode",
            field=models.CharField(
                choices=[("disabled", "关闭"), ("mock", "模拟校验"), ("remote", "远程校验")],
                default="disabled",
                max_length=20,
                verbose_name="旧学历校验模式",
            ),
        ),
    ]
