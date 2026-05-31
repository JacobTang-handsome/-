from django.utils import timezone

from interactions.services import create_system_message

from .models import MatchOrder, OrderReport, ViolationDecisionNotice


def _mask_contact(phone_or_email: str) -> str:
    value = str(phone_or_email or "").strip()
    if not value:
        return "未提供"
    if "@" in value:
        name, _, domain = value.partition("@")
        if len(name) <= 2:
            return f"{name[:1]}***@{domain}"
        return f"{name[:2]}***@{domain}"
    digits = "".join(ch for ch in value if ch.isdigit())
    if len(digits) < 7:
        return "已脱敏"
    return f"{digits[:3]}****{digits[-4:]}"


def _build_document_no(order_id: int) -> str:
    return f"MTA-{timezone.now():%Y}-{order_id:08d}"


def _build_decision_content(*, report: OrderReport, approved: bool, decision: str) -> str:
    order = report.order
    document_no = _build_document_no(order.id)
    result_text = "投诉/举报成立" if approved else "投诉/举报不成立"
    penalty_text = "按规则执行保证金扣除及账号限制" if approved else "不执行违规扣罚"
    return (
        "违规处理决定书\n"
        f"编号：{document_no}\n"
        f"生成时间：{timezone.now():%Y-%m-%d %H:%M:%S}\n\n"
        "一、基本信息\n"
        f"- 订单编号：{order.id}\n"
        f"- 违规方账号：{report.reported_user.nickname or report.reported_user.phone or report.reported_user_id}\n"
        f"- 违规方联系方式（脱敏）：{_mask_contact(report.reported_user.phone)}\n"
        f"- 投诉方账号：{report.reporter.nickname or report.reporter.phone or report.reporter_id}\n"
        "- 协议版本：防欺诈保证金及有效联系保障协议 V1.1\n\n"
        "二、违规事实认定\n"
        f"- 违规类型：{report.reason_type}\n"
        f"- 证据说明：{', '.join(report.evidence_urls or []) or '无'}\n"
        f"- 平台审核意见：{decision or '已依据平台规则完成审核。'}\n\n"
        "三、处理结果\n"
        f"- 审核结论：{result_text}\n"
        f"- 资金处理：{penalty_text}\n"
        "- 申诉期限：收到决定书后24小时内可提交一次申诉（需新证据/新说明）\n"
    )


def dispatch_report_decision_notices(*, report: OrderReport, approved: bool, decision: str):
    order = report.order
    title = "违规处理决定书（自动派发）"
    content = _build_decision_content(report=report, approved=approved, decision=decision)
    document_no = _build_document_no(order.id)

    recipients = [report.reporter, report.reported_user]
    for recipient in recipients:
        create_system_message(
            recipient=recipient,
            title=title,
            content=content,
        )
        ViolationDecisionNotice.objects.create(
            order=order,
            report=report,
            recipient=recipient,
            notice_type=ViolationDecisionNotice.NoticeType.REPORT_DECISION,
            document_no=document_no,
            title=title,
            content=content,
            status=ViolationDecisionNotice.Status.SENT,
            sent_at=timezone.now(),
            metadata={
                "approved": approved,
                "decision": decision,
                "report_id": report.id,
                "order_status": order.status,
            },
        )
