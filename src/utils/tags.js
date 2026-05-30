import { getEmployerPostTypeLabel, getTeacherPostTypeLabel } from "./employer-identity";

const TAG_TONES = {
  role: "role",
  location: "location",
  goal: "goal",
  subject: "subject",
  verification: "verification",
  metric: "metric",
};

const DEFAULT_PRIORITY = {
  role: 10,
  location: 20,
  verification: 30,
  subject: 40,
  goal: 50,
  metric: 60,
};

const ROLE_LABELS = new Set(["老师找家长/学生", "家长/学生找老师"]);
const METRIC_PATTERNS = [
  /^意向\s*\d+/,
  /^成交率\s*\d+/,
  /^活跃\s*\d+/,
  /^推荐\s*\d+/,
  /^评分\s*\d+/,
  /^已认证/,
  /^演示资料$/,
  /^案例调试$/,
  /^实时预览$/,
  /^将应用到真实帖子$/,
];
const GOAL_KEYWORDS = [
  "高考冲刺",
  "中考冲刺",
  "基础提升",
  "查漏补缺",
  "周末上门",
  "线上可接",
  "一对一",
  "长期合作",
  "提分",
  "冲刺",
  "提升",
  "上门",
  "线上",
];
const SUBJECT_KEYWORDS = [
  "数学",
  "英语",
  "语文",
  "物理",
  "化学",
  "生物",
  "历史",
  "地理",
  "政治",
  "奥数",
  "编程",
  "辅导",
  "作业",
];

function getDefaultPriority(kind) {
  return DEFAULT_PRIORITY[kind] || DEFAULT_PRIORITY.metric;
}

function normalizeText(value) {
  return typeof value === "string" ? value.trim() : "";
}

function isRoleText(text) {
  return ROLE_LABELS.has(text);
}

function isMetricText(text) {
  return METRIC_PATTERNS.some((pattern) => pattern.test(text));
}

function isGoalText(text) {
  return GOAL_KEYWORDS.some((keyword) => text.includes(keyword));
}

function isSubjectText(text) {
  return SUBJECT_KEYWORDS.some((keyword) => text.includes(keyword));
}

function isVerificationText(text) {
  return text.includes("认证");
}

function isLocationText(text) {
  if (!text) return false;
  if (/[省市区县镇乡村路街道湾山站线]/.test(text)) return true;
  if (/^[\u4e00-\u9fa5]{2,8}$/.test(text) && !isGoalText(text) && !isSubjectText(text)) {
    return true;
  }
  return false;
}

function inferKindFromText(text) {
  if (isRoleText(text)) return "role";
  if (isVerificationText(text)) return "verification";
  if (isMetricText(text)) return "metric";
  if (isGoalText(text)) return "goal";
  if (isSubjectText(text)) return "subject";
  if (isLocationText(text)) return "location";
  return /^[\u4e00-\u9fa5]{2,8}$/.test(text) ? "subject" : "metric";
}

export function createTag(text, kind, options = {}) {
  const normalizedText = normalizeText(text);
  if (!normalizedText) return null;

  return {
    text: normalizedText,
    kind,
    tone: options.tone || TAG_TONES[kind] || TAG_TONES.metric,
    priority: Number.isFinite(options.priority) ? options.priority : getDefaultPriority(kind),
  };
}

export function normalizeTag(tag, options = {}) {
  if (!tag) return null;

  if (typeof tag === "string") {
    const text = normalizeText(tag);
    if (!text) return null;
    const kind = inferKindFromText(text);
    return createTag(text, kind, options);
  }

  if (typeof tag === "object") {
    const text = normalizeText(tag.text);
    if (!text) return null;
    const kind = tag.kind || inferKindFromText(text);
    return createTag(text, kind, {
      tone: tag.tone,
      priority: tag.priority,
      ...options,
    });
  }

  return null;
}

function pushUniqueTag(target, tag) {
  const normalizedTag = normalizeTag(tag);
  if (!normalizedTag) return;

  const exists = target.some(
    (item) => item.text === normalizedTag.text && item.kind === normalizedTag.kind
  );
  if (!exists) {
    target.push(normalizedTag);
  }
}

function sortTags(tags) {
  return [...tags].sort((left, right) => {
    if (left.priority !== right.priority) {
      return left.priority - right.priority;
    }
    return left.text.localeCompare(right.text, "zh-CN");
  });
}

export function formatPostTypeLabel(post) {
  if (post?.post_type_text) return post.post_type_text;
  if (post?.post_type_display) return post.post_type_display;
  if (post?.post_type === "parent") return getEmployerPostTypeLabel(post?.author_employer_identity);
  if (post?.post_type === "student") return getTeacherPostTypeLabel(post?.target_employer_identity);
  if (post?.author_role === "teacher") return getTeacherPostTypeLabel(post?.target_employer_identity);
  if (post?.author_role === "employer") return getEmployerPostTypeLabel(post?.author_employer_identity);
  return "";
}

