from users.models import CustomUser

from .models import Resume, UserProfile


def ensure_user_profile(user):
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def build_profile_completion(user):
    profile = ensure_user_profile(user)
    missing_fields = []

    common_requirements = {
        'real_name': '真实姓名',
        'location_text': '所在地区',
    }
    for field, label in common_requirements.items():
        if not getattr(profile, field, ''):
            missing_fields.append(label)

    context = {
        'role': user.role,
        'profile_type': 'teacher' if user.role == CustomUser.Role.TEACHER else 'employer',
        'missing_fields': [],
    }

    if user.role == CustomUser.Role.TEACHER:
        resume = Resume.objects.filter(user=user).first()
        if not resume:
            missing_fields.extend(['学历', '学校', '专业', '擅长学科', '教学经验', '自我介绍', '学历认证'])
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
            if not profile.is_chsi_verified:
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
            if not getattr(profile, field, ''):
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
