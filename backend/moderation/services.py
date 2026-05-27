import re
import unicodedata
from dataclasses import dataclass, field
from typing import Iterable

from django.db import transaction
from rest_framework import serializers

from .models import ModerationRecord, ModerationWhitelist, UserRiskProfile


BLOCK_CONTACT_MESSAGE = "\u5185\u5bb9\u4e2d\u5305\u542b\u8054\u7cfb\u65b9\u5f0f\u3002\u4e3a\u4fdd\u969c\u4ea4\u6613\u5b89\u5168\uff0c\u8bf7\u5728\u5e73\u53f0\u5185\u5b8c\u6210\u6c9f\u901a\u3002\u8bf7\u5220\u9664\u624b\u673a\u53f7\u3001\u5fae\u4fe1\u53f7\u3001QQ\u3001\u90ae\u7bb1\u3001\u5916\u90e8\u5e73\u53f0\u8d26\u53f7\u7b49\u4fe1\u606f\u540e\u91cd\u65b0\u63d0\u4ea4\u3002"
OFFLINE_MESSAGE = "\u8be5\u5185\u5bb9\u7591\u4f3c\u5305\u542b\u5e73\u53f0\u5916\u8054\u7cfb\u6216\u4ea4\u6613\u4fe1\u606f\uff0c\u9700\u8981\u4fee\u6539\u540e\u91cd\u65b0\u63d0\u4ea4\u3002"
REVIEW_MESSAGE = "\u8be5\u5185\u5bb9\u9700\u8981\u5e73\u53f0\u5ba1\u6838\u540e\u5c55\u793a\uff0c\u8bf7\u7a0d\u540e\u67e5\u770b\u5ba1\u6838\u7ed3\u679c\u3002"
VIOLATION_MESSAGE = "\u5185\u5bb9\u6d89\u53ca\u5e73\u53f0\u7981\u6b62\u53d1\u5e03\u7684\u4fe1\u606f\uff0c\u8bf7\u4fee\u6539\u540e\u91cd\u65b0\u63d0\u4ea4\u3002\u591a\u6b21\u8fdd\u89c4\u53ef\u80fd\u5bfc\u81f4\u8d26\u53f7\u529f\u80fd\u53d7\u9650\u3002"
URL_MESSAGE = "\u5f53\u524d\u573a\u666f\u6682\u4e0d\u652f\u6301\u53d1\u5e03\u5916\u90e8\u94fe\u63a5\uff0c\u8bf7\u5220\u9664\u94fe\u63a5\u540e\u91cd\u65b0\u63d0\u4ea4\u3002"

CN_DIGIT_MAP = str.maketrans(
    {
        "\u96f6": "0",
        "\u3007": "0",
        "\u4e00": "1",
        "\u58f9": "1",
        "\u5e7a": "1",
        "\u8170": "1",
        "\u4e8c": "2",
        "\u8d30": "2",
        "\u4e24": "2",
        "\u4e09": "3",
        "\u53c1": "3",
        "\u4f1e": "3",
        "\u6563": "3",
        "\u56db": "4",
        "\u8086": "4",
        "\u5bfa": "4",
        "\u4e94": "5",
        "\u4f0d": "5",
        "\u821e": "5",
        "\u5348": "5",
        "\u516d": "6",
        "\u9646": "6",
        "\u6e9c": "6",
        "\u4e03": "7",
        "\u67d2": "7",
        "\u59bb": "7",
        "\u516b": "8",
        "\u634c": "8",
        "\u5427": "8",
        "\u5df4": "8",
        "\u4e5d": "9",
        "\u7396": "9",
        "\u4e45": "9",
        "\u9152": "9",
    }
)

