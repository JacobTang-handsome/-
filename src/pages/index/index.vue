<template>
  <AppLoadingScreen
    v-if="!sessionReady"
    message="加载中...."
    subtitle="小鸟正在热身"
  />

  <view v-else class="page safe-bottom">
    <view class="hero">
      <view class="hero-copy">
        <text class="hero-title">{{ isGuest ? "家教平台" : pageTitle }}</text>
        <text class="hero-subtitle">{{ isGuest ? guestSubtitle : pageSubtitle }}</text>
      </view>
      <view class="hero-actions">
        <button
          v-if="isGuest"
          class="hero-btn primary feedback-button"
          @click="goLogin"
        >
          立即登录
        </button>
        <template v-else>
          <button class="hero-btn primary feedback-button" @click="goPublish">
            发布帖子
          </button>
          <button class="hero-btn secondary feedback-button" @click="goOrders">
            合作进度
          </button>
        </template>
      </view>
    </view>

    <view class="feedback-entry feedback-card">
      <view class="feedback-copy">
        <text class="feedback-title">意见反馈</text>
        <text class="feedback-subtitle">遇到问题、异常或建议时，可以直接提交给后台处理。</text>
      </view>
      <button
        class="feedback-btn feedback-button"
        :class="{ 'is-pending': feedbackSubmitting, 'is-disabled': feedbackSubmitting }"
        :disabled="feedbackSubmitting"
        @click="openFeedbackDialog"
      >
        {{ feedbackSubmitting ? "提交中..." : "提交反馈" }}
      </button>
    </view>

    <view v-if="isGuest" class="section">
      <view class="panel feedback-card">
        <text class="panel-title">游客模式</text>
        <text class="panel-text">
          游客可以先了解平台规则、使用方式和内容样式，但不能查看真实帖子详情、搜索结果、合作记录和消息。
        </text>
      </view>

      <view class="intro-grid">
        <view class="intro-card feedback-card">
          <text class="intro-title">老师端示例</text>
          <text class="intro-text">
            这里的示例卡和真实发布后的帖子共用同一套展示框架，你可以先看结构，再去发布页调样式与文案。
          </text>
        </view>
        <view class="intro-card feedback-card">
          <text class="intro-title">家长 / 学生端示例</text>
          <text class="intro-text">
            雇主示例会展示“需求表达方式”，老师示例会展示“服务表达方式”，后续都会沿用到真实帖子。
          </text>
        </view>
      </view>

      <view class="section-head guest-section-head">
        <view>
          <text class="section-title">示例信息</text>
          <text class="section-subtitle">登录后你在发布页看到的参考案例，会和这里一样使用统一帖子卡片框架。</text>
        </view>
      </view>

      <view class="feed guest-feed">
        <PostFeedbackCard
          v-for="post in samplePosts"
          :key="post.id"
          :post="post"
          primary-text="登录查看"
          :show-favorite="false"
          status-text="示例卡片"
          @select="goLogin"
          @intent="goLogin"
        />
      </view>
    </view>

    <template v-else>
      <view v-if="profileHint" class="hint-card feedback-card">
        <text class="hint-title">发布前还需要完善资料</text>
        <text class="hint-text">{{ profileHint }}</text>
        <button class="ghost-btn feedback-button" @click="goProfile">去完善资料</button>
      </view>

      <view class="section-head">
        <view>
          <text class="section-title">{{ role === "teacher" ? "最新家教需求" : "最新老师信息" }}</text>
          <text class="section-subtitle">真实帖子会复用与示例相同的展示组件，后续视觉微调会自动同步到这里。</text>
        </view>
      </view>

      <view class="section-head case-section-head">
        <view>
          <text class="section-title">{{ role === "teacher" ? "雇主案例调试区" : "老师案例调试区" }}</text>
          <text class="section-subtitle">
            这里放的是对端身份的案例帖子。你可以直接点进详情，拿它调试卡片、详情、收藏和发起联系这整套流程。
          </text>
        </view>
      </view>

      <view class="feed case-feed">
        <PostFeedbackCard
          v-for="post in counterpartySamplePosts"
          :key="post.id"
          :post="post"
          primary-text="查看案例"
          secondary-text="流程调试"
          @select="openDetail(post.id, $event)"
          @favorite="openDetail(post.id)"
          @intent="openDetail(post.id)"
        />
      </view>

      <view v-if="loading" class="feed">
        <view v-for="n in 3" :key="`skeleton-${n}`" class="post-card skeleton-card feedback-card feedback-skeleton">
          <view class="skeleton-line hero-line feedback-skeleton-block"></view>
          <view class="skeleton-row">
            <view class="skeleton-line title-line-skeleton feedback-skeleton-block"></view>
            <view class="skeleton-pill feedback-skeleton-block"></view>
          </view>
          <view class="skeleton-tags">
            <view v-for="idx in 3" :key="idx" class="skeleton-tag feedback-skeleton-block"></view>
          </view>
          <view class="skeleton-line content-line feedback-skeleton-block"></view>
          <view class="skeleton-line content-line short feedback-skeleton-block"></view>
          <view class="skeleton-actions">
            <view class="skeleton-btn feedback-skeleton-block"></view>
            <view class="skeleton-btn feedback-skeleton-block"></view>
          </view>
        </view>
      </view>

      <view v-else-if="posts.length === 0" class="feed">
        <view class="state-card feedback-card">
          <text class="state-title">暂时还没有可展示的帖子</text>
          <text class="state-subtitle">{{ loadError || emptyText }}</text>
        </view>
      </view>

      <view v-else class="feed">
        <PostFeedbackCard
          v-for="post in posts"
          :key="post.id"
          :post="buildDisplayPost(post)"
          :primary-text="primaryButtonText(post)"
          :favorited="isFavorited(post.id)"
          :favorite-pending="isFavoritePending(post.id)"
          :intent-pending="isIntentPending(post.id)"
          :disabled="isActionDisabled(post.id)"
          :active="isNavigating(post.id)"
          :pending="isActionDisabled(post.id)"
          :status-text="isNavigating(post.id) ? '正在打开详情...' : ''"
          @select="openDetail(post.id, $event)"
          @favorite="toggleFavorite(post.id)"
          @intent="submitIntent(post)"
        />
      </view>
    </template>

    <view v-if="feedbackVisible" class="feedback-mask" @click="closeFeedbackDialog">
      <view class="feedback-modal feedback-card" @click.stop>
        <view class="feedback-modal-head">
          <text class="feedback-modal-title">提交意见反馈</text>
          <text class="feedback-modal-close" @click="closeFeedbackDialog">关闭</text>
        </view>
        <input
          v-model.trim="feedbackForm.title"
          class="feedback-input"
          maxlength="50"
          placeholder-style="color:#94a3b8;"
          :cursor-spacing="32"
          :adjust-position="true"
          placeholder="反馈标题（选填）"
        />
        <input
          v-model.trim="feedbackForm.contact"
          class="feedback-input"
          maxlength="50"
          placeholder-style="color:#94a3b8;"
          :cursor-spacing="32"
          :adjust-position="true"
          placeholder="联系方式（微信/手机号，选填）"
        />
        <textarea
          v-model.trim="feedbackForm.content"
          class="feedback-textarea"
          maxlength="500"
          placeholder-style="color:#94a3b8;"
          :cursor-spacing="40"
          :adjust-position="true"
          placeholder="请描述你遇到的问题、期望效果或建议内容"
        />
        <view class="feedback-tip">提交后会直接进入后台“意见反馈”列表。</view>
        <button
          class="feedback-submit feedback-button"
          :class="{ 'is-pending': feedbackSubmitting, 'is-disabled': feedbackSubmitting }"
          :disabled="feedbackSubmitting"
          @click="submitFeedback"
        >
          {{ feedbackSubmitting ? "提交中..." : "确认提交" }}
        </button>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { onShow } from "@dcloudio/uni-app";

