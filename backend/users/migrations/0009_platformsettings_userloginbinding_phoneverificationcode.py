from django.db import migrations, models


def create_default_settings_and_bindings(apps, schema_editor):
    PlatformSettings = apps.get_model('users', 'PlatformSettings')
    CustomUser = apps.get_model('users', 'CustomUser')
    UserLoginBinding = apps.get_model('users', 'UserLoginBinding')

    PlatformSettings.objects.get_or_create(singleton_key=1)

    for user in CustomUser.objects.all().iterator():
        phone = ''.join(ch for ch in str(user.phone or '') if ch.isdigit())
        if phone:
            UserLoginBinding.objects.get_or_create(
                provider='phone',
                identifier=phone,
                defaults={'user_id': user.id, 'metadata': {}},
            )

        openid = (user.wechat_openid or '').strip()
        if openid:
            UserLoginBinding.objects.get_or_create(
                provider='wechat_mp',
                identifier=openid,
                defaults={
                    'user_id': user.id,
                    'metadata': {'unionid': user.wechat_unionid or ''},
                },
            )


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0008_alter_customuser_options_alter_customuser_managers_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='PlatformSettings',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('singleton_key', models.PositiveSmallIntegerField(default=1, editable=False, unique=True)),
                ('enable_phone_login', models.BooleanField(default=False, verbose_name='开放手机号验证码登录')),
                ('enable_wechat_login', models.BooleanField(default=True, verbose_name='开放微信登录')),
                ('enable_guest_mode', models.BooleanField(default=True, verbose_name='允许游客模式')),
                ('enable_example_mode', models.BooleanField(default=False, verbose_name='开放示例/案例模式')),
                (
                    'allow_teacher_publish_without_complete_profile',
                    models.BooleanField(default=False, verbose_name='老师资料未完成时允许发帖'),
                ),
                (
                    'allow_employer_publish_without_complete_profile',
                    models.BooleanField(default=False, verbose_name='家长/学生资料未完成时允许发帖'),
                ),
                ('require_post_review', models.BooleanField(default=True, verbose_name='发帖需要审核')),
                ('demo_accounts_read_only', models.BooleanField(default=True, verbose_name='演示账号/内容只读')),
                ('enable_teacher_freeze_rule', models.BooleanField(default=True, verbose_name='启用老师冻结机制')),
                (
                    'chsi_verification_mode',
                    models.CharField(
                        choices=[('disabled', 'Disabled'), ('mock', 'Mock'), ('remote', 'Remote')],
                        default='disabled',
                        max_length=20,
                        verbose_name='学信网校验模式',
                    ),
                ),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': '平台配置',
                'verbose_name_plural': '平台配置',
                'db_table': 'users_platform_settings',
            },
        ),
        migrations.CreateModel(
            name='PhoneVerificationCode',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('phone', models.CharField(db_index=True, max_length=20)),
                ('purpose', models.CharField(choices=[('login', 'Login'), ('bind', 'Bind')], db_index=True, max_length=20)),
                ('code_hash', models.CharField(max_length=128)),
                ('expires_at', models.DateTimeField(db_index=True)),
                ('consumed_at', models.DateTimeField(blank=True, db_index=True, null=True)),
                ('attempt_count', models.PositiveIntegerField(default=0)),
                ('send_count', models.PositiveIntegerField(default=1)),
                ('last_sent_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('metadata', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': '手机验证码',
                'verbose_name_plural': '手机验证码',
                'db_table': 'users_phone_verification_code',
            },
        ),
        migrations.CreateModel(
            name='UserLoginBinding',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('provider', models.CharField(choices=[('phone', 'Phone'), ('wechat_mp', 'WeChat Mini Program')], db_index=True, max_length=20)),
                ('identifier', models.CharField(db_index=True, max_length=191)),
                ('metadata', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                (
                    'user',
                    models.ForeignKey(on_delete=models.deletion.CASCADE, related_name='login_bindings', to='users.customuser'),
                ),
            ],
            options={
                'verbose_name': '登录绑定',
                'verbose_name_plural': '登录绑定',
                'db_table': 'users_login_binding',
            },
        ),
        migrations.AddIndex(
            model_name='phoneverificationcode',
            index=models.Index(fields=['phone', 'purpose', '-created_at'], name='uphone_code_ppc_idx'),
        ),
        migrations.AddIndex(
            model_name='userloginbinding',
            index=models.Index(fields=['user', 'provider'], name='ulogin_user_prov_idx'),
        ),
        migrations.AddConstraint(
            model_name='userloginbinding',
            constraint=models.UniqueConstraint(fields=('provider', 'identifier'), name='uniq_login_binding_provider_identifier'),
        ),
        migrations.RunPython(create_default_settings_and_bindings, migrations.RunPython.noop),
    ]
