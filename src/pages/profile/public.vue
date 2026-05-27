<template>
  <view class="page">
    <SharedTransitionOverlay :state="overlayState" />

    <view v-if="loading" class="hero-card feedback-card feedback-skeleton">
      <view class="hero-top">
        <view class="hero-avatar feedback-skeleton-block"></view>
        <view class="hero-copy">
          <view class="hero-line short feedback-skeleton-block"></view>
          <view class="hero-line feedback-skeleton-block"></view>
        </view>
      </view>
      <view class="hero-stats">
        <view v-for="n in 4" :key="n" class="stat-card feedback-skeleton-block"></view>
      </view>
    </view>

    <view v-else-if="loadError" class="state-card feedback-card">
      <text class="state-title">个人主页暂时无法打开</text>
      <text class="state-text">{{ loadError }}</text>
      <button class="ghost-btn feedback-button" @click="goBack">返回上一页</button>
    </view>

    <template v-else-if="userSummary">
      <view class="hero-card feedback-card stage" :class="{ revealed: heroVisible }">
        <view class="hero-top">
          <view
            id="shared-public-avatar"
            class="hero-avatar"
            :class="{ 'shared-node-hidden': avatarLocked }"
          >
            <image
              v-if="displayAvatarUrl"
              class="hero-avatar-image"
              :src="displayAvatarUrl"
              mode="aspectFill"
              @error="handleAvatarError"
            />
            <text v-else class="hero-avatar-text">{{ displayAvatarText }}</text>
          </view>

          <view class="hero-copy">
            <text class="hero-name">{{ userSummary.nickname || "匿名用户" }}</text>
            <text class="hero-role">{{ roleLabel }}</text>
            <text v-if="profile?.location_text" class="hero-location">{{ profile.location_text }}</text>
            <view v-if="verificationBadge" class="hero-tag-list">
              <text class="tag" :class="getTagToneClass(verificationBadge)">{{ verificationBadge.text }}</text>
            </view>
            <text v-if="headlineText" class="hero-headline">{{ headlineText }}</text>
          </view>
        </view>

        <view class="hero-stats">
          <view class="stat-card">
            <text class="stat-value">{{ displayScore }}</text>
            <text class="stat-label">{{ isTeacher ? "平台推荐度" : "发布活跃度" }}</text>
          </view>
          <view class="stat-card">
            <text class="stat-value">{{ userSummary.completed_order_count || 0 }}</text>
            <text class="stat-label">完成订单</text>
          </view>
          <view class="stat-card">
            <text class="stat-value">{{ formatPercent(userSummary.success_rate) }}</text>
            <text class="stat-label">成交率</text>
          </view>
          <view class="stat-card stat-card--link feedback-button" @click="openVerifiedReviews">
            <text class="stat-value">{{ userSummary.verified_review_count || 0 }}</text>
            <text class="stat-label">有效评价</text>
          </view>
        </view>
      </view>

      <view class="summary-card feedback-card stage" :class="{ revealed: summaryVisible }">
        <view class="section-head">
          <text class="section-title">{{ isTeacher ? "身份摘要" : "公开资料" }}</text>
          <text class="section-subtitle">
            {{ isTeacher ? "先快速了解对方的教学背景，再决定要不要继续看完整简历。" : "这里展示对方公开可见的基础资料与需求摘要。" }}
          </text>
        </view>

        <view class="summary-grid">
          <view v-for="item in summaryItems" :key="item.label" class="summary-item">
            <text class="summary-label">{{ item.label }}</text>
            <text class="summary-value">{{ item.value }}</text>
          </view>
        </view>

        <view v-if="summaryTags.length" class="tag-list">
          <text
            v-for="tag in summaryTags"
            :key="`${tag.kind}-${tag.text}`"
            class="tag"
            :class="getTagToneClass(tag)"
          >
            {{ tag.text }}
          </text>
        </view>

        <view v-if="summaryDescription" class="copy-block compact-block">
          <text class="copy-title">{{ isTeacher ? "一句话简介" : "需求摘要" }}</text>
          <text class="copy-text">{{ summaryDescription }}</text>
        </view>

        <button
          v-if="showResumeAnchor"
          class="resume-entry-btn feedback-button"
          :class="{ anchored: resumeAnchorVisited }"
          @click="scrollToResumeDetail"
        >
          {{ resumeAnchorVisited ? "已定位到完整简历" : "查看完整简历" }}
        </button>
      </view>

      <view
        v-if="showTeacherResumeDetail"
        id="resume-detail"
        class="section-card feedback-card stage"
        :class="{
          revealed: detailVisible,
          highlighted: resumeAnchorHighlighted,
        }"
      >
        <view class="section-head">
          <text class="section-title">完整简历</text>
          <text class="section-subtitle">以下内容为对方公开简历。</text>
        </view>

        <view v-if="resumeCardItems.length" class="detail-block">
          <text class="detail-block-title">教学名片</text>
          <view class="info-grid">
            <view v-for="item in resumeCardItems" :key="item.label" class="info-row">
              <text class="info-label">{{ item.label }}</text>
              <text class="info-value">{{ item.value }}</text>
            </view>
          </view>
          <view v-if="resumeTagList.length" class="tag-list">
            <text
              v-for="tag in resumeTagList"
              :key="`${tag.kind}-${tag.text}`"
              class="tag"
              :class="getTagToneClass(tag)"
            >
              {{ tag.text }}
            </text>
          </view>
        </view>

        <view v-if="resume?.intro" class="detail-block">
          <text class="detail-block-title">个人介绍</text>
          <text class="copy-text">{{ resume.intro }}</text>
        </view>

        <view v-if="resume?.experience" class="detail-block">
          <text class="detail-block-title">教学经历</text>
          <text class="copy-text">{{ resume.experience }}</text>
        </view>

        <view v-if="resume?.teaching_cases" class="detail-block">
          <text class="detail-block-title">教学案例</text>
          <text class="copy-text">{{ resume.teaching_cases }}</text>
        </view>

        <view v-if="resumeStyleText" class="detail-block">
          <text class="detail-block-title">风格与补充</text>
          <text class="copy-text">{{ resumeStyleText }}</text>
        </view>
      </view>

      <view v-else class="section-card feedback-card stage" :class="{ revealed: detailVisible }">
        <view class="section-head">
          <text class="section-title">公开资料</text>
          <text class="section-subtitle">雇主角色只展示基础资料与需求说明，不提供完整简历视图。</text>
        </view>

        <view class="copy-block">
          <text class="copy-title">需求说明</text>
          <text class="copy-text">{{ profile?.employer_requirements || "对方暂未填写更多需求说明。" }}</text>
        </view>
      </view>

      <view class="section-card feedback-card stage" :class="{ revealed: detailVisible }">
        <view class="section-head">
          <text class="section-title">当前公开帖子</text>
          <text class="section-subtitle">仍然可见、并且对你开放浏览的内容会展示在这里。</text>
        </view>

        <view v-if="!activePosts.length" class="empty-box">
          <text class="empty-text">当前没有可展示的公开帖子。</text>
        </view>

        <PostFeedbackCard
          v-for="item in displayActivePosts"
          :key="item.id"
          :post="item"
          :show-actions="false"
          :show-favorite="false"
          @select="openPostDetail(item.id, $event)"
        />
      </view>

      <button
        v-if="showResumeAnchor && detailVisible"
        class="floating-anchor feedback-button"
        :class="{ anchored: resumeAnchorVisited }"
        @click="scrollToResumeDetail"
      >
        {{ resumeAnchorVisited ? "已定位到完整简历" : "查看完整简历" }}
      </button>
    </template>
  </view>