import AppLoadingScreen from "@/components/AppLoadingScreen.vue";
import PostFeedbackCard from "@/components/PostFeedbackCard.vue";
import { getCounterpartyPostExamples, getRolePostExamples } from "@/constants/post-examples";
import { createFavorite, deleteFavorite, listFavorites } from "@/api/interactions";
import { listPosts } from "@/api/posts";
import { createFeedback, createHireIntent } from "@/api/transactions";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";
import { stageSharedTransition } from "@/utils/shared-transition";

const session = useSessionStore();
const loading = ref(true);
const loadError = ref("");
const posts = ref([]);
const feedbackVisible = ref(false);
const feedbackSubmitting = ref(false);
const favoritePendingIds = ref([]);
const intentPendingIds = ref([]);
const navigatingPostId = ref(null);
const feedbackForm = ref({
  title: "",
  contact: "",
  content: "",
});

const sessionReady = computed(() => session.state.initialized);
const isGuest = computed(() => session.state.isGuest);
const role = computed(() => session.state.role);
const favoriteIds = computed(() => session.state.favoritePostIds);
const profileHint = computed(() => (session.state.missingProfileFields || []).join("、"));
const isTeacherFrozen = computed(() => role.value === "teacher" && session.state.isTemporarilyFrozen);
const samplePosts = computed(() => getRolePostExamples(role.value || "teacher"));
const counterpartySamplePosts = computed(() => getCounterpartyPostExamples(role.value || "teacher"));

