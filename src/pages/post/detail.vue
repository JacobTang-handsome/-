<template>
  <view class="page">
    <view v-if="loading" class="detail-card feedback-card">
      <text class="state-title">正在加载帖子...</text>
    </view>

    <view v-else-if="!post" class="detail-card feedback-card">
      <text class="state-title">帖子暂时无法查看</text>
      <button class="ghost-btn feedback-button" @click="goBack">返回</button>
    </view>

    <view v-else class="detail-card feedback-card">
      <view class="top-row">
        <view class="title-wrap">
          <text class="title">{{ post.subject || "未命名帖子" }}</text>
          <view class="tags">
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

        <view class="price-wrap">
          <text class="price-label">课时费</text>
          <text class="price-value">¥{{ formatMoney(post.unlock_fee) }}</text>
        </view>
      </view>

      <view class="publisher-card" @click="openAuthorProfile">
        <view :id="authorNodeIds.avatar" class="avatar">
          <image
            v-if="authorAvatarUrl"
            class="avatar-image"
            :src="authorAvatarUrl"
            mode="aspectFill"
            @error="handleAuthorAvatarError"
          />
          <text v-else class="avatar-text">{{ (post.author_name || "匿").slice(0, 1) }}</text>
        </view>
        <view class="publisher-copy">
          <text class="publisher-name">{{ post.author_name || "匿名用户" }}</text>
          <text class="publisher-meta">
            {{ authorRoleLabel }} · 成交 {{ post.author_completed_order_count || 0 }} 单
          </text>
        </view>
        <text class="publisher-hint">点击头像查看详细个人信息</text>
      </view>

      <view class="section">
        <text class="section-title">完整内容</text>
        <text class="content">{{ post.content || "暂无正文内容" }}</text>
      </view>

      <view v-if="locationSummary" class="location-panel">
        <text class="section-title">区域信息</text>
        <text class="location-line">{{ locationSummary }}</text>
        <text v-if="subwaySummary" class="location-line subtle">{{ subwaySummary }}</text>
        <text v-if="post.location_text" class="location-line detail">{{ post.location_text }}</text>
      </view>

      <view class="section">
        <text class="section-title">当前状态</text>
        <text class="content">{{ currentStatusText }}</text>
      </view>

      <view class="action-row">
        <button class="primary-btn feedback-button" :disabled="intentPending" @click="submitIntent">
          {{ intentPending ? "处理中..." : primaryButtonText }}
        </button>
        <button class="ghost-btn feedback-button" :disabled="favoritePending" @click="toggleFavorite">
          {{ favoritePending ? "处理中..." : (isFavorited ? "已收藏" : "收藏") }}
        </button>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, getCurrentInstance, ref } from "vue";
import { onLoad } from "@dcloudio/uni-app";

import { createFavorite, deleteFavorite, listFavorites } from "@/api/interactions";
import { getPost } from "@/api/posts";
import { createHireIntent } from "@/api/transactions";
import { useSessionStore } from "@/store/session";
import { getEmployerDisplayLabel } from "@/utils/employer-identity";
import { debugImageUrl, normalizeImageUrl } from "@/utils/image-url";
import { triggerHaptic } from "@/utils/haptics";
import { ensurePrivacyConsent } from "@/utils/privacy-consent";
import { measureNodes, stageSharedTransition } from "@/utils/shared-transition";
import { buildPostTags } from "@/utils/tags";

const instance = getCurrentInstance();
const session = useSessionStore();
const loading = ref(true);
const post = ref(null);
const favoritePending = ref(false);
const intentPending = ref(false);
const authorNodeIds = {
  avatar: `post-detail-author-avatar-${instance?.uid || Math.random().toString(36).slice(2)}`,
};

