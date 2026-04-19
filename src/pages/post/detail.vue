<template>
  <view class="page">
    <SharedTransitionOverlay :state="overlayState" />

    <view v-if="loading" class="detail-card feedback-card feedback-skeleton">
      <view class="top-row">
        <view class="title-wrap">
          <view class="skeleton-line title-skeleton feedback-skeleton-block"></view>
          <view class="tags">
            <view v-for="n in 3" :key="n" class="skeleton-tag feedback-skeleton-block"></view>
          </view>
        </view>
        <view class="price-skeleton feedback-skeleton-block"></view>
      </view>

      <view class="publisher-card loading-card">
        <view class="avatar skeleton-avatar feedback-skeleton-block"></view>
        <view class="publisher-copy">
          <view class="skeleton-line name-skeleton feedback-skeleton-block"></view>
          <view class="skeleton-line meta-skeleton feedback-skeleton-block"></view>
          <view class="skeleton-line meta-skeleton short feedback-skeleton-block"></view>
        </view>
      </view>

      <view class="section">
        <view class="skeleton-line section-title-skeleton feedback-skeleton-block"></view>
        <view class="skeleton-line content-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line short feedback-skeleton-block"></view>
      </view>
    </view>

    <view v-else-if="loadFailed" class="state-box feedback-card">
      <text class="state-title">帖子暂时无法查看</text>
      <text class="state-subtitle">{{ loadError || "请稍后重试，或返回上一页重新进入。" }}</text>
      <view class="state-actions">
        <button class="primary-btn feedback-button" @click="retryLoad">重新加载</button>
        <button class="ghost-btn feedback-button" @click="goBack">返回上一页</button>
      </view>
    </view>

    <template v-else-if="post">
      <view
        id="shared-detail-card"
        class="detail-card feedback-card"
        :class="{
          'shell-hidden': shellLocked,
          'content-ready': contentVisible,
        }"
      >
        <view class="top-row">
          <view class="title-wrap">
            <text
              id="shared-detail-title"
              class="title"
              :class="{ 'shared-node-hidden': titleLocked }"
            >
              {{ post.subject || "未命名帖子" }}
            </text>
            <view class="tags detail-body" :class="{ revealed: contentVisible }">
              <text
                v-for="tag in detailTags"
                :key="`${tag.kind}-${tag.text}`"
                class="tag"
                :class="getTagToneClass(tag)"
              >
                {{ tag.text }}
              </text>
            </view>
          </view>

          <view class="price-wrap detail-body" :class="{ revealed: contentVisible }">
            <text class="price-label">课时费 / 信息费</text>
            <text class="price-value">￥{{ formatMoney(post.unlock_fee) }}</text>
          </view>
        </view>

        <view class="publisher-card detail-body" :class="{ revealed: contentVisible }">
          <button
            class="avatar-button feedback-button"
            :class="{ 'is-disabled': !canOpenAuthorProfile }"
            :disabled="!canOpenAuthorProfile"
            @click="openAuthorProfile"
          >
            <view
              id="shared-detail-avatar"
              class="avatar"
              :class="{ 'shared-node-hidden': avatarLocked }"
            >
              <image
                v-if="displayAvatarUrl"
                class="avatar-image"
                :src="displayAvatarUrl"
                mode="aspectFill"
              />
              <text v-else class="avatar-text">{{ displayAvatarText }}</text>
            </view>
          </button>
          <view class="publisher-copy">
            <text class="publisher-name">{{ post.author_name || "匿名用户" }}</text>
            <text class="publisher-meta">
              {{ post.author_role === "teacher" ? "老师" : "家长/学生" }} · 成交 {{ post.author_completed_order_count || 0 }} 单
            </text>
            <text class="publisher-meta">
              {{ post.author_role === "teacher" ? "平台推荐度" : "发布活跃度" }}
              {{ post.author_role === "teacher" ? formatScore(post.author_total_score) : formatScore(post.author_exposure_score) }}
            </text>
            <text v-if="canOpenAuthorProfile" class="publisher-link">点头像查看完整公开主页</text>
          </view>
        </view>

        <view v-if="isExampleMode" class="example-banner detail-body" :class="{ revealed: contentVisible }">
          <text class="example-banner-title">案例流程调试模式</text>
          <text class="example-banner-text">
            这里不会调用真实接口。你现在的收藏、发起联系、状态变化都会在本地模拟，方便你调试完整交互流程。
          </text>
        </view>

        <view class="section detail-body" :class="{ revealed: contentVisible }">
          <text class="section-title">完整内容</text>
          <text class="content">{{ post.content || "暂无正文内容" }}</text>
        </view>

        <view class="section detail-body" :class="{ revealed: contentVisible }">
          <text class="section-title">当前状态</text>
          <text class="status-text">{{ currentStatusText }}</text>
        </view>

        <view class="action-row detail-body" :class="{ revealed: contentVisible }">
          <button
            class="primary-btn feedback-button"
            :class="{
              'is-pending': intentPending,
              'is-disabled': actionDisabled,
            }"
            :disabled="actionDisabled"
            @click="submitIntent"
          >
            {{ intentPending ? "处理中..." : primaryButtonText }}
          </button>
          <button
            class="ghost-btn feedback-button"
            :class="{
              active: isFavorited(currentPostKey),
              'is-pending': favoritePending,
              'is-disabled': actionDisabled,
            }"
            :disabled="actionDisabled"
            @click="toggleFavorite"
          >
            {{ favoritePending ? "处理中..." : isFavorited(currentPostKey) ? "已收藏" : "收藏" }}
          </button>
        </view>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed, getCurrentInstance, nextTick, ref } from "vue";
