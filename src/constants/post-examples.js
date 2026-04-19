export const TEACHER_POST_EXAMPLES = [
  {
    id: "teacher-example-math",
    author_name: "李老师",
    author_role_text: "老师",
    score_label: "推荐度",
    score: 98,
    subject: "初中数学一对一，擅长基础提升和题型梳理",
    content:
      "可辅导初一到初三数学，适合基础薄弱、想补齐知识漏洞的学生，支持线上或线下上门，课后会同步学习反馈。",
    unlock_fee: 120,
    post_type_text: "老师找家长/学生",
    location: "上海浦东",
    author_school: "北京大学",
    author_chsi_verification_status: "verified",
    time_text: "示例 · 今天",
    preview_tags: ["老师找家长/学生", "上海浦东", "基础提升"],
  },
  {
    id: "teacher-example-physics",
    author_name: "王老师",
    author_role_text: "老师",
    score_label: "推荐度",
    score: 95,
    subject: "高中物理冲刺辅导，可按专题定制复习计划",
    content:
      "适合高二高三阶段查漏补缺，擅长力学、电学与综合题提分，也可配合月考节奏安排训练，帮助学生建立解题框架。",
    unlock_fee: 180,
    post_type_text: "老师找家长/学生",
    location: "深圳南山",
    author_school: "北京大学",
    author_chsi_verification_status: "verified",
    time_text: "示例 · 2天前",
    preview_tags: ["老师找家长/学生", "深圳南山", "高考冲刺"],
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
    content:
      "孩子目前几何和函数较薄弱，希望老师耐心一些，能帮助建立解题思路并定期反馈学习情况，优先考虑有初中带课经验的老师。",
    unlock_fee: 150,
    post_type_text: "家长/学生找老师",
    location: "上海徐汇",
    time_text: "示例 · 昨天",
    preview_tags: ["家长/学生找老师", "上海徐汇", "周末上门"],
  },
  {
    id: "employer-example-english",
    author_name: "林同学",
    author_role_text: "家长/学生",
    score_label: "活跃度",
    score: 91,
    subject: "高中英语阅读和写作薄弱，想找能制定计划的老师",
    content:
      "目前阅读理解正确率不稳定，作文模板感较重，希望老师能按周给训练安排，线上授课也可以，最好有高三辅导经验。",
    unlock_fee: 160,
    post_type_text: "家长/学生找老师",
    location: "杭州西湖",
    time_text: "示例 · 3天前",
    preview_tags: ["家长/学生找老师", "杭州西湖", "线上可接受"],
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
  const post = getExamplePostById(id) || pickFallbackExample(id);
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
    profile: isTeacher
      ? {
          location_text: post.location || "上海",
          employer_student_grade: "",
          employer_target_subject: "",
          employer_budget_note: "",
          employer_requirements: "",
        }
      : {
          location_text: post.location || "上海",
          employer_student_grade: "初二",
          employer_target_subject: post.subject?.includes("英语") ? "英语" : "数学",
          employer_budget_note: `每小时 ${post.unlock_fee || 150}`,
          employer_requirements: post.content || "希望长期稳定合作，愿意按周同步学习反馈。",
        },
    resume: isTeacher
      ? {
          education: "本科",
          school: post.author_school || "北京大学",
          major: "数学与应用数学",
          graduation_year: 2022,
          expected_subject: post.subject?.includes("英语") ? "英语" : "数学",
          subject_tags: post.preview_tags?.slice(1, 3) || ["一对一", "提分"],
          intro: post.content || "认真负责，注重建立知识框架。",
          experience: "3 年家教与校内辅导经验，擅长查漏补缺与阶段性提分。",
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

function pickFallbackExample(seedValue) {
  const allExamples = [...TEACHER_POST_EXAMPLES, ...EMPLOYER_POST_EXAMPLES];
  if (!allExamples.length) return null;

  const seed = String(seedValue || "example")
    .split("")
    .reduce((total, char) => total + char.charCodeAt(0), 0);

  return allExamples[seed % allExamples.length];
}

export function buildDraftPreviewPost(role, form = {}) {
  const template = getRolePostExamples(role)[0];
  return {
    ...template,
    id: `draft-preview-${role || "unknown"}`,
    subject: form.subject?.trim() || template.subject,
    content: form.content?.trim() || template.content,
    unlock_fee: form.unlock_fee || template.unlock_fee,
    time_text: "实时预览",
    preview_tags: [
      role === "teacher" ? "老师找家长/学生" : "家长/学生找老师",
      template.location,
      "将应用到真实帖子",
    ],
  };
}