</template>

<script setup>
import { computed, getCurrentInstance, nextTick, ref } from "vue";
import { onLoad, onReady } from "@dcloudio/uni-app";

import SharedTransitionOverlay from "@/components/SharedTransitionOverlay.vue";
import PostFeedbackCard from "@/components/PostFeedbackCard.vue";
import { getPublicProfile } from "@/api/profiles";
import { getExamplePublicProfileByPostId } from "@/constants/post-examples";
import { useSessionStore } from "@/store/session";
import { debugImageUrl, normalizeImageUrl } from "@/utils/image-url";
import {
  buildEmployerProfileTags,
  buildTeacherProfileTags,
  createVerificationTag,
} from "@/utils/tags";
import {
  buildSettledStyle,
  buildTranslateStyle,
  clearSharedTransition,
  getSharedTransition,
  isSharedTransitionFresh,
  measureNodes,
  stageSharedTransition,
  updateSharedTransitionTargets,
  waitForTransitionFrame,
} from "@/utils/shared-transition";

const instance = getCurrentInstance();
const session = useSessionStore();

const loading = ref(true);
const loadError = ref("");
const currentUserId = ref("");
const currentExampleId = ref("");
const currentTransitionId = ref("");
const pageReady = ref(false);
const transitionHandled = ref(false);
const avatarLocked = ref(false);
const overlayState = ref(null);
const payload = ref(null);
const heroVisible = ref(false);
const summaryVisible = ref(false);
const detailVisible = ref(false);
const contentRevealStarted = ref(false);
const resumeAnchorVisited = ref(false);
const resumeAnchorHighlighted = ref(false);