import { onLoad, onReady } from "@dcloudio/uni-app";

import SharedTransitionOverlay from "@/components/SharedTransitionOverlay.vue";
import { createFavorite, deleteFavorite, listFavorites } from "@/api/interactions";
import { getExamplePostById } from "@/constants/post-examples";
import { getPost } from "@/api/posts";
import { createHireIntent } from "@/api/transactions";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";
import { buildPostTags } from "@/utils/tags";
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

const session = useSessionStore();
const instance = getCurrentInstance();

const loading = ref(true);
const post = ref(null);
const loadError = ref("");
const currentPostId = ref("");
const currentTransitionId = ref("");
const favoritePending = ref(false);
const intentPending = ref(false);
const exampleFavorited = ref(false);
const exampleIntentStatus = ref("");
const overlayState = ref(null);
const shellLocked = ref(false);
const titleLocked = ref(false);
const avatarLocked = ref(false);
const contentVisible = ref(false);
const pageReady = ref(false);
const transitionHandled = ref(false);
const contentRevealStarted = ref(false);

let detailRevealFailSafeTimer = null;

const isTeacherFrozen = computed(
  () => session.state.role === "teacher" && session.state.isTemporarilyFrozen
);
const loadFailed = computed(() => !loading.value && !post.value);
const isExampleMode = computed(() => !!post.value?.is_example);
const actionDisabled = computed(() => favoritePending.value || intentPending.value);
const currentPostKey = computed(() => String(currentPostId.value || post.value?.id || ""));
const displayAvatarText = computed(() => (post.value?.author_name || "匿").slice(0, 1));
const displayAvatarUrl = computed(() => post.value?.author_avatar_url || "");
const canOpenAuthorProfile = computed(
  () => isExampleMode.value || (!!post.value?.author && !post.value?.author_is_demo)
);
const detailTags = computed(() => buildPostTags(post.value, { max: 4 }));

onLoad(async (options) => {
  if (!options?.id) {
    loading.value = false;
    loadError.value = "缺少帖子参数。";
    return;
  }

  currentPostId.value = String(options.id);
  currentTransitionId.value = options.transitionId ? decodeURIComponent(options.transitionId) : "";
  await loadPost(currentPostId.value);
  await maybeStartEntryTransition();
});

onReady(async () => {
  pageReady.value = true;
  await maybeStartEntryTransition();
});

