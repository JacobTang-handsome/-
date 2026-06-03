import logging
from decimal import Decimal

import requests
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from .models import NotificationLog, SubscribeConsent

logger = logging.getLogger(__name__)

ACCESS_TOKEN_CACHE_KEY = "wechat:subscribe:access_token"
ACCESS_TOKEN_CACHE_TTL = 7000
WECHAT_SUBSCRIBE_SEND_URL = "https://api.weixin.qq.com/cgi-bin/message/subscribe/send"
WECHAT_ACCESS_TOKEN_URL = "https://api.weixin.qq.com/cgi-bin/token"

WECHAT_ERROR_MESSAGES = {
    43101: "用户拒收或未订阅该模板消息",
    40003: "OpenID 无效",
    40037: "模板 ID 无效",
    47003: "模板参数不正确",
    41030: "页面路径无效",
}


def get_template_registry():
    pages = getattr(settings, "WECHAT_SUBSCRIBE_TEMPLATE_PAGES", {}) or {}
    mappings = getattr(settings, "WECHAT_SUBSCRIBE_TEMPLATE_DATA_MAPPINGS", {}) or {}
    return {
        "demand_match": {
            "template_id": getattr(settings, "WECHAT_SUBSCRIBE_DEMAND_MATCH_TEMPLATE_ID", ""),
            "page": pages.get("demand_match", "pages/profile/matches"),
            "data_mapping": mappings.get("demand_match", {}),
        },
        "application_result": {
            "template_id": getattr(settings, "WECHAT_SUBSCRIBE_APPLICATION_RESULT_TEMPLATE_ID", ""),
            "page": pages.get("application_result", "pages/profile/matches"),
            "data_mapping": mappings.get("application_result", {}),
        },
        "audit_passed": {
            "template_id": getattr(settings, "WECHAT_SUBSCRIBE_AUDIT_PASSED_TEMPLATE_ID", ""),
            "page": pages.get("audit_passed", "pages/profile/posts"),
            "data_mapping": mappings.get("audit_passed", {}),
        },
        "order_status": {
            "template_id": getattr(settings, "WECHAT_SUBSCRIBE_ORDER_STATUS_TEMPLATE_ID", ""),
            "page": pages.get("order_status", "pages/profile/matches"),
            "data_mapping": mappings.get("order_status", {}),
        },
        "refund_result": {
            "template_id": getattr(settings, "WECHAT_SUBSCRIBE_REFUND_RESULT_TEMPLATE_ID", ""),
            "page": pages.get("refund_result", "pages/profile/matches"),
            "data_mapping": mappings.get("refund_result", {}),
        },
    }


