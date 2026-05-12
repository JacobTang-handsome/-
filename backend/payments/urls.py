from django.urls import path

from .views import PaymentOrderDetailView, WechatPayNotifyView, WechatPrepayView, WechatRefundNotifyView


urlpatterns = [
    path('payments/wechat/prepay/', WechatPrepayView.as_view(), name='payments-wechat-prepay'),
    path('payments/wechat/notify/', WechatPayNotifyView.as_view(), name='payments-wechat-notify'),
    path('payments/wechat/callback/', WechatPayNotifyView.as_view(), name='payments-wechat-callback'),
    path('payments/wechat/refund-notify/', WechatRefundNotifyView.as_view(), name='payments-wechat-refund-notify'),
    path('payments/orders/<int:pk>/', PaymentOrderDetailView.as_view(), name='payments-order-detail'),
]
