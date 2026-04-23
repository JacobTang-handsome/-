from decimal import Decimal

from posts.models import Post
from profiles.models import Resume, UserProfile
from users.models import CustomUser


DEMO_TEACHERS = [
    {
        "suffix": "teacher_li",
        "nickname": "李老师",
        "real_name": "李雅宁",
        "location_text": "上海浦东",
        "education": "master",
        "school": "华东师范大学",
        "major": "数学与应用数学",
        "graduation_year": 2022,
        "expected_subject": "初中数学",
        "subject_tags": ["数学", "初中辅导", "一对一"],
        "intro": "擅长帮助基础薄弱学生建立解题思路，课堂节奏稳，反馈细致。",
        "experience": "3年家教经验，长期辅导初中数学和作业习惯养成。",
        "teaching_cases": "曾帮助一名初二学生在一个学期内将数学成绩从78分提升到108分。",
        "personality_traits": "耐心、负责、善于沟通",
        "hobbies": "阅读、羽毛球",
        "subject": "上海老师找长期稳定家教岗位",
        "content": "可辅导初中数学、作业习惯和阶段复习，支持线下上门或线上授课。",
        "unlock_fee": "120.00",
    },
    {
        "suffix": "teacher_zhou",
        "nickname": "周老师",
        "real_name": "周清越",
        "location_text": "杭州西湖",
        "education": "bachelor",
        "school": "浙江大学城市学院",
        "major": "英语",
        "graduation_year": 2021,
        "expected_subject": "英语启蒙与口语",
        "subject_tags": ["英语", "口语", "小学辅导"],
        "intro": "偏重兴趣引导和表达训练，适合小学和初中阶段的英语提升。",
        "experience": "4年英语家教经验，带过启蒙、同步和口语训练。",
        "teaching_cases": "帮助一名五年级学生建立日常口语表达习惯，英语口语自信明显提升。",
        "personality_traits": "开朗、细心、有亲和力",
        "hobbies": "旅行、电影",
        "subject": "英语老师希望对接长期家庭",
        "content": "可提供小学到初中英语辅导，尤其适合英语基础薄弱或想提升口语表达的学生。",
        "unlock_fee": "100.00",
    },
    {
        "suffix": "teacher_wang",
        "nickname": "王老师",
        "real_name": "王景行",
        "location_text": "深圳南山",
        "education": "bachelor",
        "school": "中山大学",
        "major": "物理学",
        "graduation_year": 2020,
        "expected_subject": "高中物理",
        "subject_tags": ["物理", "高中辅导", "理综"],
        "intro": "擅长梳理知识框架和题型归纳，适合高中阶段提分。",
        "experience": "5年理科辅导经验，重点带高中物理和理综冲刺。",
        "teaching_cases": "带过多名高三学生完成专题突破，模考提升显著。",
        "personality_traits": "逻辑清晰、稳重、目标感强",
        "hobbies": "跑步、摄影",
        "subject": "高中物理老师寻求优质家庭合作",
        "content": "提供高中物理一对一辅导，可根据学校进度定制专题计划。",
        "unlock_fee": "150.00",
    },
]