let revealFailSafeTimer = null;

const platformSettings = computed(() => session.state.platformSettings || {});
const exampleEnabled = computed(() => !!platformSettings.value.enable_example_mode);
const userSummary = computed(() => payload.value?.user_summary || null);
const profile = computed(() => payload.value?.profile || null);
const resume = computed(() => payload.value?.resume || null);
const activePosts = computed(() => payload.value?.active_posts || []);
const isTeacher = computed(() => userSummary.value?.role === "teacher");
const displayAvatarText = computed(() => (userSummary.value?.nickname || "匿").slice(0, 1));
const displayAvatarUrl = computed(() => normalizeImageUrl(userSummary.value?.avatar_url, {
  label: "public-profile.avatar_url",
}));
const roleLabel = computed(() => (isTeacher.value ? "老师身份" : "家长/学生"));
const displayScore = computed(() => {
  if (!userSummary.value) return "0.00";
  const score = isTeacher.value ? userSummary.value.total_score : userSummary.value.exposure_score;
  const amount = Number(score);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
});
const headlineText = computed(() => {
  if (isTeacher.value) {
    return resume.value?.intro || "";
  }
  return profile.value?.employer_requirements || "";
});
const verificationBadge = computed(() => (
  isTeacher.value
    ? createVerificationTag({
        school: resume.value?.school,
        verificationStatus: resume.value?.chsi_verification_status,
      })
    : null
));
const showTeacherResumeDetail = computed(() => isTeacher.value && !!resume.value);
const showResumeAnchor = computed(() => showTeacherResumeDetail.value);
const displayActivePosts = computed(() => {
  if (!isTeacher.value) return activePosts.value;

  return activePosts.value.map((item) => ({
    ...item,
    author_school: resume.value?.school || "",
    author_chsi_verification_status: resume.value?.chsi_verification_status || "",
    author_is_chsi_verified: resume.value?.chsi_verification_status === "verified",
  }));
});
const summaryItems = computed(() => {
  if (isTeacher.value) {
    return [
      { label: "主打科目", value: resume.value?.expected_subject || "未填写" },
      { label: "学历", value: resume.value?.education_display || resume.value?.education || "未填写" },
      { label: "学校", value: resume.value?.school || "未填写" },
      { label: "教龄", value: formatYears(resume.value?.teaching_years) },
      { label: "认证状态", value: formatVerifyStatus(resume.value) || "未填写" },
    ].filter((item) => item.value && item.value !== "未填写");
  }

  return [
    { label: "地区", value: profile.value?.location_text || "未填写" },
    { label: "学生年级", value: profile.value?.employer_student_grade || "未填写" },
    { label: "目标科目", value: profile.value?.employer_target_subject || "未填写" },
    { label: "预算说明", value: profile.value?.employer_budget_note || "未填写" },
  ].filter((item) => item.value && item.value !== "未填写");
});
const summaryTags = computed(() => {
  if (isTeacher.value) {
    return buildTeacherProfileTags(resume.value, { max: 4 });
  }

  return buildEmployerProfileTags(profile.value, { max: 4 });
});
const summaryDescription = computed(() => {
  if (isTeacher.value) {
    return resume.value?.intro || "";
  }
  return profile.value?.employer_requirements || "";
});
const resumeCardItems = computed(() => {
  if (!resume.value) return [];

  return [
    { label: "学历", value: resume.value.education },
    { label: "学校", value: resume.value.school },
    { label: "专业", value: resume.value.major },
    { label: "毕业年份", value: resume.value.graduation_year ? String(resume.value.graduation_year) : "" },
    { label: "教龄", value: formatYears(resume.value.teaching_years, false) },
    { label: "主打科目", value: resume.value.expected_subject },
    { label: "认证状态", value: formatVerifyStatus(resume.value) },
  ].filter((item) => item.value);
});
const resumeTagList = computed(() => {
  if (!resume.value) return [];
  return buildTeacherProfileTags(resume.value, { max: 4 });
});
const resumeStyleText = computed(() => {
  if (!resume.value) return "";
  const parts = [];
  if (resume.value.personality_traits) parts.push(resume.value.personality_traits);
  if (resume.value.hobbies) parts.push(resume.value.hobbies);
  return parts.join(" · ");
});