const pageTitle = computed(() => (role.value === "teacher" ? "找家教信息" : "找老师信息"));
const pageSubtitle = computed(() =>
  role.value === "teacher"
    ? "浏览家教需求，发起联系后进入合作确认流程。"
    : "浏览老师信息，发起联系后进入合作确认流程。"
);
const guestSubtitle = "未登录时可以先了解平台，但不能查看真实信息或搜索结果。";
const emptyText = computed(() =>
  role.value === "teacher"
    ? "等待新的家教需求发布后，这里会展示最新内容。"
    : "等待新的老师帖子发布后，这里会展示最新内容。"
);

onShow(async () => {
  if (!sessionReady.value) return;
  await refreshPage();
});

watch([sessionReady, isGuest, role], async ([ready]) => {
  if (!ready) return;
  await refreshPage();
});

const updatePendingIds = (targetRef, id, active) => {
  if (active) {
    if (!targetRef.value.includes(id)) {
      targetRef.value = [...targetRef.value, id];
    }
    return;
  }
  targetRef.value = targetRef.value.filter((item) => item !== id);
};

const isFavoritePending = (postId) => favoritePendingIds.value.includes(postId);
const isIntentPending = (postId) => intentPendingIds.value.includes(postId);
const isNavigating = (postId) => navigatingPostId.value === postId;
const isActionDisabled = (postId) => isFavoritePending(postId) || isIntentPending(postId) || isNavigating(postId);

const refreshPage = async () => {
  if (!sessionReady.value) return;

  favoritePendingIds.value = [];
  intentPendingIds.value = [];
  navigatingPostId.value = null;

  if (isGuest.value) {
    posts.value = [];
    loadError.value = "";
    loading.value = false;
    return;
  }

  await Promise.allSettled([session.loadFavoritePostIds(), loadPosts()]);
};

const loadPosts = async () => {
  loading.value = true;
  loadError.value = "";
  try {
    const result = await listPosts();
    posts.value = Array.isArray(result) ? result : result.results || [];
  } catch (error) {
    posts.value = [];
    loadError.value = "帖子加载失败，请检查后端服务是否已经启动。";
  } finally {
    loading.value = false;
  }
};

