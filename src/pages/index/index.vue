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
          <view class="hero-btn-wrap">
            <button class="hero-btn secondary feedback-button" @click="goOrders">
              我的订单
            </button>
            <view v-if="hasUnreadOrders" class="hero-btn-dot"></view>
          </view>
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
        <text class="panel-title">{{ guestEnabled ? "游客模式" : "当前需要登录后使用" }}</text>
        <text class="panel-text">
          {{
            guestEnabled
              ? "游客可以先了解平台规则、使用方式和页面样式，但不能查看真实帖子详情、搜索结果、合作记录和消息。"
              : "管理员已关闭游客模式，请先登录后再查看真实内容和功能。"
          }}
        </text>
        <button class="ghost-btn feedback-button" @click="goLogin">去登录</button>
      </view>

      <template v-if="guestEnabled && exampleEnabled">
        <view class="intro-grid">
          <view class="intro-card feedback-card">
            <text class="intro-title">老师端示例</text>
            <text class="intro-text">
              示例卡片和真实帖子共用同一套展示组件，方便我们统一打磨正式版视觉和信息结构。
            </text>
          </view>
          <view class="intro-card feedback-card">
            <text class="intro-title">家长 / 学生端示例</text>
            <text class="intro-text">
              示例内容默认只作浏览参考，不会进入真实合作流程，也不会影响线上数据。
            </text>
          </view>
        </view>

        <view class="section-head guest-section-head">
          <view>
            <text class="section-title">示例信息</text>
            <text class="section-subtitle">登录后你在发布页看到的参考案例，会和这里使用同一套卡片框架。</text>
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
      </template>
    </view>

    <template v-else>
      <view v-if="profileHint && isPublishBlocked" class="hint-card feedback-card">
        <text class="hint-title">发布前还需要完善资料</text>
        <text class="hint-text">{{ profileHint }}</text>
        <button class="ghost-btn feedback-button" @click="goProfile">去完善资料</button>
      </view>

      <view class="section-head">
        <view>
          <text class="section-title">{{ role === "teacher" ? "最新家教需求" : "最新老师信息" }}</text>
        </view>
      </view>

      <template v-if="exampleEnabled">
        <view class="section-head case-section-head">
          <view>
            <text class="section-title">{{ role === "teacher" ? "雇主案例调试区" : "老师案例调试区" }}</text>
            <text class="section-subtitle">
              这里展示默认隐藏的案例帖子，用来联调整套详情、收藏和发起联系流程。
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
      </template>

      <view v-if="loading" class="feed">
        <view v-for="n in 3" :key="`skeleton-${n}`" class="post-card skeleton-card feedback-card feedback-skeleton">
          <view class="skeleton-head">
            <view class="skeleton-avatar feedback-skeleton-block"></view>
            <view class="skeleton-author">
              <view class="skeleton-line author-line feedback-skeleton-block"></view>
              <view class="skeleton-line author-meta-line feedback-skeleton-block"></view>
            </view>
            <view class="skeleton-status feedback-skeleton-block"></view>
          </view>
          <view class="skeleton-row skeleton-title-row">
            <view class="skeleton-title-group">
              <view class="skeleton-line title-line-skeleton feedback-skeleton-block"></view>
              <view class="skeleton-line subtitle-line-skeleton feedback-skeleton-block"></view>
            </view>
            <view class="skeleton-price-card">
              <view class="skeleton-line price-label-skeleton feedback-skeleton-block"></view>
              <view class="skeleton-line price-value-skeleton feedback-skeleton-block"></view>
            </view>
          </view>
          <view class="skeleton-tags">
            <view class="skeleton-tag skeleton-tag-sm feedback-skeleton-block"></view>
            <view class="skeleton-tag skeleton-tag-lg feedback-skeleton-block"></view>
            <view class="skeleton-tag skeleton-tag-md feedback-skeleton-block"></view>
            <view class="skeleton-tag skeleton-tag-sm feedback-skeleton-block"></view>
          </view>
          <view class="skeleton-line content-line feedback-skeleton-block"></view>
          <view class="skeleton-line content-line feedback-skeleton-block"></view>
          <view class="skeleton-line content-line short feedback-skeleton-block"></view>
          <view class="skeleton-footer">
            <view class="skeleton-time feedback-skeleton-block"></view>
            <view class="skeleton-actions">
              <view class="skeleton-btn feedback-skeleton-block"></view>
              <view class="skeleton-btn feedback-skeleton-block"></view>
            </view>
          </view>
        </view>
      </view>

      <view v-else-if="posts.length === 0" class="feed">
        <view class="state-card">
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

    <view v-if="false" class="feedback-mask" @click="closeFeedbackDialog">
      <view class="feedback-modal feedback-card" @click.stop>
        <view class="feedback-modal-head">
          <text class="feedback-modal-title">提交意见反馈</text>
          <text class="feedback-modal-close" @click="closeFeedbackDialog">关闭</text>
        </view>
        <input
          v-model.trim="feedbackForm.title"
          :class="['feedback-input', { 'feedback-input--focused': focusedField === 'feedback_title' }]"
          maxlength="50"
          placeholder-style="color:#94a3b8;"
          :cursor-spacing="32"
          :adjust-position="true"
          @focus="setFocusedField('feedback_title')"
          @blur="clearFocusedField"
          placeholder="反馈标题（选填）"
        />
        <input
          v-model.trim="feedbackForm.contact"
          :class="['feedback-input', { 'feedback-input--focused': focusedField === 'feedback_contact' }]"
          maxlength="50"
          placeholder-style="color:#94a3b8;"
          :cursor-spacing="32"
          :adjust-position="true"
          @focus="setFocusedField('feedback_contact')"
          @blur="clearFocusedField"
          placeholder="联系方式（微信 / 手机号，选填）"
        />
        <textarea
          v-model.trim="feedbackForm.content"
          :class="['feedback-textarea', { 'feedback-textarea--focused': focusedField === 'feedback_content' }]"
          maxlength="500"
          placeholder-style="color:#94a3b8;"
          :cursor-spacing="40"
          :adjust-position="true"
          @focus="setFocusedField('feedback_content')"
          @blur="clearFocusedField"
          placeholder="请描述你遇到的问题、预期效果或建议内容"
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
    <FeedbackDialog v-model="feedbackVisible" source-page="home" />
  </view>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { onShow } from "@dcloudio/uni-app";

