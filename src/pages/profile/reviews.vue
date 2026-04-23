<template>
  <view class="page">
    <view class="hero-card feedback-card">
      <view>
        <text class="hero-title">有效评价</text>
        <text class="hero-subtitle">{{ pageSubtitle }}</text>
      </view>
      <view class="hero-score">
        <text class="score-value">{{ averageScoreText }}</text>
        <text class="score-label">平均评分</text>
      </view>
    </view>

    <view v-if="showTabs" class="tab-row">
      <button
        class="tab-btn feedback-button"
        :class="{ active: activeTab === 'received' }"
        @click="activeTab = 'received'"
      >
        收到的评价
      </button>
      <button
        class="tab-btn feedback-button"
        :class="{ active: activeTab === 'sent' }"
        @click="activeTab = 'sent'"
      >
        我写出的
      </button>
    </view>

    <view v-if="loading" class="list-wrap">
      <view v-for="n in 3" :key="n" class="review-card feedback-card feedback-skeleton">
        <view class="skeleton-title feedback-skeleton-block"></view>
        <view class="skeleton-line feedback-skeleton-block"></view>
        <view class="skeleton-line short feedback-skeleton-block"></view>
      </view>
    </view>

    <view v-else-if="loadError" class="state-card feedback-card">
      <text class="state-title">评价暂时无法加载</text>
      <text class="state-text">{{ loadError }}</text>
      <button class="ghost-btn feedback-button" @click="loadReviews">重新加载</button>
    </view>

    <view v-else-if="visibleReviews.length === 0" class="state-card feedback-card">
      <text class="state-title">暂无有效评价</text>
      <text class="state-text">订单交易成功后，双方都可以评价对方，提交后会收录在这里。</text>
    </view>

    <view v-else class="list-wrap">
      <view v-for="review in visibleReviews" :key="review.id" class="review-card feedback-card">
        <view class="review-head">
          <view class="reviewer">
            <view class="avatar">{{ avatarText(review.reviewer_detail) }}</view>
            <view class="reviewer-copy">
              <text class="review-title">{{ reviewTitle(review) }}</text>
              <text class="review-meta">{{ formatDateTime(review.created_at) }}</text>
            </view>
          </view>
          <text class="rating">{{ starText(review.score) }}</text>
        </view>

        <view v-if="review.tags?.length" class="tag-row-list">
          <text v-for="tag in review.tags" :key="tag" class="tag">{{ tag }}</text>
        </view>

        <text class="content-text">{{ review.content || "对方暂未填写文字评价。" }}</text>

        <view class="order-box">
          <text class="order-label">关联订单</text>
          <text class="order-title">{{ orderSubject(review) }}</text>
          <text class="order-meta">{{ orderParties(review) }}</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, ref } from "vue";
import { onLoad, onShow } from "@dcloudio/uni-app";

import { listReviews } from "@/api/transactions";
import { useSessionStore } from "@/store/session";

const session = useSessionStore();

const loading = ref(true);
const loadError = ref("");
const reviews = ref([]);
const targetUserId = ref("");
const titleName = ref("");
const activeTab = ref("received");
const loadedOnce = ref(false);

const currentUserId = computed(() => session.state.me?.id);
const isOwnPage = computed(
  () => !!targetUserId.value && Number(targetUserId.value) === Number(currentUserId.value)
);
const showTabs = computed(() => isOwnPage.value);
const receivedReviews = computed(() =>
  reviews.value.filter((item) => Number(item.reviewee) === Number(targetUserId.value))
);
const sentReviews = computed(() =>
  reviews.value.filter((item) => Number(item.reviewer) === Number(currentUserId.value))
);
const visibleReviews = computed(() => {
  if (!showTabs.value) return receivedReviews.value;
  return activeTab.value === "sent" ? sentReviews.value : receivedReviews.value;
});
const averageScoreText = computed(() => {
  if (!receivedReviews.value.length) return "0.0";
  const total = receivedReviews.value.reduce((sum, item) => sum + Number(item.score || 0), 0);
  return (total / receivedReviews.value.length).toFixed(1);
});
const pageSubtitle = computed(() => {
  const name = titleName.value || "该用户";
  const count = receivedReviews.value.length;
  return `${name}已收录 ${count} 条交易成功后的有效评价`;
});

onLoad((options) => {
  targetUserId.value = options?.userId ? String(options.userId) : "";
  titleName.value = options?.title ? decodeURIComponent(options.title) : "";
});

onShow(async () => {
  if (!loadedOnce.value) {
    await loadReviews();
  }
});

async function loadReviews() {
  loading.value = true;
  loadError.value = "";
  try {
    if (!targetUserId.value && currentUserId.value) {
      targetUserId.value = String(currentUserId.value);
    }
    const params = isOwnPage.value || !targetUserId.value ? {} : { user_id: targetUserId.value };
    const payload = await listReviews(params);
    reviews.value = normalizeRows(payload);
    loadedOnce.value = true;
  } catch (error) {
    loadError.value = error.message || "评价加载失败，请稍后再试。";
  } finally {
    loading.value = false;
  }
}