const buildDisplayPost = (post) => ({
  ...post,
  author_role_text: role.value === "teacher" ? "家长/学生" : "老师",
  score_label: role.value === "teacher" ? "发布活跃度" : "平台推荐度",
  score: role.value === "teacher" ? post.author_exposure_score : post.author_total_score,
});

const formatMoney = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
};

const formatScore = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
};

const formatPercent = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? `${amount.toFixed(0)}%` : "0%";
};

const formatFreezeDeadline = (value) => {
  if (!value) return "未知时间";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知时间";
  return date.toLocaleString("zh-CN");
};

const formatPostType = (post) => {
  if (post?.post_type === "parent") return "家长/学生找老师";
  if (post?.post_type === "student") return "老师找家长/学生";
  return "信息";
};

const isFavorited = (postId) => favoriteIds.value.includes(postId);

const primaryButtonText = (post) => {
  if (post.author_is_demo) return "仅供浏览";
  if (post.viewer_intent_status === "pending") return "已发起联系";
  if (post.viewer_intent_status === "frozen") return "等待当前合作结束";
  if (post.viewer_intent_status === "selected") return "已进入合作流程";
  if (isTeacherFrozen.value) return "账号冻结中";
  return "发起联系";
};

const canSubmitIntent = (post) => !post.author_is_demo && !post.viewer_intent_status;

const ensureAuthed = (message = "请先登录") => {
  if (!session.state.isAuthenticated) {
    uni.showToast({ title: message, icon: "none" });
    return false;
  }
  return true;
};

const goProfileWithHint = () => {
  uni.showToast({ title: "请先完善资料后再继续", icon: "none" });
  setTimeout(() => {
    goProfile();
  }, 260);
};

const ensureCompleteProfile = () => {
  if (session.state.isProfileComplete) return true;
  goProfileWithHint();
  return false;
};

const toggleFavorite = async (postId) => {
  if (!ensureAuthed("请先登录后再收藏")) return;
  if (isActionDisabled(postId)) return;

  triggerHaptic("tap");
  updatePendingIds(favoritePendingIds, postId, true);
  try {
    if (isFavorited(postId)) {
      const result = await listFavorites();
      const favorites = Array.isArray(result) ? result : result.results || [];
      const favorite = favorites.find((item) => item.post === postId);
      if (favorite) {
        await deleteFavorite(favorite.id);
      }
      session.removeFavoritePostId(postId);
      triggerHaptic("success");
      uni.showToast({ title: "已取消收藏", icon: "success" });
      return;
    }

    await createFavorite(postId);
    session.addFavoritePostId(postId);
    triggerHaptic("success");
    uni.showToast({ title: "收藏成功", icon: "success" });
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: "收藏失败", icon: "none" });
  } finally {
    updatePendingIds(favoritePendingIds, postId, false);
  }
};

const submitIntent = async (post) => {
  if (!ensureAuthed("请先登录后再申请")) return;
  if (!ensureCompleteProfile()) return;
  if (isActionDisabled(post.id)) return;

  if (isTeacherFrozen.value) {
    triggerHaptic("warning");
    uni.showToast({
      title: `冻结至 ${formatFreezeDeadline(session.state.freezeUntil)}，${session.state.freezeReason || "暂时无法发起新的联系"}`,
      icon: "none",
      duration: 3000,
    });
    return;
  }
  if (!canSubmitIntent(post)) {
    triggerHaptic("warning");
    uni.showToast({ title: primaryButtonText(post), icon: "none" });
    return;
  }

  triggerHaptic("tap");
  updatePendingIds(intentPendingIds, post.id, true);
  try {
    await createHireIntent(post.id);
    triggerHaptic("success");
    uni.showToast({ title: "已发起联系", icon: "success" });
    await loadPosts();
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error.message || "申请失败，请稍后重试", icon: "none" });
  } finally {
    updatePendingIds(intentPendingIds, post.id, false);
  }
};

