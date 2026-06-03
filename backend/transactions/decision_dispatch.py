from django.utils import timezone

from interactions.services import create_system_message

from .models import OrderReport, ViolationDecisionNotice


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


def _build_decision_payload(*, report: OrderReport, approved: bool, decision: str) -> dict:
    order = report.order
    return {
        "document_no": _build_document_no(order.id),
        "title": "违规处理决定书（自动派发）",
        "facts": {
            "order_id": order.id,
            "reported_user": report.reported_user.nickname or report.reported_user.phone or str(report.reported_user_id),
            "reported_contact_masked": _mask_contact(report.reported_user.phone),
            "reporter_user": report.reporter.nickname or report.reporter.phone or str(report.reporter_id),
            "agreement_version": "V1.1",
            "reason_type": report.reason_type,
        },
        "evidence": {
            "items": list(report.evidence_urls or []),
            "summary": ", ".join(report.evidence_urls or []) if report.evidence_urls else "无",
        },
        "conclusion": {
            "approved": bool(approved),
            "result_text": "投诉/举报成立" if approved else "投诉/举报不成立",
            "review_comment": decision or "已依据平台规则完成审核。",
        },
        "funds_disposition": {
            "text": "按规则执行防欺诈保证金扣除及账号限制" if approved else "不执行违规扣罚",
        },
        "appeal": {
            "window_hours": 24,
            "rule": "收到决定书后24小时内可提交一次申诉，需提供新增证据或新增说明。",
        },
    }


def _render_decision_content(payload: dict) -> str:
    facts = payload.get("facts", {})
    evidence = payload.get("evidence", {})
    conclusion = payload.get("conclusion", {})
    funds = payload.get("funds_disposition", {})
    appeal = payload.get("appeal", {})
    return (
        "违规处理决定书\n"
        f"编号：{payload.get('document_no', '')}\n"
        f"生成时间：{timezone.now():%Y-%m-%d %H:%M:%S}\n\n"
        "一、基本信息\n"
        f"- 订单编号：{facts.get('order_id', '')}\n"
        f"- 被处理方账号：{facts.get('reported_user', '')}\n"
        f"- 被处理方联系方式（脱敏）：{facts.get('reported_contact_masked', '')}\n"
        f"- 提交方账号：{facts.get('reporter_user', '')}\n"
        f"- 协议版本：防欺诈保证金及有效联系保障协议 {facts.get('agreement_version', '')}\n\n"
        "二、事实与证据\n"
        f"- 违规类型：{facts.get('reason_type', '')}\n"
        f"- 证据说明：{evidence.get('summary', '无')}\n"
        f"- 审核意见：{conclusion.get('review_comment', '')}\n\n"
        "三、处理结论\n"
        f"- 审核结论：{conclusion.get('result_text', '')}\n"
        f"- 资金处理：{funds.get('text', '')}\n"
        f"- 申诉规则：{appeal.get('rule', '')}\n"
    )


def resend_decision_notice(*, notice: ViolationDecisionNotice, actor=None, reason="manual_resend"):
    create_system_message(
        recipient=notice.recipient,
        title=notice.title,
        content=notice.content,
    )
    notice.status = ViolationDecisionNotice.Status.SENT
    notice.sent_at = timezone.now()
    meta = dict(notice.metadata or {})
    meta["manual_resend"] = {
        "at": notice.sent_at.isoformat(),
        "reason": reason,
        "actor_id": getattr(actor, "id", None),
    }
    notice.metadata = meta
    notice.save(update_fields=["status", "sent_at", "metadata"])
    return notice


def dispatch_report_decision_notices(*, report: OrderReport, approved: bool, decision: str):
    order = report.order
    payload = _build_decision_payload(report=report, approved=approved, decision=decision)
    title = payload["title"]
    content = _render_decision_content(payload)
    document_no = payload["document_no"]

    recipients = [report.reporter, report.reported_user]
    for recipient in recipients:
        status = ViolationDecisionNotice.Status.SENT
        sent_at = timezone.now()
        metadata = {
            "approved": approved,
            "decision": decision,
            "report_id": report.id,
            "order_status": order.status,
            "decision_template": payload,
        }
        try:
            create_system_message(
                recipient=recipient,
                title=title,
                content=content,
            )
        except Exception as exc:
            status = ViolationDecisionNotice.Status.FAILED
            sent_at = None
            metadata["error"] = str(exc)
        ViolationDecisionNotice.objects.create(
            order=order,
            report=report,
            recipient=recipient,
            notice_type=ViolationDecisionNotice.NoticeType.REPORT_DECISION,
            document_no=document_no,
            title=title,
            content=content,
            status=status,
            sent_at=sent_at,
            metadata=metadata,
        )


def retry_pending_decision_notices(*, limit=100):
    queryset = ViolationDecisionNotice.objects.filter(
        status__in=[ViolationDecisionNotice.Status.PENDING, ViolationDecisionNotice.Status.FAILED]
    ).order_by("created_at")[:limit]
    sent = 0
    failed = 0
    for notice in queryset:
        try:
            resend_decision_notice(notice=notice, reason="auto_retry")
            meta = dict(notice.metadata or {})
            meta["retry_sent_at"] = timezone.now().isoformat()
            notice.metadata = meta
            notice.save(update_fields=["metadata"])
            sent += 1
        except Exception as exc:
            notice.status = ViolationDecisionNotice.Status.FAILED
            meta = dict(notice.metadata or {})
            meta["retry_error"] = str(exc)
            notice.metadata = meta
            notice.save(update_fields=["status", "metadata"])
            failed += 1
    return {"sent": sent, "failed": failed}
