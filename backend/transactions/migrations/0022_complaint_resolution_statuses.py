from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('transactions', '0021_complaint_reason_no_response_72h'),
    ]

    operations = [
        migrations.AlterField(
            model_name='matchorder',
            name='status',
            field=models.CharField(
                choices=[
                    ('intent_sent', '浏览者已发送意向'),
                    ('publisher_selected', '发布者已选择浏览者'),
                    ('viewer_confirm_pending', '待浏览者确认继续'),
                    ('payment_pending', '48小时付款期'),
                    ('publisher_deposit_paid', '发布者防欺诈保证金已付'),
                    ('viewer_deposit_paid', '浏览者防欺诈保证金已付'),
                    ('deposits_paid', '双方防欺诈保证金已付'),
                    ('info_fee_pending', '待支付信息服务费'),
                    ('info_fee_paid', '信息服务费已付'),
                    ('contact_released', '联系方式已释放'),
                    ('protection_active', '72小时保障期中'),
                    ('complaint_opened', '投诉已提交'),
                    ('complaint_under_review', '投诉审核中'),
                    ('complaint_extended', '投诉延期审核中'),
                    ('complaint_resolved_valid', '投诉成立'),
                    ('complaint_resolved_invalid', '投诉不成立'),
                    ('complaint_resolved_both_fault', '双方均违规'),
                    ('complaint_resolved_unable_to_determine', '无法认定'),
                    ('cancelled_before_release', '释放前取消'),
                    ('expired_before_payment', '付款超时取消'),
                    ('refunding', '退款中'),
                    ('refunded', '已退款'),
                    ('partially_refunded', '部分退款'),
                    ('awaiting_publisher_deposit', '待发布方支付押金'),
                    ('awaiting_candidate_deposit', '待接单方支付押金'),
                    ('negotiating', '协商中'),
                    ('pending_success_confirmation', '待双方确认成功'),
                    ('pending_fail_confirmation', '待双方确认失败'),
                    ('cooling_off', '冷静期'),
                    ('completed', '已完成'),
                    ('failed_refunded', '失败并退款'),
                    ('reported', '举报处理中'),
                    ('closed', '已关闭'),
                ],
                db_index=True,
                default='viewer_confirm_pending',
                max_length=40,
                verbose_name='订单状态',
            ),
        ),
        migrations.AlterField(
            model_name='ordercomplaint',
            name='status',
            field=models.CharField(
                choices=[
                    ('opened', '已创建'),
                    ('waiting_respondent', '待被投诉方回应'),
                    ('under_review', '审核中'),
                    ('resolved_valid', '投诉成立'),
                    ('resolved_invalid', '投诉不成立'),
                    ('resolved_both_fault', '双方均违规'),
                    ('resolved_unable_to_determine', '无法认定'),
                ],
                db_index=True,
                default='opened',
                max_length=20,
                verbose_name='处理状态',
            ),
        ),
    ]