const primaryButtonText = computed(() => {
  if (!post.value) return "处理中...";
  if (isExampleMode.value) {
    if (exampleIntentStatus.value === "pending") return "已模拟发起联系";
    if (exampleIntentStatus.value === "selected") return "已模拟进入合作流程";
    return "模拟发起联系";
  }
  if (post.value.author_is_demo) return "仅供浏览";
  if (post.value.viewer_intent_status === "pending") return "已发起联系";
  if (post.value.viewer_intent_status === "frozen") return "等待当前合作结束";
  if (post.value.viewer_intent_status === "selected") return "已进入合作流程";
  if (isTeacherFrozen.value) return "账号冻结中";
  return "发起联系";
});

const currentStatusText = computed(() => {
  if (!post.value) return "";
  if (isExampleMode.value) {
    if (exampleIntentStatus.value === "selected") {
      return "你已经把案例推进到了“合作进行中”状态，可以继续调试按钮文案、状态提示和页面结构。";
    }
    if (exampleIntentStatus.value === "pending") {
      return "你已经在案例模式里发起联系。再次点击主按钮会推进到“合作进行中”，适合调试后续流程反馈。";
    }
    return "这是对端案例帖子。这里的收藏、联系和状态变化都是本地模拟，用来调试完整操作链路，不影响真实数据。";
  }
  if (post.value.author_is_demo) {
    return "这是演示资料，只用于测试展示，不会进入正式合作流程。";
  }
  if (post.value.viewer_intent_status === "selected") {
    return "你已经进入合作流程，接下来请去合作进度页继续处理。";
  }
  if (post.value.viewer_intent_status === "frozen") {
    return "当前信息已有进行中的合作流程，你的联系申请正在排队等待。";
  }
  if (post.value.viewer_intent_status === "pending") {
    return "你已经发起联系，等待对方确认。";
  }
  if (isTeacherFrozen.value) {
    return `老师账号当前处于冻结期，冻结至 ${formatFreezeDeadline(session.state.freezeUntil)}。${session.state.freezeReason || "完成一单即可清零。"}`;
  }
  if (post.value.has_active_order) {
    return "当前信息已有进行中的合作流程，你现在发起联系会先进入等待状态。";
  }
  return "当前信息可以立即发起联系。";
});

const loadPost = async (id) => {
  loading.value = true;
  loadError.value = "";
  favoritePending.value = false;
  intentPending.value = false;
  exampleFavorited.value = false;
  exampleIntentStatus.value = "";
  contentRevealStarted.value = false;
  clearDetailRevealFailSafe();

  try {
    const examplePost = getExamplePostById(id);
    if (examplePost) {
      post.value = examplePost;
      return;
    }

    post.value = await getPost(Number(id));
  } catch (error) {
    post.value = null;
    loadError.value = error.message || "详情加载失败";
    uni.showToast({ title: "详情加载失败", icon: "none" });
  } finally {
    loading.value = false;
  }
};

