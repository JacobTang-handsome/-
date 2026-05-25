from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("profiles", "0007_resume_resume_user_idx_resume_resume_school_idx_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="userprofile",
            name="location_city",
            field=models.CharField(blank=True, default="", max_length=60, verbose_name="城市"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="location_district",
            field=models.CharField(blank=True, default="", max_length=60, verbose_name="区县"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="location_province",
            field=models.CharField(blank=True, default="", max_length=60, verbose_name="省份"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="location_street",
            field=models.CharField(blank=True, default="", max_length=120, verbose_name="街道"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="location_subway_line",
            field=models.CharField(blank=True, default="", max_length=120, verbose_name="地铁线"),
        ),
        migrations.AddField(
            model_name="userprofile",
            name="location_subway_station",
            field=models.CharField(blank=True, default="", max_length=120, verbose_name="地铁站"),
        ),
        migrations.AddIndex(
            model_name="userprofile",
            index=models.Index(fields=["location_city"], name="profile_city_idx"),
        ),
        migrations.AddIndex(
            model_name="userprofile",
            index=models.Index(fields=["location_district"], name="profile_district_idx"),
        ),
    ]
