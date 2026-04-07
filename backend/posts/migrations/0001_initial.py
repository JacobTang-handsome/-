# Generated manually to transfer model state from tutors to posts.

import django.contrib.gis.db.models.fields
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ('tutors', '0003_favorite_resume_usermessage_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name='Post',
                    fields=[
                        (
                            'id',
                            models.BigAutoField(
                                auto_created=True,
                                primary_key=True,
                                serialize=False,
                                verbose_name='ID',
                            ),
                        ),
                        (
                            'post_type',
                            models.CharField(
                                choices=[('parent', '家长找家教'), ('student', '大学生找兼职')],
                                db_index=True,
                                max_length=20,
                            ),
                        ),
                        ('subject', models.CharField(db_index=True, max_length=50)),
                        ('content', models.TextField()),
                        (
                            'location',
                            django.contrib.gis.db.models.fields.PointField(
                                blank=True,
                                db_index=True,
                                geography=True,
                                null=True,
                                srid=4326,
                            ),
                        ),
                        ('unlock_fee', models.DecimalField(decimal_places=2, max_digits=6)),
                        ('is_active', models.BooleanField(db_index=True, default=True)),
                        ('created_at', models.DateTimeField(auto_now_add=True)),
                        ('updated_at', models.DateTimeField(auto_now=True)),
                        (
                            'author',
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name='posts',
                                to=settings.AUTH_USER_MODEL,
                            ),
                        ),
                    ],
                    options={
                        'db_table': 'post',
                        'ordering': ['-created_at'],
                        'indexes': [
                            models.Index(fields=['post_type', 'is_active'], name='post_post_ty_e0b0ed_idx'),
                        ],
                    },
                ),
            ],
        ),
    ]

