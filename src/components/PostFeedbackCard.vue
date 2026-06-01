<template>
  <view
    :id="nodeIds.card"
    class="post-card feedback-card is-pressable"
    :class="{
      'is-active': active,
      'is-pending': pending,
      'is-disabled': disabled,
      compact,
    }"
    @click="handleSelect"
  >
    <view v-if="statusText" class="card-status-chip">{{ statusText }}</view>

    <view class="post-top">
      <view class="author-wrap">
        <view :id="nodeIds.avatar" class="avatar">
          <image
            v-if="displayAvatarUrl"
            class="avatar-image"
            :src="displayAvatarUrl"
            mode="aspectFill"
            @error="handleAvatarError"
          />
          <text v-else class="avatar-text">{{ displayAvatar }}</text>
        </view>
        <view class="author-copy">
          <text class="author-name">{{ displayAuthorName }}</text>
          <text class="author-meta">{{ displayAuthorMeta }}</text>
        </view>
      </view>
    </view>

    <view class="title-row">
      <view class="title-main">
        <text :id="nodeIds.title" class="post-title">{{ displayTitle }}</text>
      </view>
      <view class="price-wrap title-price-wrap">
        <text class="price-label">防欺诈保证金 / 信息服务费</text>
        <text class="price-value">￥{{ displayPrice }}</text>
      </view>
    </view>

    <view class="tags">
      <text
        v-for="tag in displayTags"
        :key="`${tag.kind}-${tag.text}`"
        class="tag"
        :class="getTagToneClass(tag)"
      >
        {{ tag.text }}
      </text>
    </view>

    <text class="post-content">{{ displayContent }}</text>

    <view class="card-footer">
      <text class="footer-time">{{ displayTime }}</text>
      <view v-if="showActions" class="footer-actions">
        <button
          class="card-btn primary feedback-button"
          :class="{
            'is-pending': intentPending,
            'is-disabled': disabled,
          }"
          :disabled="disabled"
          @click.stop="emit('intent')"
        >
          {{ intentPending ? "处理中..." : primaryText }}
        </button>
        <button
          v-if="showFavorite"
          class="card-btn secondary feedback-button"
          :class="{
            active: favorited,
            'is-pending': favoritePending,
            'is-disabled': disabled,
          }"
          :disabled="disabled"
          @click.stop="emit('favorite')"
        >
          {{ favoritePending ? "处理中..." : secondaryLabel }}
        </button>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, getCurrentInstance } from "vue";

import { getEmployerDisplayLabel } from "@/utils/employer-identity";
import { debugImageUrl, normalizeImageUrl } from "@/utils/image-url";
import { measureNodes } from "@/utils/shared-transition";
import { buildPostTags } from "@/utils/tags";

const props = defineProps({
  post: {
    type: Object,
    required: true,
  },
  primaryText: {
    type: String,
    default: "查看详情",
  },
  secondaryText: {
    type: String,
    default: "",
  },
  favorited: {
    type: Boolean,
    default: false,
  },
  favoritePending: {
    type: Boolean,
    default: false,
  },
  intentPending: {
    type: Boolean,
    default: false,
  },
  disabled: {
    type: Boolean,
    default: false,
  },
  active: {
    type: Boolean,
    default: false,
  },
  pending: {
    type: Boolean,
    default: false,
  },
  compact: {
    type: Boolean,
    default: false,
  },
  showActions: {
    type: Boolean,
    default: true,
  },
  showFavorite: {
    type: Boolean,
    default: true,
  },
  statusText: {
    type: String,
    default: "",
  },
});

const emit = defineEmits(["select", "favorite", "intent"]);
const instance = getCurrentInstance();
const nodeKey = `post-card-${instance?.uid || Math.random().toString(36).slice(2)}`;
const nodeIds = {
  card: `${nodeKey}-card`,
  title: `${nodeKey}-title`,
  avatar: `${nodeKey}-avatar`,
};

const displayAvatar = computed(() => (props.post.author_name || "匿").slice(0, 1));
const displayAvatarUrl = computed(() => normalizeImageUrl(props.post.author_avatar_url, {
  label: "post-card.author_avatar_url",
}));
const displayAuthorName = computed(() => props.post.author_name || "匿名用户");
const displayAuthorMeta = computed(() => {
  if (props.post.author_role_text && props.post.score_label) {
    return `${props.post.author_role_text} · ${props.post.score_label} ${formatScore(props.post.score)}`;
  }

  const roleLabel = props.post.author_role === "teacher"
    ? "老师"
    : getEmployerDisplayLabel(props.post.author_employer_identity);
  const scoreValue = props.post.author_role === "teacher"
    ? props.post.author_total_score
    : props.post.author_exposure_score;
  return `${roleLabel} · 评分 ${formatScore(scoreValue)}`;
});
const displayTitle = computed(() => props.post.subject || "未命名帖子");
const displayContent = computed(() => props.post.content || "暂无正文内容");
const displayTime = computed(() => props.post.time_text || formatDate(props.post.created_at));
const displayPrice = computed(() => formatMoney(props.post.unlock_fee));
const secondaryLabel = computed(() => props.secondaryText || (props.favorited ? "已收藏" : "收藏"));
const displayTags = computed(() => buildPostTags(props.post, { max: 5 }));