async function maybeStartEntryTransition() {
  if (transitionHandled.value) return;
  if (!pageReady.value || loading.value || !post.value) return;

  transitionHandled.value = true;
  scheduleDetailRevealFailSafe();

  try {
    const transition = getSharedTransition(currentTransitionId.value);

    if (
      !currentTransitionId.value ||
      !transition ||
      transition.kind !== "post-to-detail" ||
      !isSharedTransitionFresh(transition) ||
      !transition.source?.card ||
      !transition.source?.title
    ) {
      revealDetailContent();
      clearSharedTransition(currentTransitionId.value);
      return;
    }

    await nextTick();
    await waitForTransitionFrame(24);

    const rects = await measureNodes(instance?.proxy, {
      card: "#shared-detail-card",
      title: "#shared-detail-title",
    });

    if (!rects.card || !rects.title) {
      revealDetailContent();
      clearSharedTransition(currentTransitionId.value);
      return;
    }

    updateSharedTransitionTargets(currentTransitionId.value, {
      card: rects.card,
      title: rects.title,
    });

    shellLocked.value = true;
    titleLocked.value = true;
    contentVisible.value = false;

    overlayState.value = {
      visible: true,
      shell: {
        style: buildTranslateStyle(transition.source.card, rects.card, {
          borderRadius: "18px",
          transition: "transform 320ms cubic-bezier(0.2, 0.8, 0.2, 1)",
        }),
      },
      title: {
        text: transition.source.titleText || post.value.subject || "",
        style: buildTranslateStyle(transition.source.title, rects.title, {
          transition: "transform 300ms cubic-bezier(0.2, 0.8, 0.2, 1)",
        }),
        textStyle: {
          fontSize: "19px",
          lineHeight: "1.45",
          fontWeight: "800",
        },
      },
    };

    await waitForTransitionFrame(30);

    overlayState.value = {
      ...overlayState.value,
      shell: {
        style: buildSettledStyle(rects.card, {
          borderRadius: "18px",
          transition: "transform 320ms cubic-bezier(0.2, 0.8, 0.2, 1)",
        }),
      },
      title: {
        ...overlayState.value.title,
        style: buildSettledStyle(rects.title, {
          transition: "transform 300ms cubic-bezier(0.2, 0.8, 0.2, 1)",
        }),
      },
    };

    setTimeout(() => {
      overlayState.value = null;
      shellLocked.value = false;
      titleLocked.value = false;
      revealDetailContent();
      clearSharedTransition(currentTransitionId.value);
    }, 340);
  } catch (error) {
    overlayState.value = null;
    shellLocked.value = false;
    titleLocked.value = false;
    revealDetailContent();
    clearSharedTransition(currentTransitionId.value);
    console.error("post-detail transition failed", error);
  }
}

function revealDetailContent() {
  if (contentRevealStarted.value) return;
  contentRevealStarted.value = true;
  clearDetailRevealFailSafe();
  setTimeout(() => {
    contentVisible.value = true;
  }, 120);
}

function scheduleDetailRevealFailSafe(delay = 560) {
  clearDetailRevealFailSafe();
  detailRevealFailSafeTimer = setTimeout(() => {
    overlayState.value = null;
    shellLocked.value = false;
    titleLocked.value = false;
    revealDetailContent();
    clearSharedTransition(currentTransitionId.value);
  }, delay);
}

function clearDetailRevealFailSafe() {
  if (!detailRevealFailSafeTimer) return;
  clearTimeout(detailRevealFailSafeTimer);
  detailRevealFailSafeTimer = null;
}

const retryLoad = async () => {
  if (!currentPostId.value) return;
  triggerHaptic("tap");
  transitionHandled.value = false;
  contentVisible.value = false;
  await loadPost(currentPostId.value);
  await maybeStartEntryTransition();
};

const goBack = () => {
  triggerHaptic("tap");
  uni.navigateBack();
};

const formatMoney = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
};

const formatPercent = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? `${amount.toFixed(0)}%` : "0%";
};

const formatScore = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
};

const formatFreezeDeadline = (value) => {
  if (!value) return "未知时间";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知时间";
  return date.toLocaleString("zh-CN");
};

const isFavorited = (postId) => {
  if (isExampleMode.value) return exampleFavorited.value;
  return session.state.favoritePostIds.includes(Number(postId));
};

const getTagToneClass = (tag) => `tag--${tag?.tone || "metric"}`;

const toggleFavorite = async () => {
  if (!post.value || actionDisabled.value) return;

  triggerHaptic("tap");
  favoritePending.value = true;
  try {
    if (isExampleMode.value) {
      exampleFavorited.value = !exampleFavorited.value;
      triggerHaptic("success");
      uni.showToast({ title: exampleFavorited.value ? "已模拟收藏" : "已取消模拟收藏", icon: "success" });
      return;
    }

    if (isFavorited(currentPostKey.value)) {
      const result = await listFavorites();
      const favorites = Array.isArray(result) ? result : result.results || [];
      const favorite = favorites.find((item) => item.post === post.value.id);
      if (favorite) {
        await deleteFavorite(favorite.id);
      }
      session.removeFavoritePostId(post.value.id);
      triggerHaptic("success");
      uni.showToast({ title: "已取消收藏", icon: "success" });
      return;
    }

    await createFavorite(post.value.id);
    session.addFavoritePostId(post.value.id);
    triggerHaptic("success");
    uni.showToast({ title: "收藏成功", icon: "success" });
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: "收藏失败", icon: "none" });
  } finally {
    favoritePending.value = false;
  }
};