onLoad(async (options) => {
  if (!options?.id && !options?.exampleId) {
    loading.value = false;
    loadError.value = "缺少用户参数。";
    return;
  }

  currentUserId.value = options?.id ? String(options.id) : "";
  currentExampleId.value = options?.exampleId ? decodeURIComponent(options.exampleId) : "";
  currentTransitionId.value = options.transitionId ? decodeURIComponent(options.transitionId) : "";
  await loadProfile(currentUserId.value, currentExampleId.value);
  await maybeStartAvatarTransition();
});

onReady(async () => {
  pageReady.value = true;
  await maybeStartAvatarTransition();
});

async function loadProfile(userId, exampleId = "") {
  loading.value = true;
  loadError.value = "";
  heroVisible.value = false;
  summaryVisible.value = false;
  detailVisible.value = false;
  contentRevealStarted.value = false;
  resumeAnchorVisited.value = false;
  resumeAnchorHighlighted.value = false;
  clearRevealFailSafe();

  try {
    if (exampleId) {
      if (!exampleEnabled.value) {
        throw new Error("案例模式暂未开放");
      }
      const examplePayload = getExamplePublicProfileByPostId(exampleId);
      if (!examplePayload) {
        throw new Error("示例主页数据不存在");
      }
      payload.value = examplePayload;
      return;
    }

    payload.value = await getPublicProfile(Number(userId));
  } catch (error) {
    payload.value = null;
    loadError.value = error.message || "公开资料加载失败";
  } finally {
    loading.value = false;
  }
}

async function maybeStartAvatarTransition() {
  if (transitionHandled.value) return;
  if (!pageReady.value || loading.value || !userSummary.value) return;

  transitionHandled.value = true;
  scheduleRevealFailSafe();

  try {
    const transition = getSharedTransition(currentTransitionId.value);

    if (
      !currentTransitionId.value ||
      !transition ||
      transition.kind !== "author-to-public" ||
      !isSharedTransitionFresh(transition) ||
      !transition.source?.avatar
    ) {
      revealProfileContent();
      clearSharedTransition(currentTransitionId.value);
      return;
    }

    await nextTick();
    await waitForTransitionFrame(24);

    const rects = await measureNodes(instance?.proxy, {
      avatar: "#shared-public-avatar",
    });

    if (!rects.avatar) {
      revealProfileContent();
      clearSharedTransition(currentTransitionId.value);
      return;
    }

    updateSharedTransitionTargets(currentTransitionId.value, {
      avatar: rects.avatar,
    });

    avatarLocked.value = true;
    overlayState.value = {
      visible: true,
      avatar: {
        style: buildTranslateStyle(transition.source.avatar, rects.avatar, {
          borderRadius: "999px",
          transition: "transform 300ms cubic-bezier(0.2, 0.8, 0.2, 1)",
        }),
        url: normalizeImageUrl(transition.source.avatarUrl || userSummary.value.avatar_url, {
          label: "public-profile.transition_avatar_url",
        }),
        text: transition.source.avatarText || displayAvatarText.value,
        textStyle: {
          fontSize: "28px",
        },
      },
    };

    await waitForTransitionFrame(30);

    overlayState.value = {
      visible: true,
      avatar: {
        ...overlayState.value.avatar,
        style: buildSettledStyle(rects.avatar, {
          borderRadius: "999px",
          transition: "transform 300ms cubic-bezier(0.2, 0.8, 0.2, 1)",
        }),
      },
    };

    setTimeout(() => {
      overlayState.value = null;
      avatarLocked.value = false;
      revealProfileContent();
      clearSharedTransition(currentTransitionId.value);
    }, 320);
  } catch (error) {
    overlayState.value = null;
    avatarLocked.value = false;
    revealProfileContent();
    clearSharedTransition(currentTransitionId.value);
    console.error("public-profile transition failed", error);
  }
}

