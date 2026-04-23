from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("posts", "0006_post_performance_indexes"),
    ]

    operations = [
        migrations.AddField(
            model_name="post",
            name="location_address",
            field=models.CharField(blank=True, default="", max_length=255, verbose_name="完整地址"),
        ),
        migrations.AddField(
            model_name="post",
            name="location_poi_name",
            field=models.CharField(blank=True, default="", max_length=120, verbose_name="地点名称"),
        ),
        migrations.AddField(
            model_name="post",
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
            model_name="post",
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
