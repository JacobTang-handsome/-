# Generated manually to transfer model state from tutors to interactions.

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ('posts', '0001_initial'),
        ('tutors', '0003_favorite_resume_usermessage_and_more'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[],
            state_operations=[
                migrations.CreateModel(
                    name='UnlockRecord',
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
                        ('paid_amount', models.DecimalField(decimal_places=2, max_digits=8)),
                        ('created_at', models.DateTimeField(auto_now_add=True)),
                        (
                            'buyer',
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name='unlock_records',
                                to=settings.AUTH_USER_MODEL,
                            ),
                        ),
                        (
                            'post',
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name='unlock_records',
                                to='posts.post',
                            ),
                        ),
                    ],
                    options={
                        'db_table': 'unlock_record',
                        'ordering': ['-created_at'],
                        'constraints': [
                            models.UniqueConstraint(fields=('buyer', 'post'), name='uniq_buyer_post_unlock'),
                        ],
                    },
                ),
                migrations.CreateModel(
                    name='Favorite',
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
                        ('created_at', models.DateTimeField(auto_now_add=True)),
                        (
                            'post',
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name='favorited_by',
                                to='posts.post',
                            ),
                        ),
                        (
                            'user',
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name='favorites',
                                to=settings.AUTH_USER_MODEL,
                            ),
                        ),
                    ],
                    options={
                        'db_table': 'favorite',
                        'ordering': ['-created_at'],
                        'constraints': [
                            models.UniqueConstraint(fields=('user', 'post'), name='uniq_user_post_favorite'),
                        ],
                    },
                ),
                migrations.CreateModel(
                    name='UserMessage',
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
                        ('title', models.CharField(blank=True, default='', max_length=100)),
                        ('content', models.TextField()),
                        ('is_read', models.BooleanField(db_index=True, default=False)),
                        ('created_at', models.DateTimeField(auto_now_add=True)),
                        (
                            'recipient',
                            models.ForeignKey(
                                on_delete=django.db.models.deletion.CASCADE,
                                related_name='messages',
                                to=settings.AUTH_USER_MODEL,
                            ),
                        ),
                        (
                            'sender',
                            models.ForeignKey(
                                blank=True,
                                null=True,
                                on_delete=django.db.models.deletion.SET_NULL,
                                related_name='sent_messages',
                                to=settings.AUTH_USER_MODEL,
                            ),
                        ),
                    ],
                    options={
                        'db_table': 'user_message',
                        'ordering': ['-created_at'],
                    },
                ),
            ],
        ),
    ]