function revealProfileContent() {
  if (contentRevealStarted.value) return;
  contentRevealStarted.value = true;
  clearRevealFailSafe();
  heroVisible.value = true;
  setTimeout(() => {
    summaryVisible.value = true;
  }, 90);
  setTimeout(() => {
    detailVisible.value = true;
  }, 180);
}

function handleAvatarError(event) {
  debugImageUrl("public-profile.avatar_url.error", userSummary.value?.avatar_url, displayAvatarUrl.value, {
    event,
  });
}

function scheduleRevealFailSafe(delay = 520) {
  clearRevealFailSafe();
  revealFailSafeTimer = setTimeout(() => {
    overlayState.value = null;
    avatarLocked.value = false;
    revealProfileContent();
    clearSharedTransition(currentTransitionId.value);
  }, delay);
}

function clearRevealFailSafe() {
  if (!revealFailSafeTimer) return;
  clearTimeout(revealFailSafeTimer);
  revealFailSafeTimer = null;
}

function scrollToResumeDetail() {
  if (!showResumeAnchor.value) return;

  resumeAnchorVisited.value = true;
  resumeAnchorHighlighted.value = true;

  uni.pageScrollTo({
    selector: "#resume-detail",
    duration: 280,
  });

  setTimeout(() => {
    resumeAnchorHighlighted.value = false;
  }, 1800);
}

function formatPercent(value) {
  const amount = Number(value);
  return Number.isFinite(amount) ? `${amount.toFixed(0)}%` : "0%";
}

function formatYears(value, withUnit = true) {
  const amount = Number(value);
  if (!Number.isFinite(amount) || amount <= 0) {
    return withUnit ? "未填写" : "";
  }
  return withUnit ? `${amount} 年` : `${amount} 年`;
}

function formatVerifyStatus(resumeValue) {
  if (!resumeValue) return "";
  if (resumeValue.chsi_verification_note) return resumeValue.chsi_verification_note;

  const statusMap = {
    verified: "已认证",
    pending: "认证中",
    rejected: "未通过",
    not_submitted: "未提交",
  };
  return statusMap[resumeValue.chsi_verification_status] || "";
}

function getTagToneClass(tag) {
  return `tag--${tag?.tone || "metric"}`;
}

function openPostDetail(postId, eventPayload = null) {
  const transitionId = eventPayload?.transitionSource
    ? stageSharedTransition({
        kind: "post-to-detail",
        route: "/pages/post/detail",
        source: eventPayload.transitionSource,
        meta: {
          postId,
        },
      })
    : "";
  const query = transitionId ? `&transitionId=${encodeURIComponent(transitionId)}` : "";
  uni.navigateTo({
    url: `/pages/post/detail?id=${postId}${query}`,
  });
}

function openVerifiedReviews() {
  if (!userSummary.value?.id) return;
  const title = userSummary.value.nickname || "用户";
  uni.navigateTo({
      url: `/packageProfile/reviews?userId=${userSummary.value.id}&title=${encodeURIComponent(title)}`,
  });
}

function goBack() {
  uni.navigateBack();
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx 24rpx 120rpx;
  box-sizing: border-box;
  background: linear-gradient(180deg, var(--brand-surface) 0%, #ffffff 36%, var(--brand-page-end-soft) 100%);
}

.hero-card,
.summary-card,
.section-card,
.state-card {
  border-radius: 28rpx;
  padding: 28rpx;
  background: #ffffff;
}

.summary-card,
.section-card {
  margin-top: 22rpx;
}

.stage {
  opacity: 0;
  transform: translateY(10rpx);
  transition: opacity 180ms ease, transform 180ms ease;
}

.stage.revealed {
  opacity: 1;
  transform: translateY(0);
}

.hero-top {
  display: flex;
  align-items: center;
  gap: 24rpx;
}

.hero-avatar {
  width: 148rpx;
  height: 148rpx;
  border-radius: 9999rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: linear-gradient(135deg, var(--brand-surface-strong), rgba(var(--brand-primary-rgb), 0.3));
  box-shadow: 0 18rpx 42rpx rgba(126, 105, 171, 0.16);
}

.hero-avatar-image {
  width: 100%;
  height: 100%;
}

.hero-avatar-text {
  font-size: 52rpx;
  font-weight: 700;
  color: var(--brand-primary-deep);
}

.hero-copy {
  flex: 1;
  min-width: 0;
}

.hero-name {
  display: block;
  font-size: 38rpx;
  font-weight: 700;
  color: #24104f;
}

.hero-role,
.hero-location,
.hero-headline {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  color: #7c6f98;
}

.hero-headline {
  line-height: 1.7;
  color: #5b5570;
}

.hero-tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 14rpx;
}

