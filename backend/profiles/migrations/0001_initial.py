# Generated manually to transfer model state from tutors to profiles.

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
                    name='UserProfile',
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
                        ('real_name', models.CharField(blank=True, default='', max_length=64)),
                        ('chsi_code', models.CharField(blank=True, default='', max_length=50)),
                        ('is_chsi_verified', models.BooleanField(db_index=True, default=False)),
                        (
                            'location',
                            django.contrib.gis.db.models.fields.PointField(
                                blank=True,
                                geography=True,
                                null=True,
                                srid=4326,
                            ),
                        ),
                        ('created_at', models.DateTimeField(auto_now_add=True)),
                        ('updated_at', models.DateTimeField(auto_now=True)),
                        (
                            'user',
                            models.OneToOneField(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name='profile',
                                to=settings.AUTH_USER_MODEL,
                            ),
                        ),
                    ],
                    options={
                        'db_table': 'user_profile',
                    },
                ),
                migrations.CreateModel(
                    name='Resume',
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
                        ('education', models.CharField(blank=True, default='', max_length=100)),
                        ('school', models.CharField(blank=True, default='', max_length=100)),
                        ('major', models.CharField(blank=True, default='', max_length=100)),
                        ('graduation_year', models.PositiveIntegerField(blank=True, null=True)),
                        ('expected_subject', models.CharField(blank=True, default='', max_length=100)),
                        ('intro', models.TextField(blank=True, default='')),
                        ('experience', models.TextField(blank=True, default='')),
                        ('updated_at', models.DateTimeField(auto_now=True)),
                        (
                            'user',
                            models.OneToOneField(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name='resume',
                                to=settings.AUTH_USER_MODEL,
                            ),
                        ),
                    ],
                    options={
                        'db_table': 'resume',
                    },
                ),
            ],
        ),
    ]