def get_wechat_access_token():
    cached = cache.get(ACCESS_TOKEN_CACHE_KEY)
    if cached:
        return cached

    if not settings.WECHAT_MINI_APPID or not settings.WECHAT_MINI_SECRET:
        raise ValueError("WeChat Mini Program credentials are not configured.")

    response = requests.get(
        WECHAT_ACCESS_TOKEN_URL,
        params={
            "grant_type": "client_credential",
            "appid": settings.WECHAT_MINI_APPID,
            "secret": settings.WECHAT_MINI_SECRET,
        },
        timeout=settings.WECHAT_API_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    payload = response.json()
    access_token = payload.get("access_token")
    if not access_token:
        raise ValueError(payload.get("errmsg") or "WeChat access token request failed.")
    cache.set(ACCESS_TOKEN_CACHE_KEY, access_token, ACCESS_TOKEN_CACHE_TTL)
    return access_token


def normalize_consent_status(value):
    normalized = str(value or "").strip().lower()
    if normalized in {
        SubscribeConsent.Status.ACCEPT,
        SubscribeConsent.Status.REJECT,
        SubscribeConsent.Status.BAN,
    }:
        return normalized
    return SubscribeConsent.Status.FAIL


def record_subscribe_consent(*, user, scene, template_ids, result):
    rows = []
    for template_id in template_ids[:3]:
        status = normalize_consent_status(result.get(template_id))
        rows.append(
            SubscribeConsent(
                user=user,
                openid=getattr(user, "wechat_openid", "") or "",
                template_id=template_id,
                status=status,
                scene=scene,
                result_payload=result,
            )
        )
    if rows:
        SubscribeConsent.objects.bulk_create(rows)
    return rows


def _string_value(value):
    return "" if value is None else str(value).strip()


def _thing_value(value, max_length=20):
    return _string_value(value)[:max_length]


def _format_amount(value):
    amount = Decimal(str(value or 0)).quantize(Decimal("0.00"))
    return f"{amount}元"


def _order_subject(order):
    return _thing_value(getattr(getattr(order, "post", None), "subject", "") or "合作订单")


def _order_payment_progress(order):
    status = _string_value(getattr(order, "status", ""))
    progress_map = {
        "viewer_confirm_pending": "待确认继续",
        "payment_pending": "进入付款期",
        "publisher_deposit_paid": "待联系方支付",
        "viewer_deposit_paid": "待发布方支付",
        "awaiting_publisher_deposit": "待发布方支付",
        "awaiting_candidate_deposit": "待联系方支付",
        "deposits_paid": "待支付信息费",
        "info_fee_pending": "待支付信息费",
        "info_fee_paid": "信息费已支付",
        "contact_released": "联系方式已释放",
        "protection_active": "72小时保障中",
        "complaint_opened": "投诉已提交",
        "complaint_under_review": "投诉处理中",
        "complaint_extended": "投诉处理中",
        "complaint_resolved_valid": "投诉处理完成",
        "complaint_resolved_invalid": "投诉处理完成",
        "complaint_resolved_both_fault": "投诉处理完成",
        "complaint_resolved_unable_to_determine": "投诉处理完成",
        "expired_before_payment": "超时自动取消",
        "refunding": "退款处理中",
        "refunded": "退款成功",
        "partially_refunded": "部分退款成功",
        "completed": "订单已完成",
        "failed_refunded": "退款后结束",
        "reported": "举报处理中",
        "closed": "订单已关闭",
    }
    return _thing_value(progress_map.get(status) or status or "状态已更新")


def _resolve_order_payment_progress(order, scene="", remark=""):
    status = _string_value(getattr(order, "status", ""))
    scene = _string_value(scene)
    remark = _string_value(remark)

    scene_map = {
        "hire_intent_created": "收到合作申请",
        "viewer_confirmed_continue": "进入付款期",
        "order_status_change": "",
        "refund_result": "退款成功",
    }
    status_overrides = {
        "expired_before_payment": "保证金待退回",
        "refunding": "退款处理中",
        "refunded": "保证金已退回",
        "partially_refunded": "部分款项已退回",
        "completed": "保证金待退回",
        "failed_refunded": "相关款项已退回",
    }

    resolved = status_overrides.get(status) or scene_map.get(scene) or ""
    if resolved:
        return _thing_value(resolved)

    if remark and len(remark) <= 20:
        return _thing_value(remark)

    return _order_payment_progress(order)


def _resolve_order_status_text(order, status_text=""):
    status = _string_value(getattr(order, "status", ""))
    provided = _string_value(status_text)
    status_map = {
        "viewer_confirm_pending": "等待对方确认",
        "payment_pending": "订单进入付款期",
        "publisher_deposit_paid": "发布方已付款",
        "viewer_deposit_paid": "联系方已付款",
        "awaiting_publisher_deposit": "等待发布方付款",
        "awaiting_candidate_deposit": "等待联系方付款",
        "deposits_paid": "保证金已完成",
        "info_fee_pending": "等待支付信息费",
        "info_fee_paid": "信息费支付完成",
        "contact_released": "联系方式已释放",
        "protection_active": "进入联系保障期",
        "complaint_opened": "投诉已提交",
        "complaint_under_review": "投诉审核中",
        "complaint_extended": "投诉延期处理中",
        "complaint_resolved_valid": "投诉处理完成",
        "complaint_resolved_invalid": "投诉处理完成",
        "complaint_resolved_both_fault": "投诉处理完成",
        "complaint_resolved_unable_to_determine": "投诉处理完成",
        "cancelled_before_release": "订单已取消",
        "expired_before_payment": "订单已超时取消",
        "refunding": "退款处理中",
        "refunded": "订单已退款",
        "partially_refunded": "订单已部分退款",
        "completed": "订单已完成",
        "failed_refunded": "订单已结束退款",
        "reported": "举报处理中",
        "closed": "订单已关闭",
    }
    title_overrides = {
        "订单已因超时取消": "订单已超时取消",
        "72小时保障期已完成": "订单已完成",
    }
    if provided in title_overrides:
        return title_overrides[provided]
    return _thing_value(status_map.get(status) or provided or "订单状态已更新")


def _build_template_data(template_key, message_data):
    mapping = (get_template_registry().get(template_key) or {}).get("data_mapping") or {}
    if not mapping:
        raise ValueError(f"Template data mapping is not configured for {template_key}.")

    final_data = {}
    for business_key, keyword_name in mapping.items():
        if not keyword_name:
            continue
        value = message_data.get(business_key, "")
        final_data[keyword_name] = {"value": "" if value is None else str(value)}
    if not final_data:
        raise ValueError(f"Template data mapping is empty for {template_key}.")
    return final_data


def send_subscribe_message(
    *,
    user,
    scene,
    template_key="",
    template_id="",
    message_data=None,
    raw_data=None,
    page="",
    miniprogram_state="",
):
    message_data = message_data or {}
    raw_data = raw_data or {}
    registry = get_template_registry()
    template_config = registry.get(template_key, {})
    resolved_template_id = template_id or template_config.get("template_id", "")
    resolved_page = page or template_config.get("page", "")
    resolved_state = miniprogram_state or getattr(settings, "WECHAT_SUBSCRIBE_MINIPROGRAM_STATE", "formal")
    openid = getattr(user, "wechat_openid", "") or ""

    request_payload = {
        "touser": openid,
        "template_id": resolved_template_id,
        "page": resolved_page,
        "miniprogram_state": resolved_state,
        "lang": "zh_CN",
        "data": raw_data or {},
    }
    log_entry = NotificationLog.objects.create(
        user=user,
        template_id=resolved_template_id,
        scene=scene,
        payload=request_payload,
    )

    try:
        if not openid:
            raise ValueError("Recipient openid is empty.")
        if not resolved_template_id:
            raise ValueError(f"Template ID is not configured for {template_key or scene}.")
        if not raw_data:
            request_payload["data"] = _build_template_data(template_key, message_data)
            log_entry.payload = request_payload

        access_token = get_wechat_access_token()
        response = requests.post(
            WECHAT_SUBSCRIBE_SEND_URL,
            params={"access_token": access_token},
            json=request_payload,
            timeout=settings.WECHAT_API_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        response_payload = response.json()
        errcode = int(response_payload.get("errcode", 0) or 0)
        errmsg = str(response_payload.get("errmsg", "") or "")
        if errcode != 0:
            readable = WECHAT_ERROR_MESSAGES.get(errcode)
            combined = f"{readable}; {errmsg}" if readable and errmsg else readable or errmsg
            log_entry.errcode = errcode
            log_entry.errmsg = combined[:255]
            log_entry.payload = {**request_payload, "response": response_payload}
            log_entry.save(update_fields=["payload", "errcode", "errmsg"])
            logger.error(
                "WeChat subscribe message failed: scene=%s template=%s errcode=%s errmsg=%s",
                scene,
                resolved_template_id,
                errcode,
                combined,
            )
            return log_entry

        log_entry.errcode = 0
        log_entry.errmsg = "ok"
        log_entry.payload = {**request_payload, "response": response_payload}
        log_entry.save(update_fields=["payload", "errcode", "errmsg"])
        logger.info("WeChat subscribe message sent: scene=%s template=%s user=%s", scene, resolved_template_id, user.id)
        return log_entry
    except Exception as exc:
        log_entry.errcode = log_entry.errcode or -1
        log_entry.errmsg = str(exc)[:255]
        log_entry.save(update_fields=["payload", "errcode", "errmsg"])
        logger.exception(
            "WeChat subscribe message exception: scene=%s template=%s user=%s",
            scene,
            resolved_template_id,
            user.id if user else None,
        )
        return log_entry


def notify_hire_intent_created(*, intent):
    return send_subscribe_message(
        user=intent.publisher_user,
        template_key="demand_match",
        scene="hire_intent_created",
        message_data={
            "sender": intent.candidate_user.nickname or intent.candidate_user.phone or "新申请人",
            "type": "合作申请",
        },
    )


def notify_application_result(*, intent, accepted, note=""):
    return send_subscribe_message(
        user=intent.candidate_user,
        template_key="application_result",
        scene="hire_intent_result",
        message_data={
            "result": "申请已通过" if accepted else "申请未通过",
            "note": note or ("请进入合作流程继续处理" if accepted else "可继续查看其他需求"),
        },
    )


def notify_post_audit_result(*, post, approved, note=""):
    template_key = "audit_passed" if approved else "application_result"
    scene = "post_audit_passed" if approved else "post_audit_rejected"
    if approved:
        return send_subscribe_message(
            user=post.author,
            template_key=template_key,
            scene=scene,
            message_data={
                "result": "审核通过",
                "review_time": timezone.now().strftime("%Y-%m-%d %H:%M"),
            },
        )
    return send_subscribe_message(
        user=post.author,
        template_key=template_key,
        scene=scene,
        message_data={
            "result": "审核未通过",
            "note": note or f"帖子《{post.subject}》未通过审核",
        },
    )


def notify_viewer_continue(*, order):
    return send_subscribe_message(
        user=order.publisher_user,
        template_key="demand_match",
        scene="viewer_confirmed_continue",
        message_data={
            "sender": order.candidate_user.nickname or order.candidate_user.phone or "浏览联系方",
            "type": "已确认进入合作",
        },
    )


def notify_order_status_change(*, order, recipient, scene, status_text, remark=""):
    return send_subscribe_message(
        user=recipient,
        template_key="order_status",
        scene=scene,
        message_data={
            "order_status": _resolve_order_status_text(order, status_text),
            "order_content": _order_subject(order),
            "payment_progress": _resolve_order_payment_progress(order, scene=scene, remark=remark),
        },
    )


def notify_refund_result(*, order, recipient, refund_amount, refund_method="原路退回", item_name=""):
    return send_subscribe_message(
        user=recipient,
        template_key="refund_result",
        scene="refund_result",
        message_data={
            "refund_amount": _format_amount(refund_amount),
            "refund_method": _string_value(refund_method) or "原路退回",
            "item_name": _thing_value(item_name) or _order_subject(order),
        },
    )