import AppLoadingScreen from "@/components/AppLoadingScreen.vue";
import FeedbackDialog from "@/components/FeedbackDialog.vue";
import PostFeedbackCard from "@/components/PostFeedbackCard.vue";
import { getCounterpartyPostExamples, getRolePostExamples } from "@/constants/post-examples";
import { createFavorite, deleteFavorite, listFavorites } from "@/api/interactions";
import { listPosts } from "@/api/posts";
import { createFeedback, createHireIntent, listMatchOrders } from "@/api/transactions";
import { useSessionStore } from "@/store/session";
import { getEmployerDisplayLabel } from "@/utils/employer-identity";
import { triggerHaptic } from "@/utils/haptics";
import { getOrderNoticeUserKey, hasUnreadOrders as checkHasUnreadOrders } from "@/utils/order-notice";
import { ensurePrivacyConsent } from "@/utils/privacy-consent";
import { stageSharedTransition } from "@/utils/shared-transition";

const session = useSessionStore();
const loading = ref(true);
const loadError = ref("");
const posts = ref([]);
const feedbackVisible = ref(false);
const feedbackSubmitting = ref(false);
const focusedField = ref("");
const favoritePendingIds = ref([]);
const intentPendingIds = ref([]);
const navigatingPostId = ref(null);
const hasUnreadOrders = ref(false);
const feedbackForm = ref({
  title: "",
  contact: "",
  content: "",
});