const openDetail = (postId, eventPayload = null) => {
  if (isActionDisabled(postId) || isNavigating(postId)) return;

  triggerHaptic("tap");
  navigatingPostId.value = postId;
  setTimeout(() => {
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
    uni.navigateTo({ url: `/pages/post/detail?id=${postId}${query}` });
    setTimeout(() => {
      if (navigatingPostId.value === postId) {
        navigatingPostId.value = null;
      }
    }, 900);
  }, 80);
};

const goPublish = () => {
  if (!ensureCompleteProfile()) return;
  triggerHaptic("tap");
  uni.navigateTo({ url: "/pages/profile/posts-edit" });
};

const goOrders = () => {
  if (!ensureAuthed()) return;
  triggerHaptic("tap");
  uni.navigateTo({ url: "/pages/profile/matches" });
};

const goProfile = () => {
  triggerHaptic("tap");
  uni.switchTab({ url: "/pages/profile/index" });
};

const goLogin = () => {
  triggerHaptic("tap");
  uni.navigateTo({ url: "/pages/login/index" });
};

const openFeedbackDialog = () => {
  if (!ensureAuthed("请先登录后再提交反馈")) {
    setTimeout(() => {
      goLogin();
    }, 220);
    return;
  }
  triggerHaptic("tap");
  feedbackVisible.value = true;
};

const closeFeedbackDialog = () => {
  if (feedbackSubmitting.value) return;
  feedbackVisible.value = false;
};

const resetFeedbackForm = () => {
  feedbackForm.value = {
    title: "",
    contact: "",
    content: "",
  };
};

const submitFeedback = async () => {
  if (!ensureAuthed("请先登录后再提交反馈")) return;
  if (!feedbackForm.value.content || feedbackForm.value.content.trim().length < 5) {
    triggerHaptic("error");
    uni.showToast({ title: "反馈内容至少填写 5 个字", icon: "none" });
    return;
  }

  triggerHaptic("tap");
  feedbackSubmitting.value = true;
  try {
    await createFeedback({
      ...feedbackForm.value,
      source_page: "home",
    });
    triggerHaptic("success");
    uni.showToast({ title: "反馈已提交", icon: "success" });
    closeFeedbackDialog();
    resetFeedbackForm();
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error.message || "反馈提交失败", icon: "none" });
  } finally {
    feedbackSubmitting.value = false;
  }
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  box-sizing: border-box;
  background: linear-gradient(180deg, #f7f3ff 0%, #ffffff 44%);
}

.hero {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24rpx;
  padding: 28rpx 32rpx;
  background: linear-gradient(140deg, #8b5cf6 0%, #5b21b6 100%);
}

.hero-copy {
  flex: 1;
  min-width: 0;
}

.hero-title {
  display: block;
  font-size: 38rpx;
  font-weight: 700;
  color: #ffffff;
}

.hero-subtitle {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: rgba(255, 255, 255, 0.9);
}

.hero-actions {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
  flex-shrink: 0;
}

.hero-btn {
  padding: 16rpx 24rpx;
  border-radius: 9999rpx;
  font-size: 24rpx;
}

.hero-btn.primary {
  background: #ffffff;
  color: #6d28d9;
}

.hero-btn.secondary {
  background: rgba(255, 255, 255, 0.14);
  color: #ffffff;
  border: 1rpx solid rgba(255, 255, 255, 0.24);
}

.feedback-entry {
  margin: -18rpx 24rpx 0;
  padding: 24rpx 26rpx;
  border-radius: 26rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
  background: linear-gradient(135deg, #fff7ed 0%, #ffffff 100%);
  box-shadow: 0 12rpx 30rpx rgba(194, 120, 3, 0.08);
}

.feedback-copy {
  flex: 1;
  min-width: 0;
}

.feedback-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #9a3412;
}

.feedback-subtitle {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #7c6758;
}

.feedback-btn {
  flex-shrink: 0;
  padding: 16rpx 24rpx;
  border-radius: 9999rpx;
  background: #ea580c;
  color: #ffffff;
  font-size: 24rpx;
}

.section,
.feed {
  padding: 24rpx 24rpx 32rpx;
}

.panel,
.intro-card,
.hint-card,
.state-card {
  border-radius: 28rpx;
  background: #ffffff;
  padding: 28rpx;
}

.panel-title,
.hint-title,
.state-title,
.section-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.panel-text,
.hint-text,
.state-subtitle,
.section-subtitle {
  display: block;
  margin-top: 12rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.intro-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 18rpx;
  margin-top: 20rpx;
}

.intro-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #6d28d9;
}

