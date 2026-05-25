from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("posts", "0008_post_post_author_idx_post_post_type_idx_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="post",
            name="location_city",
            field=models.CharField(blank=True, default="", max_length=60, verbose_name="城市"),
        ),
        migrations.AddField(
            model_name="post",
            name="location_district",
            field=models.CharField(blank=True, default="", max_length=60, verbose_name="区县"),
        ),
        migrations.AddField(
            model_name="post",
            name="location_province",
            field=models.CharField(blank=True, default="", max_length=60, verbose_name="省份"),
        ),
        migrations.AddField(
            model_name="post",
            name="location_street",
            field=models.CharField(blank=True, default="", max_length=120, verbose_name="街道"),
        ),
        migrations.AddField(
            model_name="post",
            name="location_subway_line",
            field=models.CharField(blank=True, default="", max_length=120, verbose_name="地铁线"),
        ),
        migrations.AddField(
            model_name="post",
            name="location_subway_station",
            field=models.CharField(blank=True, default="", max_length=120, verbose_name="地铁站"),
        ),
        migrations.AddIndex(
            model_name="post",
            index=models.Index(fields=["location_city"], name="post_city_idx"),
        ),
        migrations.AddIndex(
            model_name="post",
            index=models.Index(fields=["location_district"], name="post_district_idx"),
        ),
        migrations.AddIndex(
            model_name="post",
            index=models.Index(fields=["location_subway_station"], name="post_subway_idx"),
        ),
    ]