const sessionReady = computed(() => session.state.initialized);
const isGuest = computed(() => session.state.isGuest);
const role = computed(() => session.state.role);
const favoriteIds = computed(() => session.state.favoritePostIds);
const platformSettings = computed(() => session.state.platformSettings || {});
const guestEnabled = computed(() => false);
const exampleEnabled = computed(() => !!platformSettings.value.enable_example_mode);
const demoAccountsReadOnly = computed(() => !!platformSettings.value.demo_accounts_read_only);
const profileHint = computed(() => (session.state.missingProfileFields || []).join("、"));
const isTeacherFrozen = computed(() => role.value === "teacher" && session.state.isTemporarilyFrozen);
const canPublishWithoutCompleteProfile = computed(() => {
  if (role.value === "teacher") {
    return !!platformSettings.value.allow_teacher_publish_without_complete_profile;
  }
  return !!platformSettings.value.allow_employer_publish_without_complete_profile;
});
const isPublishBlocked = computed(
  () => !session.state.isProfileComplete && !canPublishWithoutCompleteProfile.value,
);
const samplePosts = computed(() => (
  exampleEnabled.value ? getRolePostExamples(role.value || "teacher") : []
));
const counterpartySamplePosts = computed(() => (
  exampleEnabled.value ? getCounterpartyPostExamples(role.value || "teacher") : []
));

const pageTitle = computed(() => (role.value === "teacher" ? "找家教信息" : "找老师信息"));
const pageSubtitle = computed(() => (
  role.value === "teacher"
    ? "浏览家教需求，发起联系后进入合作确认流程。"
    : "浏览老师信息，发起联系后进入合作确认流程。"
));
const guestSubtitle = computed(() => (
  guestEnabled.value
    ? "未登录时可以先了解平台，但不能查看真实信息或搜索结果。"
    : "当前已关闭游客模式，登录后才能继续浏览真实内容。"
));
const emptyText = computed(() => (
  role.value === "teacher"
    ? "等待新的家教需求发布后，这里会展示最新内容。"
    : "等待新的老师帖子发布后，这里会展示最新内容。"
));

onShow(async () => {
  if (!sessionReady.value) return;
  await refreshPage();
});

watch([sessionReady, isGuest, role, platformSettings], async ([ready]) => {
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
    uni.reLaunch({ url: "/pages/onboarding/identity" });
    posts.value = [];
    loadError.value = "";
    loading.value = false;
    return;
  }

  await Promise.allSettled([session.loadFavoritePostIds(), loadPosts(), refreshOrderUnreadState()]);
};

const refreshOrderUnreadState = async () => {
  if (!session.state.isAuthenticated) {
    hasUnreadOrders.value = false;
    return;
  }
  try {
    const orders = await listMatchOrders();
    hasUnreadOrders.value = checkHasUnreadOrders(
      Array.isArray(orders) ? orders : orders?.results || [],
      getOrderNoticeUserKey(session.state.me),
    );
  } catch (error) {
    hasUnreadOrders.value = false;
  }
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
  author_role_text: role.value === "teacher" ? getEmployerDisplayLabel(post.author_employer_identity) : "老师",
  score_label: role.value === "teacher" ? "发布活跃度" : "平台推荐度",
  score: role.value === "teacher" ? post.author_exposure_score : post.author_total_score,
});

const formatFreezeDeadline = (value) => {
  if (!value) return "未知时间";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知时间";
  return date.toLocaleString("zh-CN");
};

const isFavorited = (postId) => favoriteIds.value.includes(postId);

const primaryButtonText = (post) => {
  if (demoAccountsReadOnly.value && post.author_is_demo) return "仅供浏览";
  if (post.viewer_intent_status === "pending") return "已发起联系";
  if (post.viewer_intent_status === "frozen") return "等待当前合作结束";
  if (post.viewer_intent_status === "selected") return "已进入合作流程";
  if (isTeacherFrozen.value) return "账号冻结中";
  return "发起联系";
};

