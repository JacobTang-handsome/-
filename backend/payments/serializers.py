from rest_framework import serializers

from transactions.serializers import MatchOrderSerializer

from .models import PaymentOrder


class WechatPrepaySerializer(serializers.Serializer):
    order_id = serializers.IntegerField()
    pay_type = serializers.ChoiceField(choices=PaymentOrder.PayType.choices)
    coupon_id = serializers.IntegerField(required=False, allow_null=True)


class PaymentOrderSerializer(serializers.ModelSerializer):
    match_order_detail = MatchOrderSerializer(source='match_order', read_only=True)

    class Meta:
        model = PaymentOrder
        fields = [
            'id',
            'user',
            'match_order',
            'match_order_detail',
            'out_trade_no',
            'wechat_transaction_id',
            'amount',
            'original_amount',
            'discount_amount',
            'discount_rate',
            'coupon',
            'pay_type',
            'status',
            'paid_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields
