import re
from dataclasses import dataclass

from django.core.validators import validate_email
from django.core.exceptions import ValidationError as DjangoValidationError

from .models import SchoolEmailRule


class SchoolEmailMatchError(ValueError):
    pass


@dataclass(frozen=True)
class SchoolEmailMatch:
    rule: SchoolEmailRule
    email: str
    local_part: str
    domain: str
    student_id: str


def normalize_school_email(email):
    normalized = str(email or "").strip().lower()
    try:
        validate_email(normalized)
    except DjangoValidationError as exc:
        raise SchoolEmailMatchError("请输入有效的学校邮箱") from exc

    local_part, _, domain = normalized.partition("@")
    if not local_part or not domain:
        raise SchoolEmailMatchError("请输入有效的学校邮箱")
    return normalized, local_part, domain


def match_school_email(email):
    normalized, local_part, domain = normalize_school_email(email)
    domain_rules = []

    for rule in SchoolEmailRule.objects.filter(is_active=True).order_by("school_code"):
        domains = [str(item or "").strip().lower() for item in (rule.domains or [])]
        if domain not in domains:
            continue
        domain_rules.append(rule)
        if rule.local_part_regex and not re.fullmatch(rule.local_part_regex, local_part):
            continue

        student_id = local_part
        if rule.student_id_extract_regex:
            matched = re.match(rule.student_id_extract_regex, local_part)
            student_id = matched.group(1) if matched and matched.groups() else local_part

        return SchoolEmailMatch(
            rule=rule,
            email=normalized,
            local_part=local_part,
            domain=domain,
            student_id=student_id,
        )

    if domain_rules:
        raise SchoolEmailMatchError("邮箱格式不符合该学校学生邮箱规则")
    raise SchoolEmailMatchError("当前暂不支持该学校邮箱认证")