const canSubmitIntent = (post) => !post.viewer_intent_status && !(demoAccountsReadOnly.value && post.author_is_demo);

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
  if (session.state.isProfileComplete || canPublishWithoutCompleteProfile.value) return true;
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

  if (!(await ensurePrivacyConsent("phone"))) {
    triggerHaptic("warning");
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
        uni.navigateTo({ url: "/packageProfile/posts-edit" });
};

const goOrders = () => {
  if (!ensureAuthed()) return;
  triggerHaptic("tap");
        uni.navigateTo({ url: "/packageProfile/matches" });
};

const goProfile = () => {
  triggerHaptic("tap");
  uni.switchTab({ url: "/pages/profile/index" });
};

const goLogin = () => {
  triggerHaptic("tap");
  uni.navigateTo({ url: "/pages/onboarding/identity" });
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

const setFocusedField = (field) => {
  focusedField.value = field;
};

const clearFocusedField = () => {
  focusedField.value = "";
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
  background:
    radial-gradient(circle at top right, rgba(255, 255, 255, 0.34), rgba(255, 255, 255, 0) 18%),
    radial-gradient(circle at 12% 8%, rgba(var(--brand-primary-rgb), 0.18), rgba(var(--brand-primary-rgb), 0) 24%),
    linear-gradient(
      180deg,
      var(--brand-primary) 0%,
      #d8cdf2 6%,
      #eee7f8 13%,
      var(--brand-page-end) 21%,
      var(--brand-page-end) 100%
    );
}

.hero {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 28rpx;
  padding: 40rpx 32rpx 44rpx;
}

.hero-copy {
  flex: 1;
  min-width: 0;
}

.hero-title {
  display: block;
  font-size: 38rpx;
  font-weight: 700;
  color: #241b33;
}

.hero-subtitle {
  display: block;
  margin-top: 16rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: rgba(62, 48, 86, 0.78);
}

.hero-actions {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
  flex-shrink: 0;
}

.hero-btn-wrap {
  position: relative;
}

.hero-btn {
  padding: 16rpx 24rpx;
  border-radius: 9999rpx;
  font-size: 24rpx;
}

.hero-btn.primary,
.hero-btn.secondary {
  background: rgba(255, 255, 255, 0.94);
  color: var(--brand-primary-deep);
  border: 1rpx solid rgba(var(--brand-primary-rgb), 0.18);
  box-shadow: 0 10rpx 22rpx rgba(126, 105, 171, 0.1);
}

.hero-btn-dot {
  position: absolute;
  top: 4rpx;
  right: 10rpx;
  width: 16rpx;
  height: 16rpx;
  border-radius: 50%;
  background: #ef4444;
  box-shadow: 0 0 0 4rpx rgba(255, 255, 255, 0.92);
  pointer-events: none;
}

.feedback-entry {
  margin: 18rpx 24rpx 0;
  padding: 28rpx 28rpx;
  border-radius: 26rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24rpx;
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
  margin-top: 12rpx;
  font-size: 22rpx;
  line-height: 1.7;
  color: #7c6758;
}

.feedback-btn {
  flex-shrink: 0;
  padding: 16rpx 24rpx;
  border-radius: 9999rpx;
  background: linear-gradient(135deg, #ea580c 0%, #fb923c 100%);
  color: #ffffff;
  font-size: 24rpx;
  box-shadow: 0 10rpx 22rpx rgba(194, 120, 3, 0.14);
}

.section,
.feed {
  padding: 40rpx 24rpx 56rpx;
}

.panel,
.intro-card,
.hint-card {
  border-radius: 28rpx;
  background: #ffffff;
  padding: 32rpx;
}

.state-card {
  padding: 20rpx 8rpx 28rpx;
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
  gap: 32rpx;
  margin-top: 32rpx;
}

.intro-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: var(--brand-primary-deep);
}

.intro-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.hint-card {
  margin: 40rpx 24rpx 0;
}

.ghost-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 24rpx;
  padding: 18rpx 22rpx;
  border-radius: 18rpx;
  background: var(--brand-surface);
  color: var(--brand-primary-deep);
  font-size: 26rpx;
}

