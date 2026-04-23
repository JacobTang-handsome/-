from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("profiles", "0004_alter_resume_options_alter_userprofile_options_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="userprofile",
            name="location_address",
            field=models.CharField(blank=True, default="", max_length=255, verbose_name="完整地址"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="location_poi_name",
            field=models.CharField(blank=True, default="", max_length=120, verbose_name="地点名称"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="location_provider",
            field=models.CharField(
                blank=True,
                choices=[("tencent", "腾讯地图")],
                default="",
                max_length=20,
                verbose_name="位置服务商",
            ),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="location_source",
            field=models.CharField(
                blank=True,
                choices=[("current", "当前位置"), ("search", "搜索地点")],
                default="",
                max_length=20,
                verbose_name="位置来源",
            ),
        ),
    ]