CONTACT_SEPARATORS = r"\s\-_.,，。/\\|:：;；+=*#@()（）\[\]{}<>《》~!！?？\"'`·"
PHONE_RE = re.compile(r"1[3-9]\d{9}")
EMAIL_RE = re.compile(r"[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}", re.I)
URL_RE = re.compile(
    r"(https?://|www\.|(?:^|[^a-z0-9])(?:t\.cn|bit\.ly|url\.cn)|[a-z0-9\-]+\.(?:com|cn|net|org|edu|io|ly)(?:/|$))",
    re.I,
)
QQ_CONTEXT_RE = re.compile(r"(qq|加q|q我|(?<![a-z0-9])q(?![a-z0-9])|扣扣|企鹅|qq联系|扣扣联系)", re.I)
QQ_NUMBER_RE = re.compile(r"\d{5,12}")
LONG_NUMBER_RE = re.compile(r"\d{8,}")
WECHAT_CONTEXT_RE = re.compile(
    r"(微信|微我|薇我|v我|vx我|wx我|加我|加一下|加个|加好友|私加|走微信|微信聊|联系方式|留联系方式|发联系方式|v信|w信|wechat|weixin|vx|wx)",
    re.I,
)
WECHAT_STRONG_ID_RE = re.compile(r"(?:微信|v信|w信|wechat|weixin|vx|wx)[a-z0-9_\-]{3,20}", re.I)
WECHAT_V_ID_RAW_RE = re.compile(r"(?<![a-z0-9])v\s*[:：]\s*[a-z0-9_\-\s]{3,30}", re.I)
EXTERNAL_PLATFORM_RE = re.compile(
    r"(小红书|红书|rednote|抖音|douyin|tiktok|闲鱼|咸鱼|xianyu|b站|bilibili|微博|weibo|telegram|飞机|纸飞机|discord|(?<![a-z0-9])(?:xhs|dy|tg|ins)(?![a-z0-9]))",
    re.I,
)
EXTERNAL_PLATFORM_INTENT_RE = re.compile(r"(搜我|私信|联系|找我|号|id|拍|加我|[:：]\s*[a-z0-9_\-]{3,20})", re.I)
OFFLINE_BLOCK_RE = re.compile(r"(不走平台|绕过平台|不用平台|省平台费|直接转我|直接付|私下付款|微信付款|支付宝转账|平台外聊|平台外联系)")
OFFLINE_REVIEW_RE = re.compile(
    r"(私下聊|线下聊|别在这里说|这里不方便说|平台不方便|加了再说|你懂的|看我主页|看我昵称|看我简介|看我资料|看头像|头像有|简介有|主页有|联系方式在上面|联系方式在图里|图里有|详情看图|私我|私信我|单独联系|直接联系|课时费私下聊|课时费私下谈|价格私下谈|我们自己谈|不方便这里说)"
)
ABUSE_RE = re.compile(r"(傻逼|垃圾|滚|操你|妈的|去死|诈骗|骗子)")
PORN_ILLEGAL_AD_RE = re.compile(r"(裸聊|色情|约炮|代写|办证|赌博|博彩|贷款|刷单|加群|推广|引流|广告)")
NORMAL_CONTEXT_RE = re.compile(r"(微信小程序|qq音乐|微信公众号|学校邮箱用于认证|课程时间|预算是|答案是|没有联系方式)")


@dataclass
class ModerationDecision:
    raw_text: str
    normalized_text: str
    result: str = "pass"
    risk_level: str = "low"
    risk_tags: set = field(default_factory=set)
    matched_rules: set = field(default_factory=set)
    matched_keywords: set = field(default_factory=set)
    contact_type: str = ""
    contact_leakage: bool = False
    content_violation: bool = False
    reason: str = ""
    message: str = ""
    score_delta: int = 0

    def as_record_kwargs(self):
        return {
            "raw_text": self.raw_text,
            "normalized_text": self.normalized_text,
            "result": self.result,
            "risk_level": self.risk_level,
            "risk_score_delta": self.score_delta,
            "risk_tags": sorted(self.risk_tags),
            "matched_rules": sorted(self.matched_rules),
            "matched_keywords": sorted(self.matched_keywords),
            "contact_type": self.contact_type,
            "contact_leakage": self.contact_leakage,
            "content_violation": self.content_violation,
            "reason": self.reason,
            "message": self.message,
            "manual_status": "pending" if self.result == "review" else "none",
        }


def normalize_text(value) -> str:
    text = unicodedata.normalize("NFKC", _flatten_text(value)).lower()
    text = text.translate(CN_DIGIT_MAP)
    text = re.sub(r"[\U00010000-\U0010ffff]", "", text)
    text = re.sub(r"[ \t\r\n]+", "", text)
    text = re.sub(f"[{re.escape(CONTACT_SEPARATORS)}]+", "", text)
    return text