function inferGoalText(post) {
  if (post?.goal_text) return normalizeText(post.goal_text);

  const haystacks = [post?.subject, post?.content];
  for (const haystack of haystacks) {
    const text = normalizeText(haystack);
    if (!text) continue;
    const matchedKeyword = GOAL_KEYWORDS.find((keyword) => text.includes(keyword));
    if (matchedKeyword) {
      return matchedKeyword;
    }
  }

  return "";
}

function getLocationText(post) {
  const parts = [
    post?.location_district,
    post?.location_subway_station,
    post?.location_text,
  ].filter(Boolean);
  return parts.join(" / ").trim();
}

function getSubjectText(post) {
  return normalizeText(post?.subject_tag);
}

export function createVerificationTag({
  school = "",
  verificationStatus = "",
  isVerified = false,
  priority,
} = {}) {
  const verified = isVerified || verificationStatus === "verified";
  if (!verified) return null;

  const normalizedSchool = normalizeText(school);
  const text = normalizedSchool
    ? `${normalizedSchool}/已认证`
    : "学校/已认证";

  return createTag(text, "verification", { priority });
}

export function buildPostTags(post, options = {}) {
  const tags = [];
  const previewTags = Array.isArray(post?.preview_tags) ? post.preview_tags : [];

  previewTags.forEach((tag) => {
    pushUniqueTag(tags, tag);
  });

  if (!tags.some((tag) => tag.kind === "role")) {
    pushUniqueTag(tags, createTag(formatPostTypeLabel(post), "role"));
  }

  if (!tags.some((tag) => tag.kind === "location")) {
    pushUniqueTag(tags, createTag(getLocationText(post), "location"));
  }

  if (!tags.some((tag) => tag.kind === "verification")) {
    const shouldShowVerificationTag =
      options.showVerificationTag ??
      post?.show_verification_tag ??
      post?.author_show_verification_tag ??
      false;
    pushUniqueTag(
      tags,
      shouldShowVerificationTag
        ? createVerificationTag({
            school:
              options.school ??
              post?.author_verified_school_name ??
              post?.verified_school_name ??
              post?.author_school ??
              post?.school,
            verificationStatus:
              options.verificationStatus ??
              post?.author_email_verification_status,
            isVerified:
              options.isVerified ??
              post?.author_is_student_verified ??
              post?.is_student_verified,
          })
        : null
    );
  }

  if (!tags.some((tag) => tag.kind === "subject")) {
    pushUniqueTag(tags, createTag(getSubjectText(post), "subject"));
  }

  if (!tags.some((tag) => tag.kind === "goal")) {
    pushUniqueTag(tags, createTag(inferGoalText(post), "goal"));
  }

  if (!tags.some((tag) => tag.text.startsWith("意向 "))) {
    const activeCandidateCount = Number(post?.active_candidate_count);
    if (Number.isFinite(activeCandidateCount)) {
      pushUniqueTag(tags, createTag(`意向 ${activeCandidateCount}`, "metric"));
    }
  }

  if (!tags.some((tag) => tag.text.startsWith("成交率"))) {
    const successRate = Number(post?.author_success_rate);
    if (Number.isFinite(successRate)) {
      pushUniqueTag(tags, createTag(`成交率 ${successRate.toFixed(0)}%`, "metric"));
    }
  }

  if (post?.author_is_demo) {
    pushUniqueTag(tags, createTag("演示资料", "metric"));
  }

  const max = Number.isFinite(options.max) ? options.max : 5;
  return sortTags(tags).slice(0, max);
}

export function buildTeacherProfileTags(resume, options = {}) {
  const tags = [];
  const max = Number.isFinite(options.max) ? options.max : 4;

  pushUniqueTag(
    tags,
    createVerificationTag({
      school: options.school ?? resume?.verified_school_name ?? resume?.school,
      verificationStatus: options.verificationStatus ?? resume?.email_verification_status,
      isVerified: options.isVerified ?? resume?.is_student_verified,
      priority: 20,
    })
  );

  (Array.isArray(resume?.subject_tags) ? resume.subject_tags : []).forEach((tagText, index) => {
    pushUniqueTag(tags, createTag(tagText, "subject", { priority: 30 + index }));
  });

  return sortTags(tags).slice(0, max);
}

export function buildEmployerProfileTags(profile, options = {}) {
  const tags = [];
  const max = Number.isFinite(options.max) ? options.max : 4;

  pushUniqueTag(tags, createTag(profile?.location_text, "location", { priority: 10 }));
  pushUniqueTag(tags, createTag(profile?.employer_target_subject, "subject", { priority: 20 }));
  pushUniqueTag(tags, createTag(profile?.employer_student_grade, "metric", { priority: 30 }));

  return sortTags(tags).slice(0, max);
}