async function buildTransitionSource() {
  if (!instance?.proxy) return null;

  const rects = await measureNodes(instance.proxy, {
    card: `#${nodeIds.card}`,
    title: `#${nodeIds.title}`,
    avatar: `#${nodeIds.avatar}`,
  });

  if (!rects.card || !rects.title) {
    return null;
  }

  return {
    card: rects.card,
    title: rects.title,
    avatar: rects.avatar,
    viewport: rects.viewport,
    titleText: displayTitle.value,
    avatarText: displayAvatar.value,
    avatarUrl: displayAvatarUrl.value,
    subject: displayTitle.value,
  };
}

async function handleSelect() {
  const transitionSource = await buildTransitionSource();
  emit("select", {
    transitionSource,
    subject: displayTitle.value,
  });
}

function handleAvatarError(event) {
  debugImageUrl("post-card.author_avatar_url.error", props.post.author_avatar_url, displayAvatarUrl.value, {
    event,
  });
}

function formatMoney(value) {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
}

function formatScore(value) {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
}

function formatDate(value) {
  if (!value) return "未知时间";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知时间";
  return date.toLocaleDateString("zh-CN");
}

function getTagToneClass(tag) {
  return `tag--${tag?.tone || "metric"}`;
}
</script>

<style scoped>
.post-card {
  position: relative;
  margin-bottom: 36rpx;
  padding: 30rpx;
  border-radius: 28rpx;
  background:
    linear-gradient(#ffffff, #ffffff) padding-box,
    linear-gradient(135deg, rgba(66, 32, 120, 0.12), rgba(168, 135, 238, 0.2)) border-box;
  border: 1rpx solid transparent;
}

.post-card.compact {
  padding: 26rpx;
}

.card-status-chip {
  position: absolute;
  top: 18rpx;
  right: 18rpx;
  z-index: 2;
  padding: 8rpx 16rpx;
  border-radius: 9999rpx;
  background: rgba(var(--brand-primary-rgb), 0.14);
  color: var(--brand-primary-deep);
  font-size: 20rpx;
  font-weight: 600;
}

.post-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24rpx;
}

.author-wrap {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 18rpx;
}

.avatar {
  width: 88rpx;
  height: 88rpx;
  border-radius: 9999rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: linear-gradient(135deg, var(--brand-surface-strong), rgba(var(--brand-primary-rgb), 0.3));
  color: var(--brand-primary-deep);
}

.avatar-image {
  width: 100%;
  height: 100%;
}

.avatar-text {
  font-size: 32rpx;
  font-weight: 700;
  color: var(--brand-primary-deep);
}

.author-copy {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 10rpx;
}

.author-name {
  font-size: 28rpx;
  font-weight: 600;
  color: #2e1065;
}

.author-meta {
  font-size: 22rpx;
  color: #8a7ca5;
}

.title-row {
  margin-top: 24rpx;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24rpx;
}

.title-main {
  flex: 1;
  min-width: 0;
}

.post-title {
  display: block;
  font-size: 34rpx;
  line-height: 1.4;
  font-weight: 800;
  color: #24104f;
}

.price-wrap {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 6rpx;
  flex-shrink: 0;
}

.price-label {
  font-size: 20rpx;
  color: #8a7ca5;
}

.price-value {
  font-size: 38rpx;
  font-weight: 800;
  color: var(--brand-primary-deep);
}

.title-price-wrap {
  padding: 14rpx 18rpx;
  border-radius: 20rpx;
  background: var(--brand-gradient-soft);
  box-shadow: inset 0 0 0 1rpx rgba(var(--brand-primary-rgb), 0.12);
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 14rpx;
  margin-top: 22rpx;
}

.tag {
  padding: 10rpx 20rpx;
  border-radius: 9999rpx;
  border: 1rpx solid #e5e7eb;
  background: #f3f4f6;
  color: #374151;
  font-size: 22rpx;
  font-weight: 600;
}

.tag--role {
  background: #f3f4f6;
  border-color: #e5e7eb;
  color: #374151;
}

.tag--location {
  background: #f3f4f6;
  border-color: #e5e7eb;
  color: #374151;
}

.tag--goal {
  background: #f3f4f6;
  border-color: #e5e7eb;
  color: #374151;
}

.tag--subject {
  background: #f3f4f6;
  border-color: #e5e7eb;
  color: #374151;
}

.tag--verification {
  background: #f3f4f6;
  border-color: #e5e7eb;
  color: #374151;
}

.tag--metric {
  background: #f3f4f6;
  border-color: #e5e7eb;
  color: #374151;
}

.post-content {
  display: -webkit-box;
  margin-top: 22rpx;
  font-size: 26rpx;
  line-height: 1.8;
  color: #5b5570;
  overflow: hidden;
  text-overflow: ellipsis;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
}

.card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-top: 28rpx;
  padding-top: 22rpx;
  border-top: 1rpx solid rgba(var(--brand-primary-rgb), 0.16);
}

.footer-time {
  font-size: 22rpx;
  color: #9ca3af;
}

.footer-actions {
  display: flex;
  gap: 12rpx;
}

.card-btn {
  min-width: 172rpx;
  padding: 16rpx 24rpx;
  border-radius: 18rpx;
  font-size: 24rpx;
}

.card-btn.primary {
  background: var(--brand-gradient);
  color: #ffffff;
  box-shadow: 0 10rpx 22rpx rgba(126, 105, 171, 0.14);
}

.card-btn.secondary {
  background: var(--brand-surface);
  color: var(--brand-primary-strong);
}

.card-btn.secondary.active {
  background: var(--brand-surface-strong);
  color: var(--brand-primary-deep);
}
</style>