const authorAvatarUrl = computed(() => normalizeImageUrl(post.value?.author_avatar_url, {
  label: "post-detail.author_avatar_url",
}));
const detailTags = computed(() => buildPostTags(post.value, { max: 5 }));
const authorRoleLabel = computed(() => (
  post.value?.author_role === "teacher" ? "老师" : getEmployerDisplayLabel(post.value?.author_employer_identity)
));
const isFavorited = computed(() => (session.state.favoritePostIds || []).includes(Number(post.value?.id || 0)));
const locationSummary = computed(() => (
  [
    post.value?.location_province,
    post.value?.location_city,
    post.value?.location_district,
    post.value?.location_street,
  ].filter(Boolean).join(" / ")
));
const subwaySummary = computed(() => (
  [
    post.value?.location_subway_station,
    post.value?.location_subway_line ? `${post.value.location_subway_line}号线` : "",
  ].filter(Boolean).join(" / ")
));
const primaryButtonText = computed(() => {
  if (!post.value) return "发起联系";
  if (post.value.viewer_intent_status === "pending") return "已发起联系";
  if (post.value.viewer_intent_status === "selected") return "已进入合作流程";
  if (post.value.viewer_intent_status === "frozen") return "等待当前合作结束";
  return "发起联系";
});
const currentStatusText = computed(() => {
  if (!post.value) return "";
  if (post.value.viewer_intent_status === "selected") return "你已经进入合作流程。";
  if (post.value.viewer_intent_status === "pending") return "你已经发起联系，等待对方确认。";
  if (post.value.viewer_intent_status === "frozen") return "当前信息已有进行中的合作流程。";
  return "当前信息可以立即发起联系。";
});

onLoad(async (options) => {
  if (!options?.id) {
    loading.value = false;
    return;
  }
  try {
    post.value = await getPost(Number(options.id));
  } catch (error) {
    post.value = null;
  } finally {
    loading.value = false;
  }
});

function formatMoney(value) {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
}

function handleAuthorAvatarError(event) {
  debugImageUrl("post-detail.author_avatar_url.error", post.value?.author_avatar_url, authorAvatarUrl.value, {
    event,
  });
}

function getTagToneClass(tag) {
  return `tag--${tag?.tone || "metric"}`;
}

async function buildAuthorTransitionSource() {
  if (!instance?.proxy) return null;

  const rects = await measureNodes(instance.proxy, {
    avatar: `#${authorNodeIds.avatar}`,
  });

  if (!rects.avatar) {
    return null;
  }

  return {
    avatar: rects.avatar,
    viewport: rects.viewport,
    avatarText: (post.value?.author_name || "匿").slice(0, 1),
    avatarUrl: authorAvatarUrl.value,
  };
}

async function openAuthorProfile() {
  const authorId = Number(post.value?.author || 0);
  if (!Number.isFinite(authorId) || authorId <= 0) return;

  triggerHaptic("tap");
  const transitionSource = await buildAuthorTransitionSource();
  const transitionId = transitionSource
    ? stageSharedTransition({
        kind: "author-to-public",
        route: "/packageProfile/public",
        source: transitionSource,
        meta: {
          userId: authorId,
        },
      })
    : "";
  const query = transitionId ? `&transitionId=${encodeURIComponent(transitionId)}` : "";

  uni.navigateTo({
    url: `/packageProfile/public?id=${authorId}${query}`,
  });
}

async function toggleFavorite() {
  if (!post.value || favoritePending.value) return;
  favoritePending.value = true;
  triggerHaptic("tap");
  try {
    if (isFavorited.value) {
      const result = await listFavorites();
      const rows = Array.isArray(result) ? result : result.results || [];
      const favorite = rows.find((item) => item.post === post.value.id);
      if (favorite) {
        await deleteFavorite(favorite.id);
      }
      session.removeFavoritePostId(post.value.id);
      uni.showToast({ title: "已取消收藏", icon: "success" });
    } else {
      await createFavorite(post.value.id);
      session.addFavoritePostId(post.value.id);
      uni.showToast({ title: "收藏成功", icon: "success" });
    }
  } catch (error) {
    uni.showToast({ title: "收藏失败", icon: "none" });
  } finally {
    favoritePending.value = false;
  }
}