.section-head {
  padding: 36rpx 24rpx 0;
}

.guest-section-head {
  padding-top: 40rpx;
}

.case-section-head {
  padding-top: 18rpx;
}

.guest-feed {
  padding-top: 24rpx;
}

.case-feed {
  padding-top: 24rpx;
  padding-bottom: 12rpx;
}

.post-card {
  min-height: 400rpx;
  padding: 30rpx;
  border-radius: 28rpx;
  background: #ffffff;
}

.skeleton-card {
  min-height: auto;
}

.skeleton-head {
  display: flex;
  align-items: center;
  gap: 18rpx;
}

.skeleton-avatar {
  width: 88rpx;
  height: 88rpx;
  border-radius: 9999rpx;
  flex-shrink: 0;
}

.skeleton-author {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 12rpx;
}

.author-line {
  width: 38%;
  height: 28rpx;
}

.author-meta-line {
  width: 58%;
  height: 22rpx;
}

.skeleton-status {
  width: 120rpx;
  height: 44rpx;
  border-radius: 9999rpx;
  flex-shrink: 0;
}

.skeleton-line,
.skeleton-tag,
.skeleton-btn {
  border-radius: 18rpx;
  background: transparent !important;
  border: 1rpx solid rgba(var(--brand-primary-rgb), 0.22) !important;
  box-shadow: none !important;
}

.skeleton-avatar,
.skeleton-status,
.skeleton-time {
  background: transparent !important;
  border: 1rpx solid rgba(var(--brand-primary-rgb), 0.22) !important;
  box-shadow: none !important;
}

.skeleton-row {
  display: flex;
  gap: 20rpx;
  margin-top: 28rpx;
}

.skeleton-title-row {
  align-items: stretch;
  justify-content: space-between;
}

.skeleton-title-group {
  flex: 1;
  min-width: 0;
}

.title-line-skeleton {
  width: 92%;
  height: 36rpx;
}

.subtitle-line-skeleton {
  width: 68%;
  height: 28rpx;
  margin-top: 16rpx;
}

.skeleton-price-card {
  width: 172rpx;
  padding: 16rpx 18rpx;
  border-radius: 20rpx;
  box-sizing: border-box;
  background: transparent;
  border: 1rpx solid rgba(var(--brand-primary-rgb), 0.2);
  box-shadow: none;
}

.price-label-skeleton {
  width: 78%;
  height: 20rpx;
}

.price-value-skeleton {
  width: 64%;
  height: 34rpx;
  margin-top: 14rpx;
}

.skeleton-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 14rpx;
  margin-top: 22rpx;
}

.skeleton-tag {
  height: 48rpx;
  border-radius: 9999rpx;
}

.skeleton-tag-sm {
  width: 112rpx;
}

.skeleton-tag-md {
  width: 138rpx;
}

.skeleton-tag-lg {
  width: 170rpx;
}

.content-line {
  margin-top: 20rpx;
  width: 100%;
  height: 28rpx;
}

.content-line.short {
  width: 74%;
}

.skeleton-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
  margin-top: 28rpx;
  padding-top: 22rpx;
  border-top: 1rpx solid rgba(var(--brand-primary-rgb), 0.08);
}

.skeleton-time {
  width: 148rpx;
  height: 24rpx;
}

.skeleton-actions {
  display: flex;
  gap: 12rpx;
}

.skeleton-btn {
  width: 172rpx;
  height: 88rpx;
  border-radius: 18rpx;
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
  background: #ffffff;
  border: 2rpx solid var(--brand-surface-strong);
  font-size: 28rpx;
  line-height: 40rpx;
  text-align: left;
  color: #1f2937;
  opacity: 1;
}

.feedback-input--focused,
.feedback-textarea--focused {
  border-color: var(--brand-primary-strong);
  background: #fdfbff;
  box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12);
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
  background: var(--brand-primary-strong);
  color: #ffffff;
  font-size: 26rpx;
  padding: 20rpx 24rpx;
}
</style>