def compact_text(value) -> str:
    return normalize_text(value)


def moderate_text(value, *, content_type: str = "general", strict: bool = True) -> ModerationDecision:
    raw = _flatten_text(value)
    normalized = normalize_text(raw)
    compact = compact_text(raw)
    decision = ModerationDecision(raw_text=raw, normalized_text=normalized)
    if not raw.strip():
        return decision
    if _is_whitelisted(raw, normalized, content_type):
        return decision

    raw_lower = unicodedata.normalize("NFKC", raw).lower()
    targets = [raw_lower, normalized, compact]
    _detect_phone(decision, targets)
    _detect_wechat(decision, targets, raw_lower)
    _detect_qq(decision, targets)
    _detect_email(decision, targets, strict=strict)
    _detect_url(decision, targets, strict=strict)
    _detect_external_platform(decision, targets)
    _detect_offline_hints(decision, targets)
    _detect_content_violation(decision, targets)
    _reduce_obvious_normal_context(decision, raw_lower)
    _finalize_decision(decision, strict=strict)
    return decision


def moderate_text_fields(fields: dict, *, content_type: str, strict: bool = True) -> ModerationDecision:
    chunks = []
    for value in fields.values():
        if value in (None, "", []):
            continue
        text = _flatten_text(value).strip()
        if text:
            chunks.append(text)
    return moderate_text("\n".join(chunks), content_type=content_type, strict=strict)


@transaction.atomic
def record_decision(
    *,
    user,
    content_type: str,
    decision: ModerationDecision,
    object_id: str = "",
    pending_payload: dict | None = None,
) -> ModerationRecord:
    record = ModerationRecord.objects.create(
        user=user if getattr(user, "is_authenticated", False) else None,
        content_type=content_type,
        object_id=str(object_id or ""),
        pending_payload=pending_payload or {},
        **decision.as_record_kwargs(),
    )
    if user and getattr(user, "is_authenticated", False) and decision.score_delta:
        apply_user_risk_delta(user=user, delta=decision.score_delta, result=decision.result)
    return record


def enforce_text_moderation(*, user, content_type: str, fields: dict, object_id: str = "", strict: bool = True) -> ModerationDecision:
    decision = moderate_text_fields(fields, content_type=content_type, strict=strict)
    record_decision(user=user, content_type=content_type, decision=decision, object_id=object_id)
    if decision.result == "block":
        raise serializers.ValidationError({"detail": decision.message})
    return decision


def moderate_image_placeholder(*, user, content_type: str, image_url: str, object_id: str = "") -> ModerationRecord:
    decision = ModerationDecision(
        raw_text=image_url or "",
        normalized_text=normalize_text(image_url or ""),
        result="review",
        risk_level="medium",
        risk_tags={"image_pending"},
        matched_rules={"image_audit_placeholder"},
        reason="Image moderation hook reserved for OCR and QR checks.",
        message=REVIEW_MESSAGE,
        score_delta=0,
    )
    return record_decision(user=user, content_type=content_type, decision=decision, object_id=object_id)


def apply_user_risk_delta(*, user, delta: int, result: str):
    profile, _ = UserRiskProfile.objects.select_for_update().get_or_create(user=user)
    profile.score = max(0, int(profile.score or 0) + int(delta))
    if result == "block":
        profile.violation_count += 1
    elif result == "review":
        profile.review_count += 1
    profile.level = risk_level_for_score(profile.score)
    if profile.score >= 60:
        profile.restriction = profile.restriction or "high_risk_manual_review"
        profile.restriction_reason = profile.restriction_reason or "High moderation risk score."
        user.manual_review_required = True
        user.manual_review_reason = user.manual_review_reason or "High moderation risk score."
        user.save(update_fields=["manual_review_required", "manual_review_reason"])
    profile.save()
    return profile


def risk_level_for_score(score: int) -> str:
    if score >= 60:
        return "high"
    if score >= 30:
        return "medium"
    if score >= 10:
        return "low"
    return "normal"