async function submitIntent() {
  if (!post.value || intentPending.value || post.value.viewer_intent_status) return;
  if (!(await ensurePrivacyConsent("phone"))) return;
  intentPending.value = true;
  triggerHaptic("tap");
  try {
    await createHireIntent(post.value.id);
    uni.showToast({ title: "已发起联系", icon: "success" });
    post.value = await getPost(post.value.id);
  } catch (error) {
    uni.showToast({ title: error?.message || "申请失败", icon: "none" });
  } finally {
    intentPending.value = false;
  }
}

function goBack() {
  uni.navigateBack();
}
</script>

<style scoped>
.page { min-height: 100vh; padding: 32rpx 24rpx 48rpx; box-sizing: border-box; background: linear-gradient(180deg, var(--brand-surface-soft) 0%, #ffffff 40%, var(--brand-page-end-soft) 100%); }
.detail-card { padding: 32rpx; border-radius: 28rpx; background: #ffffff; }
.top-row { display: flex; align-items: flex-start; justify-content: space-between; gap: 24rpx; }
.title-wrap { flex: 1; }
.title, .section-title, .state-title { display: block; font-size: 30rpx; font-weight: 700; color: #24104f; }
.tags { display: flex; flex-wrap: wrap; gap: 14rpx; margin-top: 22rpx; }
.tag { padding: 10rpx 18rpx; border-radius: 9999rpx; border: 1rpx solid #e5e7eb; background: #f3f4f6; color: #374151; font-size: 22rpx; }
.price-wrap { display: flex; flex-direction: column; align-items: flex-end; gap: 8rpx; }
.price-label { font-size: 20rpx; color: #8a7ca5; }
.price-value { font-size: 36rpx; font-weight: 700; color: var(--brand-primary-deep); }
.publisher-card { display: flex; align-items: center; gap: 18rpx; margin-top: 32rpx; padding: 24rpx; border-radius: 22rpx; background: var(--brand-surface-soft); }
.avatar { width: 92rpx; height: 92rpx; border-radius: 9999rpx; display: flex; align-items: center; justify-content: center; overflow: hidden; background: linear-gradient(135deg, var(--brand-surface-strong), rgba(var(--brand-primary-rgb), 0.3)); }
.avatar-image { width: 100%; height: 100%; }
.avatar-text { font-size: 32rpx; font-weight: 700; color: var(--brand-primary-deep); }
.publisher-copy { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 10rpx; }
.publisher-name { font-size: 28rpx; font-weight: 600; color: #2e1065; }
.publisher-meta, .content, .location-line { font-size: 24rpx; color: #5b5570; line-height: 1.8; }
.publisher-hint { flex-shrink: 0; font-size: 22rpx; color: #9ca3af; line-height: 1.5; }
.section, .location-panel { margin-top: 32rpx; }
.location-panel { padding: 28rpx; border-radius: 24rpx; background: linear-gradient(145deg, rgba(245, 241, 253, 0.96), rgba(255, 255, 255, 0.98)); border: 1rpx solid rgba(var(--brand-primary-rgb), 0.34); }
.location-line.subtle { color: #6b7280; margin-top: 10rpx; }
.location-line.detail { margin-top: 10rpx; color: #24104f; }
.action-row { display: flex; gap: 12rpx; margin-top: 34rpx; }
.primary-btn, .ghost-btn { flex: 1; display: flex; align-items: center; justify-content: center; padding: 22rpx 24rpx; border-radius: 18rpx; font-size: 28rpx; }
.primary-btn { background: var(--brand-primary-strong); color: #ffffff; }
.ghost-btn { background: var(--brand-surface); color: var(--brand-primary-strong); }
</style>
