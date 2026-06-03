from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import RetrieveAPIView

from .models import PaymentOrder
from .serializers import PaymentOrderSerializer, WechatPrepaySerializer
from .services import create_wechat_prepay, handle_wechat_payment_notify, handle_wechat_refund_notify


class WechatPrepayView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = WechatPrepaySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            payload = create_wechat_prepay(
                order_id=serializer.validated_data['order_id'],
                actor=request.user,
                pay_type=serializer.validated_data['pay_type'],
                coupon_id=serializer.validated_data.get('coupon_id'),
            )
        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(payload)


class WechatPayNotifyView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        try:
            payload = handle_wechat_payment_notify(body=request.body, headers=request.headers)
        except Exception as exc:
            return Response({'code': 'FAIL', 'message': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(payload)


class WechatRefundNotifyView(APIView):
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        try:
            payload = handle_wechat_refund_notify(body=request.body, headers=request.headers)
        except Exception as exc:
            return Response({'code': 'FAIL', 'message': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(payload)


class PaymentOrderDetailView(RetrieveAPIView):
    serializer_class = PaymentOrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = PaymentOrder.objects.select_related(
            'user',
            'match_order',
            'match_order__publisher_user',
            'match_order__candidate_user',
            'match_order__post',
            'match_order__intent',
        )
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(user=self.request.user)