const goProfileWithHint = () => {
  uni.showToast({ title: "请先完善资料后再继续", icon: "none" });
  setTimeout(() => {
    uni.switchTab({ url: "/pages/profile/index" });
  }, 260);
};

const submitIntent = async () => {
  if (!post.value || actionDisabled.value) return;

  if (isExampleMode.value) {
    triggerHaptic("tap");
    intentPending.value = true;
    setTimeout(() => {
      exampleIntentStatus.value = exampleIntentStatus.value === "pending" ? "selected" : "pending";
      intentPending.value = false;
      triggerHaptic("success");
      uni.showToast({
        title: exampleIntentStatus.value === "pending" ? "已模拟发起联系" : "已模拟进入合作流程",
        icon: "success",
      });
    }, 320);
    return;
  }

  if (post.value.author_is_demo) {
    triggerHaptic("warning");
    uni.showToast({ title: "演示资料仅供浏览", icon: "none" });
    return;
  }
  if (post.value.viewer_intent_status) {
    triggerHaptic("warning");
    uni.showToast({ title: primaryButtonText.value, icon: "none" });
    return;
  }
  if (!session.state.isProfileComplete) {
    triggerHaptic("warning");
    goProfileWithHint();
    return;
  }
  if (isTeacherFrozen.value) {
    triggerHaptic("warning");
    uni.showToast({
      title: `冻结至 ${formatFreezeDeadline(session.state.freezeUntil)}，${session.state.freezeReason || "暂时无法发起新的联系"}`,
      icon: "none",
      duration: 3000,
    });
    return;
  }

  triggerHaptic("tap");
  intentPending.value = true;
  try {
    await createHireIntent(post.value.id);
    triggerHaptic("success");
    uni.showToast({ title: "已发起联系", icon: "success" });
    await loadPost(post.value.id);
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error.message || "申请失败，请稍后重试", icon: "none" });
  } finally {
    intentPending.value = false;
  }
};

const openAuthorProfile = async () => {
  if (!canOpenAuthorProfile.value || !instance?.proxy) return;

  const rects = await measureNodes(instance.proxy, {
    avatar: "#shared-detail-avatar",
  });
  const transitionId = rects.avatar
    ? stageSharedTransition({
        kind: "author-to-public",
        route: "/pages/profile/public",
        source: {
          avatar: rects.avatar,
          avatarText: displayAvatarText.value,
          avatarUrl: displayAvatarUrl.value,
        },
        meta: {
          authorId: post.value.author,
        },
      })
    : "";
  const query = transitionId ? `&transitionId=${encodeURIComponent(transitionId)}` : "";
  const idQuery = isExampleMode.value
    ? `exampleId=${encodeURIComponent(currentPostId.value)}`
    : `id=${post.value.author}`;

  uni.navigateTo({
    url: `/pages/profile/public?${idQuery}${query}`,
  });
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background: linear-gradient(180deg, #faf5ff 0%, #ffffff 40%);
}

.detail-card,
.state-box {
  padding: 28rpx;
  border-radius: 28rpx;
  background: #ffffff;
  transition: opacity 180ms ease, transform 180ms ease;
}

.detail-card.shell-hidden {
  box-shadow: none;
  background: transparent;
}

.state-title,
.section-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.state-subtitle,
.content,
.status-text {
  display: block;
  margin-top: 12rpx;
  font-size: 26rpx;
  line-height: 1.8;
  color: #5b5570;
}

.state-actions {
  display: flex;
  gap: 12rpx;
  margin-top: 28rpx;
}

.top-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20rpx;
}

.title-wrap {
  flex: 1;
}

.title {
  display: block;
  font-size: 36rpx;
  line-height: 1.45;
  font-weight: 700;
  color: #24104f;
}

.shared-node-hidden {
  visibility: hidden;
}

.detail-body {
  opacity: 0;
  transform: translateY(10rpx);
  transition: opacity 180ms ease, transform 180ms ease;
}