function normalizeRows(payload) {
  return Array.isArray(payload) ? payload : payload?.results || [];
}

function displayName(detail) {
  return detail?.nickname || detail?.phone || "匿名用户";
}

function avatarText(detail) {
  return displayName(detail).slice(0, 1);
}

function reviewTitle(review) {
  const reviewer = displayName(review.reviewer_detail);
  const reviewee = displayName(review.reviewee_detail);
  return `${reviewer} 评价了 ${reviewee}`;
}

function starText(score) {
  const amount = Math.max(1, Math.min(5, Number(score || 0)));
  return `${amount.toFixed(0)} 星`;
}

function orderSubject(review) {
  return review.order_detail?.post_detail?.subject || `订单 #${review.order}`;
}

function orderParties(review) {
  const order = review.order_detail || {};
  const publisher = displayName(order.publisher_user_detail);
  const candidate = displayName(order.candidate_user_detail);
  return `发布方：${publisher} · 联系方：${candidate}`;
}

function formatDateTime(value) {
  if (!value) return "时间未知";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "时间未知";
  return date.toLocaleString("zh-CN");
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx 24rpx 80rpx;
  box-sizing: border-box;
  background: linear-gradient(180deg, var(--brand-surface) 0%, #ffffff 42%, var(--brand-page-end-soft) 100%);
}

.hero-card,
.review-card,
.state-card {
  border-radius: 24rpx;
  padding: 28rpx;
  background: #ffffff;
}

.hero-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24rpx;
}

.hero-title,
.state-title {
  display: block;
  font-size: 32rpx;
  font-weight: 700;
  color: #2e1065;
}

.hero-subtitle,
.state-text,
.review-meta,
.content-text,
.order-meta {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.hero-score {
  flex-shrink: 0;
  min-width: 128rpx;
  padding: 18rpx;
  border-radius: 20rpx;
  background: var(--brand-surface-soft);
  text-align: center;
}

.score-value {
  display: block;
  font-size: 34rpx;
  font-weight: 700;
  color: var(--brand-primary-deep);
}

.score-label {
  display: block;
  margin-top: 6rpx;
  font-size: 20rpx;
  color: #7c6f98;
}

.tab-row {
  display: flex;
  gap: 14rpx;
  margin: 20rpx 0;
}

.tab-btn {
  flex: 1;
  padding: 18rpx 20rpx;
  border-radius: 18rpx;
  background: var(--brand-surface-soft);
  color: var(--brand-primary-deep);
  font-size: 24rpx;
}

.tab-btn.active {
  background: var(--brand-primary-strong);
  color: #ffffff;
}

.list-wrap {
  display: flex;
  flex-direction: column;
  gap: 18rpx;
  margin-top: 20rpx;
}

.review-head,
.reviewer {
  display: flex;
  align-items: center;
}

.review-head {
  justify-content: space-between;
  gap: 18rpx;
}

.reviewer {
  flex: 1;
  min-width: 0;
  gap: 16rpx;
}

.avatar {
  width: 72rpx;
  height: 72rpx;
  border-radius: 9999rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  background: linear-gradient(135deg, var(--brand-surface-strong), rgba(var(--brand-primary-rgb), 0.28));
  color: var(--brand-primary-deep);
  font-size: 28rpx;
  font-weight: 700;
}

.reviewer-copy {
  flex: 1;
  min-width: 0;
}

.review-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #24104f;
}

.rating {
  padding: 10rpx 16rpx;
  border-radius: 9999rpx;
  background: rgba(var(--brand-primary-rgb), 0.12);
  color: var(--brand-primary-deep);
  font-size: 24rpx;
  font-weight: 700;
}

.tag-row-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10rpx;
  margin-top: 20rpx;
}

.tag {
  padding: 8rpx 16rpx;
  border-radius: 9999rpx;
  background: #f3f4f6;
  color: #4b5563;
  font-size: 22rpx;
}

.content-text {
  color: #374151;
}

.order-box {
  margin-top: 20rpx;
  padding: 20rpx;
  border-radius: 18rpx;
  background: var(--brand-surface-soft);
}

.order-label {
  display: block;
  font-size: 22rpx;
  color: #7c6f98;
}

.order-title {
  display: block;
  margin-top: 6rpx;
  font-size: 26rpx;
  font-weight: 700;
  color: #24104f;
}

.ghost-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  margin-top: 24rpx;
  padding: 20rpx 24rpx;
  border-radius: 18rpx;
  background: var(--brand-surface);
  color: var(--brand-primary-deep);
  font-size: 26rpx;
}

.skeleton-title {
  width: 48%;
  height: 38rpx;
  border-radius: 18rpx;
}

.skeleton-line {
  width: 86%;
  height: 28rpx;
  margin-top: 18rpx;
  border-radius: 18rpx;
}

.skeleton-line.short {
  width: 62%;
}
</style>
