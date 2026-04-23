from users.models import CustomUser
from users.platform import get_platform_settings

from .models import Resume, UserProfile


_CACHE_MISSING = object()


def _get_cached_attr(user, cache_name):
    return getattr(user, cache_name, _CACHE_MISSING)


def _set_cached_attr(user, cache_name, value):
    setattr(user, cache_name, value)
    return value


def get_user_profile(user, *, create=False):
    cached = _get_cached_attr(user, '_completion_profile_cache')
    if cached is _CACHE_MISSING:
        try:
            cached = user.profile
        except UserProfile.DoesNotExist:
            cached = None
        _set_cached_attr(user, '_completion_profile_cache', cached)

    if cached is None and create:
        cached = UserProfile.objects.create(user=user)
        _set_cached_attr(user, '_completion_profile_cache', cached)

    return cached


def get_user_resume(user):
    cached = _get_cached_attr(user, '_completion_resume_cache')
    if cached is _CACHE_MISSING:
        try:
            cached = user.resume
        except Resume.DoesNotExist:
            cached = None
        _set_cached_attr(user, '_completion_resume_cache', cached)
    return cached


def ensure_user_profile(user):
    return get_user_profile(user, create=True)


def build_profile_completion(user, *, create_missing=False):
    profile = get_user_profile(user, create=create_missing)
    platform_settings = get_platform_settings()
    missing_fields = []

    common_requirements = {
        'real_name': '真实姓名',
        'location_text': '所在地区',
    }
    for field, label in common_requirements.items():
        if not profile or not getattr(profile, field, ''):
            missing_fields.append(label)

    context = {
        'role': user.role,
        'profile_type': 'teacher' if user.role == CustomUser.Role.TEACHER else 'employer',
        'missing_fields': [],
    }

    if user.role == CustomUser.Role.TEACHER:
        resume = get_user_resume(user)
        requires_chsi_verification = (
            platform_settings.chsi_verification_mode != platform_settings.ChsiVerificationMode.DISABLED
        )
        if not resume:
            missing_fields.extend(['学历', '学校', '专业', '擅长学科', '教学经验', '自我介绍'])
            if requires_chsi_verification:
                missing_fields.append('学历认证')
        else:
            teacher_requirements = {
                'education': '学历',
                'school': '学校',
                'major': '专业',
                'expected_subject': '擅长学科',
                'experience': '教学经验',
                'intro': '自我介绍',
            }
            for field, label in teacher_requirements.items():
                if not getattr(resume, field, ''):
                    missing_fields.append(label)
            if requires_chsi_verification and (not profile or not profile.is_chsi_verified):
                missing_fields.append('学历认证')

        context['profile_type'] = 'teacher'
    else:
        employer_requirements = {
            'employer_student_grade': '学生年级',
            'employer_target_subject': '目标学科',
            'employer_budget_note': '预算说明',
            'employer_requirements': '需求说明',
        }
        for field, label in employer_requirements.items():
            if not profile or not getattr(profile, field, ''):
                missing_fields.append(label)
        context['profile_type'] = 'employer'

    deduped = []
    for item in missing_fields:
        if item not in deduped:
            deduped.append(item)

    context['missing_fields'] = deduped
    return {
        'is_complete': len(deduped) == 0,
        'missing_fields': deduped,
        'context': context,
    }
