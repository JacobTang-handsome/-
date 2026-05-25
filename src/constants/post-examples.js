export const TEACHER_POST_EXAMPLES = [
  {
    id: "teacher-example-math",
    author_name: "李老师",
    author_role_text: "老师",
    score_label: "推荐度",
    score: 98,
    subject: "初中数学一对一，擅长基础提升和题型梳理",
    content: "可辅导初一到初三数学，支持线上或线下面授，课后会同步学习反馈。",
    unlock_fee: 120,
    post_type_text: "老师找家长/学生",
    location: { latitude: 31.2397, longitude: 121.4998 },
    location_province: "上海市",
    location_city: "上海市",
    location_district: "浦东新区",
    location_street: "陆家嘴街道",
    location_subway_station: "陆家嘴",
    location_subway_line: "2号线",
    location_text: "世纪大道附近",
    subject_tag: "初中数学",
    goal_text: "基础提升",
    show_verification_tag: true,
    author_school: "北京大学",
    author_chsi_verification_status: "verified",
    time_text: "示例 · 今天",
    preview_tags: ["老师找家长/学生", "浦东新区", "基础提升"],
  },
  {
    id: "teacher-example-physics",
    author_name: "王老师",
    author_role_text: "老师",
    score_label: "推荐度",
    score: 95,
    subject: "高中物理冲刺辅导，可按专题定制复习计划",
    content: "适合高二高三阶段查漏补缺，擅长力学、电学与综合题提分。",
    unlock_fee: 180,
    post_type_text: "老师找家长/学生",
    location: { latitude: 22.5405, longitude: 113.9536 },
    location_province: "广东省",
    location_city: "深圳市",
    location_district: "南山区",
    location_street: "粤海街道",
    location_subway_station: "后海",
    location_subway_line: "11号线",
    location_text: "深圳湾科技生态园附近",
    subject_tag: "高中物理",
    goal_text: "高考冲刺",
    show_verification_tag: true,
    author_school: "北京大学",
    author_chsi_verification_status: "verified",
    time_text: "示例 · 2天前",
    preview_tags: ["老师找家长/学生", "南山区", "高考冲刺"],
  },
];

export const EMPLOYER_POST_EXAMPLES = [
  {
    id: "employer-example-math",
    author_name: "陈家长",
    author_role_text: "家长/学生",
    score_label: "活跃度",
    score: 86,
    subject: "初二数学希望找长期稳定老师，周末可上门",
    content: "孩子目前几何和函数较弱，希望老师耐心一些，能帮助建立解题思路。",
    unlock_fee: 150,
    post_type_text: "家长/学生找老师",
    location: { latitude: 31.1839, longitude: 121.4547 },
    location_province: "上海市",
    location_city: "上海市",
    location_district: "徐汇区",
    location_street: "徐汇滨江",
    location_subway_station: "徐家汇",
    location_subway_line: "9号线",
    location_text: "龙腾大道附近",
    subject_tag: "初二数学",
    goal_text: "周末上门",
    show_verification_tag: false,
    time_text: "示例 · 昨天",
    preview_tags: ["家长/学生找老师", "徐汇区", "周末上门"],
  },
  {
    id: "employer-example-english",
    author_name: "林同学",
    author_role_text: "家长/学生",
    score_label: "活跃度",
    score: 91,
    subject: "高中英语阅读和写作薄弱，想找能制定计划的老师",
    content: "目前阅读理解正确率不稳定，希望老师能按周给训练安排。",
    unlock_fee: 160,
    post_type_text: "家长/学生找老师",
    location: { latitude: 30.2803, longitude: 120.1536 },
    location_province: "浙江省",
    location_city: "杭州市",
    location_district: "拱墅区",
    location_street: "西湖文化广场",
    location_subway_station: "",
    location_subway_line: "",
    location_text: "环城北路附近",
    subject_tag: "高中英语",
    goal_text: "线上可接",
    show_verification_tag: false,
    time_text: "示例 · 3天前",
    preview_tags: ["家长/学生找老师", "杭州市", "线上可接"],
  },
];

export function getRolePostExamples(role) {
  return role === "teacher" ? TEACHER_POST_EXAMPLES : EMPLOYER_POST_EXAMPLES;
}

export function getCounterpartyPostExamples(role) {
  return role === "teacher" ? EMPLOYER_POST_EXAMPLES : TEACHER_POST_EXAMPLES;
}