.hero-stats {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16rpx;
  margin-top: 26rpx;
}

.stat-card {
  padding: 24rpx 20rpx;
  border-radius: 22rpx;
  background: linear-gradient(135deg, var(--brand-surface-soft), #ffffff);
}

.stat-card--link {
  position: relative;
}

.stat-card--link::after {
  content: "";
  position: absolute;
  right: 20rpx;
  top: 24rpx;
  width: 12rpx;
  height: 12rpx;
  border-top: 3rpx solid rgba(var(--brand-primary-rgb), 0.42);
  border-right: 3rpx solid rgba(var(--brand-primary-rgb), 0.42);
  transform: rotate(45deg);
}

.stat-value {
  display: block;
  font-size: 32rpx;
  font-weight: 700;
  color: var(--brand-primary-deep);
}

.stat-label {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #6b7280;
}

.section-head {
  margin-bottom: 16rpx;
}

.section-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.section-subtitle {
  display: block;
  margin-top: 8rpx;
  font-size: 23rpx;
  line-height: 1.7;
  color: #7c6f98;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14rpx;
}

.summary-item,
.info-row {
  display: flex;
  justify-content: space-between;
  gap: 20rpx;
  padding: 18rpx 20rpx;
  border-radius: 18rpx;
  background: var(--brand-surface-soft);
}

.summary-label,
.info-label {
  font-size: 24rpx;
  color: #7c6f98;
}

.summary-value,
.info-value {
  flex: 1;
  text-align: right;
  font-size: 24rpx;
  color: #24104f;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 18rpx;
}

.tag {
  padding: 10rpx 18rpx;
  border-radius: 9999rpx;
  border: 1rpx solid #e5e7eb;
  background: #f3f4f6;
  color: #374151;
  font-size: 22rpx;
}

.tag--role,
.tag--location,
.tag--goal,
.tag--subject,
.tag--verification,
.tag--metric {
  background: #f3f4f6;
  border-color: #e5e7eb;
  color: #374151;
}

.copy-block {
  margin-top: 20rpx;
}

.compact-block {
  margin-top: 18rpx;
}

.copy-title,
.detail-block-title {
  display: block;
  font-size: 26rpx;
  font-weight: 700;
  color: #2e1065;
}

.copy-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.8;
  color: #5b5570;
}

.resume-entry-btn,
.floating-anchor,
.ghost-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 18rpx;
  font-size: 26rpx;
}

.resume-entry-btn {
  width: 100%;
  margin-top: 22rpx;
  padding: 22rpx 24rpx;
  background: var(--brand-primary-strong);
  color: #ffffff;
}

.resume-entry-btn.anchored,
.floating-anchor.anchored {
  background: var(--brand-surface-strong);
  color: var(--brand-primary-deep);
}

.detail-block + .detail-block {
  margin-top: 22rpx;
}

.info-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 14rpx;
  margin-top: 14rpx;
}

.highlighted {
  box-shadow: 0 0 0 3rpx rgba(var(--brand-primary-rgb), 0.16), 0 14rpx 34rpx rgba(126, 105, 171, 0.16);
}

.empty-box {
  padding: 26rpx;
  border-radius: 20rpx;
  background: var(--brand-surface-soft);
  text-align: center;
}

.empty-text,
.state-text {
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.state-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.ghost-btn {
  width: 100%;
  margin-top: 24rpx;
  padding: 20rpx 24rpx;
  background: var(--brand-surface);
  color: var(--brand-primary-deep);
}

.floating-anchor {
  position: fixed;
  right: 24rpx;
  bottom: calc(28rpx + env(safe-area-inset-bottom));
  z-index: 20;
  min-width: 220rpx;
  padding: 18rpx 24rpx;
  background: rgba(var(--brand-primary-rgb), 0.94);
  color: #ffffff;
  box-shadow: 0 16rpx 36rpx rgba(126, 105, 171, 0.18);
}

.shared-node-hidden {
  visibility: hidden;
}

.hero-line,
.feedback-skeleton-block.stat-card {
  height: 30rpx;
  border-radius: 18rpx;
}

.hero-line.short {
  width: 44%;
}

.hero-line {
  width: 70%;
  margin-top: 16rpx;
}
</style>