def attach_object_id(records: Iterable[ModerationRecord], object_id):
    ids = [record.id for record in records if record and not record.object_id]
    if ids:
        ModerationRecord.objects.filter(id__in=ids).update(object_id=str(object_id))


def _flatten_text(value) -> str:
    if isinstance(value, (list, tuple, set)):
        return " ".join(_flatten_text(item) for item in value)
    if isinstance(value, dict):
        return " ".join(_flatten_text(item) for item in value.values())
    return str(value or "")


def _is_whitelisted(raw: str, normalized: str, content_type: str) -> bool:
    values = ModerationWhitelist.objects.filter(is_active=True).filter(
        content_type__in=["", content_type],
    ).values_list("value", flat=True)
    for value in values:
        token = normalize_text(value)
        if token and (token in normalized or value.lower() in raw.lower()):
            return True
    return False


def _mark(decision, *, result, tag, rule, keyword="", contact_type="", message="", violation=False, leakage=True, score=0):
    if _result_rank(result) > _result_rank(decision.result):
        decision.result = result
    decision.risk_tags.add(tag)
    decision.matched_rules.add(rule)
    if keyword:
        decision.matched_keywords.add(keyword)
    if contact_type and not decision.contact_type:
        decision.contact_type = contact_type
    decision.contact_leakage = decision.contact_leakage or leakage
    decision.content_violation = decision.content_violation or violation
    decision.score_delta = max(decision.score_delta, score)
    if message:
        decision.message = message


def _detect_phone(decision, targets):
    for index, text in enumerate(targets):
        if PHONE_RE.search(text):
            rule = ["phone_regex", "phone_after_normalize", "separated_phone"][min(index, 2)]
            _mark(decision, result="block", tag="phone", rule=rule, contact_type="phone", message=BLOCK_CONTACT_MESSAGE, score=10)
            return
    for text in targets[1:]:
        if LONG_NUMBER_RE.search(text):
            _mark(decision, result="review", tag="suspicious", rule="long_number", contact_type="number", message=REVIEW_MESSAGE, score=3)
            return


def _detect_wechat(decision, targets, raw_lower):
    if WECHAT_V_ID_RAW_RE.search(raw_lower):
        _mark(decision, result="block", tag="wechat", rule="wechat_id_pattern", contact_type="wechat", message=BLOCK_CONTACT_MESSAGE, score=10)
        return
    for text in targets:
        if WECHAT_STRONG_ID_RE.search(text):
            _mark(decision, result="block", tag="wechat", rule="wechat_id_pattern", contact_type="wechat", message=BLOCK_CONTACT_MESSAGE, score=10)
            return
    for text in targets:
        match = WECHAT_CONTEXT_RE.search(text)
        if not match:
            continue
        keyword = match.group(0)
        if re.search(r"(加我|微我|薇我|v我|vx我|wx我|走微信|微信聊|加好友|联系方式|留联系方式|发联系方式)", text, re.I):
            _mark(decision, result="block", tag="wechat", rule="wechat_keyword", keyword=keyword, contact_type="wechat", message=BLOCK_CONTACT_MESSAGE, score=10)
        else:
            _mark(decision, result="review", tag="wechat", rule="wechat_keyword", keyword=keyword, contact_type="wechat", message=REVIEW_MESSAGE, score=4)
        return


def _detect_qq(decision, targets):
    for text in targets:
        context = QQ_CONTEXT_RE.search(text)
        if context and QQ_NUMBER_RE.search(text):
            _mark(decision, result="block", tag="qq", rule="qq_context_number", keyword=context.group(0), contact_type="qq", message=BLOCK_CONTACT_MESSAGE, score=8)
            return
        if re.search(r"(加q|q我|qq联系|扣扣联系|加企鹅)", text, re.I):
            _mark(decision, result="block", tag="qq", rule="qq_contact_intent", contact_type="qq", message=BLOCK_CONTACT_MESSAGE, score=8)
            return
    for text in targets[1:]:
        if re.search(r"(我的号|账号|号码)\d{5,12}", text):
            _mark(decision, result="review", tag="qq", rule="possible_qq_number", contact_type="qq", message=REVIEW_MESSAGE, score=3)
            return