export function getExamplePostById(id) {
  const allExamples = [...TEACHER_POST_EXAMPLES, ...EMPLOYER_POST_EXAMPLES];
  const example = allExamples.find((item) => String(item.id) === String(id));
  if (!example) return null;

  return {
    ...example,
    is_example: true,
    author_role: example.author_role_text === "老师" ? "teacher" : "employer",
    author_is_chsi_verified: example.author_chsi_verification_status === "verified",
    author_total_score: example.score,
    author_exposure_score: example.score,
    author_success_rate: 92,
    author_completed_order_count: 12,
    active_candidate_count: 3,
    viewer_intent_status: "",
    has_active_order: false,
    created_at: "",
  };
}

export function getExamplePublicProfileByPostId(id) {
  const post = getExamplePostById(id);
  if (!post) return null;

  const isTeacher = post.author_role === "teacher";

  return {
    user_summary: {
      id: `example-author:${id}`,
      nickname: post.author_name,
      avatar_url: post.author_avatar_url || "",
      role: post.author_role,
      is_demo: true,
      total_score: post.author_total_score || post.score || 0,
      completed_order_count: post.author_completed_order_count || 0,
      verified_review_count: isTeacher ? 18 : 6,
      verified_review_avg_score: isTeacher ? "4.90" : "4.70",
      positive_review_rate: isTeacher ? "96.00" : "92.00",
      cancel_or_fail_count: isTeacher ? 1 : 0,
      exposure_score: post.author_exposure_score || post.score || 0,
      success_rate: post.author_success_rate || 92,
    },
    profile: {
      location: post.location,
      location_province: post.location_province || "",
      location_city: post.location_city || "",
      location_district: post.location_district || "",
      location_street: post.location_street || "",
      location_subway_station: post.location_subway_station || "",
      location_subway_line: post.location_subway_line || "",
      location_text: post.location_text || "",
      employer_student_grade: isTeacher ? "" : "初二",
      employer_target_subject: isTeacher ? "" : (post.subject?.includes("英语") ? "英语" : "数学"),
      employer_budget_note: isTeacher ? "" : `每小时 ${post.unlock_fee || 150}`,
      employer_requirements: isTeacher ? "" : (post.content || ""),
    },
    resume: isTeacher
      ? {
          education: "bachelor",
          education_display: "本科",
          school: post.author_school || "北京大学",
          major: "数学与应用数学",
          graduation_year: 2022,
          expected_subject: post.subject?.includes("英语") ? "英语" : "数学",
          subject_tags: post.preview_tags?.slice(1, 3) || ["一对一", "提分"],
          intro: post.content || "",
          experience: "3年家教与校内辅导经验。",
          teaching_cases: "带过多名基础薄弱学生在一个学期内稳定提升。",
          teaching_years: 3,
          personality_traits: "耐心、细致、反馈及时",
          hobbies: "阅读、跑步",
          chsi_verification_status: "verified",
          chsi_verification_note: "示例资料：已认证",
          chsi_last_verified_at: "",
        }
      : null,
    active_posts: [post],
  };
}

export function buildDraftPreviewPost(role, form = {}) {
  const template = getRolePostExamples(role)[0];
  return {
    ...template,
    id: `draft-preview-${role || "unknown"}`,
    subject: form.subject?.trim() || template.subject,
    content: form.content?.trim() || template.content,
    unlock_fee: form.unlock_fee || template.unlock_fee,
    location: form.location || template.location,
    location_province: form.location_province?.trim() || template.location_province,
    location_city: form.location_city?.trim() || template.location_city,
    location_district: form.location_district?.trim() || template.location_district,
    location_street: form.location_street?.trim() || template.location_street,
    location_subway_station: form.location_subway_station?.trim() || template.location_subway_station,
    location_subway_line: form.location_subway_line?.trim() || template.location_subway_line,
    location_text: form.location_text?.trim() || template.location_text,
    subject_tag: form.subject_tag?.trim() || template.subject_tag,
    goal_text: form.goal_text?.trim() || template.goal_text,
    show_verification_tag: !!form.show_verification_tag,
    time_text: "实时预览",
    preview_tags: [
      role === "teacher" ? "老师找家长/学生" : "家长/学生找老师",
      form.location_district?.trim() || template.location_district,
      "将应用到真实帖子",
    ],
  };
}
