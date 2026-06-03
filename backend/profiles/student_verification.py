import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from notifications.services import send_subscribe_message

from .email_services import get_email_service
from .models import Resume, StudentEmailVerificationCode, UserProfile
from .school_email_rules import match_school_email


VERIFICATION_METHOD = "school_email"


def _cache_key(prefix, value):
    return f"student_verify:{prefix}:{value}"


def _generate_code():
    return f"{secrets.randbelow(1000000):06d}"


def _rate_limit_ip(ip):
    if not ip:
        return
    key = _cache_key("ip", ip)
    limit = int(getattr(settings, "EMAIL_VERIFY_IP_HOURLY_LIMIT", 20))
    current = cache.get(key, 0)
    if int(current or 0) >= limit:
        raise ValueError("发送过于频繁，请稍后再试")
    cache.set(key, int(current or 0) + 1, 3600)


def send_student_email_code(*, email, request_ip=""):
    matched = match_school_email(email)
    cooldown_seconds = int(getattr(settings, "EMAIL_VERIFY_COOLDOWN_SECONDS", 60))
    expire_minutes = int(getattr(settings, "EMAIL_VERIFY_EXPIRE_MINUTES", 5))
    cooldown_key = _cache_key("cooldown", matched.email)

    if cache.get(cooldown_key):
        raise ValueError("验证码已发送，请 60 秒后再试")
    _rate_limit_ip(request_ip)

    code = _generate_code()
    StudentEmailVerificationCode.objects.create(
        email=matched.email,
        code_hash=make_password(code),
        school_code=matched.rule.school_code,
        school_name=matched.rule.school_name,
        expires_at=timezone.now() + timedelta(minutes=expire_minutes),
        request_ip=request_ip or None,
    )
    cache.set(cooldown_key, "1", cooldown_seconds)
    get_email_service().send_verification_code(matched.email, code, expire_minutes)

    payload = {
        "success": True,
        "message": "验证码已发送，请前往学校邮箱查看",
        "school_name": matched.rule.school_name,
        "expire_minutes": expire_minutes,
    }
    if (
        settings.DEBUG
        and not getattr(settings, "IS_PRODUCTION", False)
        and getattr(settings, "EMAIL_PROVIDER", "mock") == "mock"
    ):
        payload["debug_code"] = code
    return payload


@transaction.atomic
def verify_student_email_code(*, user, email, code):
    code = str(code or "").strip()
    if not code.isdigit() or len(code) != 6:
        raise ValueError("验证码必须是 6 位数字")

    matched = match_school_email(email)
    record = (
        StudentEmailVerificationCode.objects.select_for_update()
        .filter(email=matched.email, used_at__isnull=True)
        .order_by("-created_at")
        .first()
    )
    if not record:
        raise ValueError("验证码不存在或已失效")
    if timezone.now() > record.expires_at:
        raise ValueError("验证码已过期，请重新获取")
    if not check_password(code, record.code_hash):
        raise ValueError("验证码错误")

    now = timezone.now()
    record.used_at = now
    record.save(update_fields=["used_at"])

    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.is_student_verified = True
    profile.verified_school_code = matched.rule.school_code
    profile.verified_school_name = matched.rule.school_name
    profile.verified_school_email = matched.email
    profile.student_id = matched.student_id
    profile.student_verified_at = now
    profile.student_verified_method = VERIFICATION_METHOD
    profile.save(
        update_fields=[
            "is_student_verified",
            "verified_school_code",
            "verified_school_name",
            "verified_school_email",
            "student_id",
            "student_verified_at",
            "student_verified_method",
            "updated_at",
        ]
    )

    if user.role == user.Role.TEACHER:
        resume, _ = Resume.objects.get_or_create(user=user)
        resume.school = matched.rule.school_name
        resume.education_verification_method = Resume.EducationVerificationMethod.SCHOOL_EMAIL
        resume.chsi_verification_status = Resume.ChsiStatus.VERIFIED
        resume.chsi_verification_note = "学校邮箱认证通过"
        resume.chsi_last_verified_at = now
        resume.chsi_payload = {
            "method": VERIFICATION_METHOD,
            "school_code": matched.rule.school_code,
            "school_name": matched.rule.school_name,
            "school_email": matched.email,
            "student_id": matched.student_id,
        }
        if matched.rule.education_level:
            resume.education = matched.rule.education_level
        resume.save(
            update_fields=[
                "school",
                "education",
                "education_verification_method",
                "chsi_verification_status",
                "chsi_verification_note",
                "chsi_last_verified_at",
                "chsi_payload",
                "updated_at",
            ]
        )

    send_subscribe_message(
        user=user,
        template_key="audit_passed",
        scene="student_verification_passed",
        message_data={
            "result": "审核通过",
            "review_time": now.strftime("%Y-%m-%d %H:%M"),
        },
    )

    return {
        "success": True,
        "message": "学生身份认证成功",
        "school_code": matched.rule.school_code,
        "school_name": matched.rule.school_name,
        "school_email": matched.email,
        "student_id": matched.student_id,
    }


def get_student_verification_status(user):
    profile = UserProfile.objects.filter(user=user).first()
    if not profile:
        return {
            "is_verified": False,
            "school_code": "",
            "school_name": "",
            "school_email": "",
            "student_id": "",
            "verified_at": None,
            "verification_method": "",
        }
    return {
        "is_verified": bool(profile.is_student_verified),
        "school_code": profile.verified_school_code,
        "school_name": profile.verified_school_name,
        "school_email": profile.verified_school_email,
        "student_id": profile.student_id,
        "verified_at": profile.student_verified_at,
        "verification_method": profile.student_verified_method,
    }