def _detect_email(decision, targets, *, strict):
    for text in targets:
        match = EMAIL_RE.search(text)
        if match:
            _mark(decision, result="block" if strict else "review", tag="email", rule="email_regex", keyword=match.group(0), contact_type="email", message=BLOCK_CONTACT_MESSAGE if strict else REVIEW_MESSAGE, score=6)
            return


def _detect_url(decision, targets, *, strict):
    for text in targets:
        match = URL_RE.search(text)
        if match:
            _mark(decision, result="block" if strict else "review", tag="url", rule="url_regex", keyword=match.group(0), contact_type="url", message=URL_MESSAGE if strict else REVIEW_MESSAGE, score=6)
            return


def _detect_external_platform(decision, targets):
    for text in targets:
        platform = EXTERNAL_PLATFORM_RE.search(text)
        if not platform:
            continue
        has_intent = EXTERNAL_PLATFORM_INTENT_RE.search(text)
        has_account = re.search(r"[:：]\s*[a-z0-9_\-]{3,20}", text, re.I)
        result = "block" if has_intent or has_account else "review"
        _mark(
            decision,
            result=result,
            tag="external_platform",
            rule="external_platform_id" if result == "block" else "external_platform_keyword",
            keyword=platform.group(0),
            contact_type="external_platform",
            message=BLOCK_CONTACT_MESSAGE if result == "block" else REVIEW_MESSAGE,
            score=6 if result == "block" else 3,
        )
        return


def _detect_offline_hints(decision, targets):
    for text in targets:
        match = OFFLINE_BLOCK_RE.search(text)
        if match:
            keyword = match.group(0)
            tag = "payment_outside_platform" if re.search(r"(付款|转|付)", keyword) else "offline_deal"
            _mark(decision, result="block", tag=tag, rule="outside_payment_hint" if tag == "payment_outside_platform" else "offline_contact_hint", keyword=keyword, message=OFFLINE_MESSAGE, score=8 if tag == "payment_outside_platform" else 5)
            return
        match = OFFLINE_REVIEW_RE.search(text)
        if match:
            _mark(decision, result="review", tag="contact_hint", rule="offline_contact_hint", keyword=match.group(0), message=REVIEW_MESSAGE, score=5)
            return


def _detect_content_violation(decision, targets):
    for text in targets:
        match = ABUSE_RE.search(text)
        if match:
            _mark(decision, result="block", tag="abuse", rule="abuse_keyword", keyword=match.group(0), message=VIOLATION_MESSAGE, violation=True, leakage=False, score=5)
            return
        match = PORN_ILLEGAL_AD_RE.search(text)
        if match:
            tag = "ad" if match.group(0) in {"广告", "推广", "引流", "加群"} else "illegal"
            _mark(decision, result="block", tag=tag, rule="content_violation_keyword", keyword=match.group(0), message=VIOLATION_MESSAGE, violation=True, leakage=False, score=8)
            return


def _reduce_obvious_normal_context(decision, raw_lower):
    if "\u6ca1\u6709\u8054\u7cfb\u65b9\u5f0f" in raw_lower and decision.risk_tags <= {"wechat", "contact_hint", "suspicious"}:
        _clear_decision(decision)
        return
    if decision.result == "review" and NORMAL_CONTEXT_RE.search(raw_lower):
        _clear_decision(decision)


def _clear_decision(decision):
    decision.result = "pass"
    decision.risk_level = "low"
    decision.risk_tags.clear()
    decision.matched_rules.clear()
    decision.matched_keywords.clear()
    decision.contact_type = ""
    decision.contact_leakage = False
    decision.content_violation = False
    decision.reason = ""
    decision.message = ""
    decision.score_delta = 0


def _finalize_decision(decision, *, strict):
    if decision.result == "pass":
        decision.risk_level = "low"
        decision.message = ""
        return
    if decision.result == "block":
        decision.risk_level = "high"
        decision.reason = "Blocked by content moderation rule."
        decision.message = decision.message or VIOLATION_MESSAGE
        return
    decision.risk_level = "medium" if strict else "low"
    decision.reason = "Needs manual review by content moderation rule."
    decision.message = decision.message or REVIEW_MESSAGE


def _result_rank(result: str) -> int:
    return {"pass": 0, "review": 1, "block": 2}.get(result, 0)