DEMO_EMPLOYERS = [
    {
        "suffix": "employer_chen",
        "nickname": "陈家长",
        "real_name": "陈若琳",
        "location_text": "上海徐汇",
        "student_grade": "初二",
        "target_subject": "数学",
        "budget_note": "每小时 150 元左右",
        "requirements": "希望老师有初中数学提分经验，周末可上门，节奏稳一点。",
        "subject": "初二数学需要长期老师",
        "content": "孩子基础一般，想提升计算稳定性和几何理解，优先考虑有耐心的老师。",
        "unlock_fee": "120.00",
    },
    {
        "suffix": "employer_lin",
        "nickname": "林同学",
        "real_name": "林沐辰",
        "location_text": "杭州拱墅",
        "student_grade": "高一",
        "target_subject": "英语",
        "budget_note": "每小时 120 元左右",
        "requirements": "希望老师能帮助做英语阅读和写作规划，线上也可以。",
        "subject": "高一英语想找会做规划的老师",
        "content": "目前阅读速度偏慢，写作思路也不够清楚，希望系统提升。",
        "unlock_fee": "100.00",
    },
    {
        "suffix": "employer_sun",
        "nickname": "孙家长",
        "real_name": "孙志远",
        "location_text": "深圳福田",
        "student_grade": "高三",
        "target_subject": "物理",
        "budget_note": "每小时 180 元左右",
        "requirements": "希望老师熟悉高考冲刺节奏，能做专题查漏补缺。",
        "subject": "高三物理冲刺需要经验老师",
        "content": "想在高考前集中补短板，优先考虑有高三冲刺经验的老师。",
        "unlock_fee": "150.00",
    },
]


def seed_demo_people():
    created_users = []

    for item in DEMO_TEACHERS:
        user, _ = CustomUser.objects.update_or_create(
            wechat_openid=f"demo_{item['suffix']}",
            defaults={
                "nickname": item["nickname"],
                "phone": None,
                "role": CustomUser.Role.TEACHER,
                "is_active": True,
                "is_demo": True,
                "is_blacklisted": False,
                "exposure_score": Decimal("98.00"),
                "completed_order_count": 0,
                "verified_review_count": 0,
                "positive_review_rate": Decimal("0.00"),
            },
        )
        UserProfile.objects.update_or_create(
            user=user,
            defaults={
                "real_name": item["real_name"],
                "location_text": item["location_text"],
                "is_chsi_verified": True,
            },
        )
        Resume.objects.update_or_create(
            user=user,
            defaults={
                "education": item["education"],
                "school": item["school"],
                "major": item["major"],
                "graduation_year": item["graduation_year"],
                "expected_subject": item["expected_subject"],
                "subject_tags": item["subject_tags"],
                "intro": item["intro"],
                "experience": item["experience"],
                "teaching_cases": item["teaching_cases"],
                "personality_traits": item["personality_traits"],
                "hobbies": item["hobbies"],
                "chsi_verification_status": Resume.ChsiStatus.VERIFIED,
                "chsi_verification_note": "演示数据：已通过认证",
            },
        )
        Post.objects.update_or_create(
            author=user,
            subject=item["subject"],
            defaults={
                "post_type": Post.PostType.STUDENT,
                "content": item["content"],
                "unlock_fee": Decimal(item["unlock_fee"]),
                "is_active": True,
            },
        )
        created_users.append(user)

    for item in DEMO_EMPLOYERS:
        user, _ = CustomUser.objects.update_or_create(
            wechat_openid=f"demo_{item['suffix']}",
            defaults={
                "nickname": item["nickname"],
                "phone": None,
                "role": CustomUser.Role.EMPLOYER,
                "is_active": True,
                "is_demo": True,
                "is_blacklisted": False,
                "exposure_score": Decimal("80.00"),
                "completed_order_count": 0,
                "verified_review_count": 0,
                "positive_review_rate": Decimal("0.00"),
            },
        )
        UserProfile.objects.update_or_create(
            user=user,
            defaults={
                "real_name": item["real_name"],
                "location_text": item["location_text"],
                "employer_student_grade": item["student_grade"],
                "employer_target_subject": item["target_subject"],
                "employer_budget_note": item["budget_note"],
                "employer_requirements": item["requirements"],
            },
        )
        Post.objects.update_or_create(
            author=user,
            subject=item["subject"],
            defaults={
                "post_type": Post.PostType.PARENT,
                "content": item["content"],
                "unlock_fee": Decimal(item["unlock_fee"]),
                "is_active": True,
            },
        )
        created_users.append(user)

    return created_users


def clear_demo_people():
    demo_users = CustomUser.objects.filter(is_demo=True)
    count = demo_users.count()
    demo_users.delete()
    return count
