import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("files", "0001_initial"),
    ]
    operations = [
        migrations.AlterModelOptions(
            name="fileasset",
            options={"ordering": ["-created_at"], "verbose_name": "文件资源", "verbose_name_plural": "文件资源"},
        ),
        migrations.AlterField(
            model_name="fileasset",
            name="created_at",
            field=models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="创建时间"),
        ),
        migrations.AlterField(
            model_name="fileasset",
            name="file_key",
            field=models.CharField(max_length=512, unique=True, verbose_name="文件标识"),
        ),
        migrations.AlterField(
            model_name="fileasset",
            name="file_type",
            field=models.CharField(choices=[("avatar", "头像"), ("credential", "认证材料"), ("post", "帖子"), ("report", "举报材料")], db_index=True, max_length=32, verbose_name="文件类型"),
        ),
        migrations.AlterField(
            model_name="fileasset",
            name="file_url",
            field=models.URLField(max_length=1024, verbose_name="文件地址"),
        ),
        migrations.AlterField(
            model_name="fileasset",
            name="mime_type",
            field=models.CharField(blank=True, default="", max_length=128, verbose_name="MIME 类型"),
        ),
        migrations.AlterField(
            model_name="fileasset",
            name="owner_user",
            field=models.ForeignKey(db_index=True, on_delete=django.db.models.deletion.CASCADE, related_name="files", to=settings.AUTH_USER_MODEL, verbose_name="所属用户"),
        ),
        migrations.AlterField(
            model_name="fileasset",
            name="size",
            field=models.PositiveBigIntegerField(default=0, verbose_name="文件大小"),
        ),
    ]