.detail-body.revealed {
  opacity: 1;
  transform: translateY(0);
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 18rpx;
}

.tag {
  padding: 10rpx 18rpx;
  border-radius: 9999rpx;
  border: 1rpx solid transparent;
  font-size: 22rpx;
}

.tag--role {
  background: #f3e8ff;
  border-color: #e9d5ff;
  color: #7e22ce;
}

.tag--location {
  background: #eaf6ff;
  border-color: #bae6fd;
  color: #0369a1;
}

.tag--goal {
  background: #feecec;
  border-color: #fecaca;
  color: #dc2626;
}

.tag--subject {
  background: #ecfdf3;
  border-color: #bbf7d0;
  color: #15803d;
}

.tag--verification {
  background: #fff4e8;
  border-color: #fdba74;
  color: #c2410c;
}

.tag--metric {
  background: #f3f4f6;
  border-color: #e5e7eb;
  color: #4b5563;
}

.price-wrap {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8rpx;
}

.price-label {
  font-size: 20rpx;
  color: #8a7ca5;
}

.price-value {
  font-size: 36rpx;
  font-weight: 700;
  color: #6d28d9;
}

.publisher-card {
  display: flex;
  gap: 16rpx;
  margin-top: 24rpx;
  padding: 22rpx;
  border-radius: 22rpx;
  background: #faf5ff;
}

.avatar-button {
  flex-shrink: 0;
}

.avatar-button.is-disabled {
  pointer-events: none;
}

.avatar {
  width: 92rpx;
  height: 92rpx;
  border-radius: 9999rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: linear-gradient(135deg, #ede9fe, #ddd6fe);
  color: #6d28d9;
}

.avatar-image {
  width: 100%;
  height: 100%;
}

.avatar-text {
  font-size: 32rpx;
  font-weight: 700;
  color: #6d28d9;
}

.publisher-copy {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.publisher-name {
  font-size: 28rpx;
  font-weight: 600;
  color: #2e1065;
}

.publisher-meta {
  font-size: 24rpx;
  color: #8a7ca5;
}

.publisher-link {
  margin-top: 6rpx;
  font-size: 22rpx;
  color: #6d28d9;
}

.example-banner {
  margin-top: 22rpx;
  padding: 22rpx 24rpx;
  border-radius: 22rpx;
  background: linear-gradient(135deg, #eff6ff, #ffffff);
  border: 1rpx solid rgba(59, 130, 246, 0.16);
}

.example-banner-title {
  display: block;
  font-size: 26rpx;
  font-weight: 700;
  color: #1d4ed8;
}

.example-banner-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #475569;
}

.section {
  margin-top: 24rpx;
}

.action-row {
  display: flex;
  gap: 12rpx;
  margin-top: 28rpx;
}

.primary-btn,
.ghost-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 22rpx 24rpx;
  border-radius: 18rpx;
  font-size: 28rpx;
}

.primary-btn {
  background: #7c3aed;
  color: #ffffff;
}

.ghost-btn {
  background: #f5f3ff;
  color: #7c3aed;
}

.ghost-btn.active {
  background: #ede9fe;
  color: #6d28d9;
}

.loading-card {
  background: rgba(245, 243, 255, 0.85);
}

.skeleton-line,
.price-skeleton,
.skeleton-tag,
.skeleton-avatar {
  border-radius: 18rpx;
}

.title-skeleton {
  width: 72%;
  height: 76rpx;
}

.price-skeleton {
  width: 180rpx;
  height: 112rpx;
}

.skeleton-tag {
  width: 132rpx;
  height: 48rpx;
}

.skeleton-avatar {
  width: 92rpx;
  height: 92rpx;
  border-radius: 9999rpx;
}

.name-skeleton {
  width: 36%;
  height: 38rpx;
}

.meta-skeleton {
  width: 70%;
  height: 28rpx;
}

.meta-skeleton.short {
  width: 52%;
}

.section-title-skeleton {
  width: 28%;
  height: 42rpx;
}

.content-line {
  margin-top: 18rpx;
  height: 30rpx;
}

.content-line.short {
  width: 72%;
}
</style>
