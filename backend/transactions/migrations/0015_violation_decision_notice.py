from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('transactions', '0014_agreement_consent_record'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ViolationDecisionNotice',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('notice_type', models.CharField(choices=[('report_decision', '举报处理决定书'), ('complaint_decision', '投诉处理决定书')], db_index=True, max_length=40, verbose_name='决定书类型')),
                ('document_no', models.CharField(db_index=True, max_length=40, verbose_name='决定书编号')),
                ('title', models.CharField(max_length=120, verbose_name='标题')),
                ('content', models.TextField(verbose_name='正文')),
                ('status', models.CharField(choices=[('pending', '待发送'), ('sent', '已发送'), ('failed', '发送失败')], db_index=True, default='pending', max_length=20, verbose_name='发送状态')),
                ('sent_at', models.DateTimeField(blank=True, null=True, verbose_name='发送时间')),
                ('metadata', models.JSONField(blank=True, default=dict, verbose_name='附加数据')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='创建时间')),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='decision_notices', to='transactions.matchorder', verbose_name='订单')),
                ('recipient', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='received_decision_notices', to=settings.AUTH_USER_MODEL, verbose_name='接收人')),
                ('report', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='decision_notices', to='transactions.orderreport', verbose_name='关联举报')),
            ],
            options={
                'verbose_name': '违规处理决定书派发记录',
                'verbose_name_plural': '违规处理决定书派发记录',
                'db_table': 'transactions_violation_decision_notice',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='violationdecisionnotice',
            index=models.Index(fields=['order', '-created_at'], name='decnotice_order_created_idx'),
        ),
        migrations.AddIndex(
            model_name='violationdecisionnotice',
            index=models.Index(fields=['recipient', 'status'], name='decnotice_rec_status_idx'),
        ),
        migrations.AddIndex(
            model_name='violationdecisionnotice',
            index=models.Index(fields=['document_no'], name='decnotice_doc_no_idx'),
        ),
    ]