.intro-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.hint-card {
  margin: 24rpx 24rpx 0;
}

.ghost-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 18rpx;
  padding: 18rpx 22rpx;
  border-radius: 18rpx;
  background: #f5f3ff;
  color: #7c3aed;
  font-size: 26rpx;
}

.section-head {
  padding: 24rpx 24rpx 0;
}

.guest-section-head {
  padding-top: 30rpx;
}

.case-section-head {
  padding-top: 6rpx;
}

.guest-feed {
  padding-top: 18rpx;
}

.case-feed {
  padding-top: 18rpx;
  padding-bottom: 8rpx;
}

.post-card {
  min-height: 380rpx;
  padding: 28rpx;
  border-radius: 28rpx;
  background: #ffffff;
}

.skeleton-line,
.skeleton-pill,
.skeleton-tag,
.skeleton-btn {
  border-radius: 18rpx;
}

.hero-line {
  width: 36%;
  height: 88rpx;
}

.skeleton-row {
  display: flex;
  justify-content: space-between;
  gap: 20rpx;
  margin-top: 28rpx;
}

.title-line-skeleton {
  flex: 1;
  height: 72rpx;
}

.skeleton-pill {
  width: 180rpx;
  height: 96rpx;
}

.skeleton-tags {
  display: flex;
  gap: 14rpx;
  margin-top: 22rpx;
}

.skeleton-tag {
  width: 144rpx;
  height: 48rpx;
}

.content-line {
  margin-top: 24rpx;
  height: 32rpx;
}

.content-line.short {
  width: 72%;
}

.skeleton-actions {
  display: flex;
  gap: 12rpx;
  margin-top: 30rpx;
}

.skeleton-btn {
  flex: 1;
  height: 88rpx;
}

.feedback-mask {
  position: fixed;
  inset: 0;
  z-index: 40;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  padding: 24rpx;
  background: rgba(15, 23, 42, 0.45);
}

.feedback-modal {
  width: 100%;
  border-radius: 32rpx;
  background: #ffffff;
  padding: 28rpx;
  box-sizing: border-box;
}

.feedback-modal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20rpx;
}

.feedback-modal-title {
  font-size: 30rpx;
  font-weight: 700;
  color: #1f2937;
}

.feedback-modal-close {
  font-size: 24rpx;
  color: #6b7280;
}

.feedback-input,
.feedback-textarea {
  display: block;
  width: 100%;
  min-height: 88rpx;
  box-sizing: border-box;
  padding: 22rpx 24rpx;
  border-radius: 18rpx;
  background: #faf5ff;
  border: 2rpx solid #e9d5ff;
  font-size: 28rpx;
  line-height: 40rpx;
  text-align: left;
  color: #1f2937;
  opacity: 1;
}

.feedback-input + .feedback-input,
.feedback-input + .feedback-textarea {
  margin-top: 16rpx;
}

.feedback-textarea {
  min-height: 220rpx;
  margin-top: 16rpx;
  padding-top: 24rpx;
}

.feedback-tip {
  margin-top: 16rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #6b7280;
}

.feedback-submit {
  margin-top: 22rpx;
  border-radius: 20rpx;
  background: #7c3aed;
  color: #ffffff;
  font-size: 26rpx;
  padding: 20rpx 24rpx;
}
</style>
