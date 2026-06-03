<template>
  <view class="favorites-page">
    <view v-if="loading" class="favorites-list">
      <view v-for="n in 3" :key="n" class="favorite-item feedback-card feedback-skeleton">
        <view class="skeleton-line title-line feedback-skeleton-block"></view>
        <view class="skeleton-line subtitle-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line short feedback-skeleton-block"></view>
        <view class="skeleton-btn feedback-skeleton-block"></view>
      </view>
    </view>

    <view v-else-if="favorites.length === 0" class="state-box feedback-card">
      <text class="state-title">你还没有收藏任何帖子</text>
      <text class="state-subtitle">去搜索页看看，找到合适内容后就能同步到这里。</text>
      <button class="primary-btn feedback-button" @click="goToSearch">去搜索</button>
    </view>

    <view v-else class="favorites-list">
      <view
        v-for="favorite in favorites"
        :key="favorite.id"
        class="favorite-item feedback-card is-pressable"
        :class="{
          'is-pending': removingIds.includes(favorite.id),
          'is-disabled': removingIds.includes(favorite.id),
        }"
      >
        <view class="item-head">
          <view>
            <text class="post-title">{{ favorite.post_detail?.subject || favorite.post_subject || "未命名帖子" }}</text>
            <text class="post-author">{{ favorite.post_detail?.author_name || "匿名用户" }}</text>
          </view>
          <text class="post-type">
            {{ favorite.post_detail?.post_type_display || favorite.post_detail?.post_type || favorite.post_type || "帖子" }}
          </text>
        </view>

        <text class="post-content">{{ favorite.post_detail?.content || "暂无内容" }}</text>

        <view class="meta-list">
          <text class="meta-item">课时费：¥{{ formatFee(favorite.post_detail?.unlock_fee || favorite.post_unlock_fee) }}</text>
          <text class="meta-item">收藏时间：{{ formatDate(favorite.created_at || favorite.post_detail?.created_at) }}</text>
        </view>

        <button
          class="danger-btn feedback-button"
          :class="{ 'is-pending': removingIds.includes(favorite.id), 'is-disabled': removingIds.includes(favorite.id) }"
          :disabled="removingIds.includes(favorite.id)"
          @click="removeFavorite(favorite.id, favorite.post)"
        >
          {{ removingIds.includes(favorite.id) ? "处理中..." : "取消收藏" }}
        </button>
      </view>
    </view>
  </view>
</template>

<script setup>
import { onMounted, ref } from "vue";

import { deleteFavorite, listFavorites } from "@/api/interactions";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";

const session = useSessionStore();
const favorites = ref([]);
const loading = ref(true);
const removingIds = ref([]);

onMounted(async () => {
  await Promise.all([session.loadFavoritePostIds(), loadFavorites()]);
});

const loadFavorites = async () => {
  loading.value = true;
  try {
    const result = await listFavorites();
    favorites.value = Array.isArray(result) ? result : result.results || [];
  } catch (error) {
    favorites.value = [];
    uni.showToast({ title: "加载收藏失败", icon: "none" });
  } finally {
    loading.value = false;
  }
};

const formatDate = (dateStr) => {
  if (!dateStr) return "未知";

  const date = new Date(dateStr);
  if (Number.isNaN(date.getTime())) return "未知";

  const today = new Date();
  const yesterday = new Date(today);
  yesterday.setDate(yesterday.getDate() - 1);

  if (date.toDateString() === today.toDateString()) {
    return `今天 ${date.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}`;
  }

  if (date.toDateString() === yesterday.toDateString()) return "昨天";

  return date.toLocaleDateString("zh-CN");
};

const formatFee = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
};

const setRemoving = (favoriteId, active) => {
  if (active) {
    if (!removingIds.value.includes(favoriteId)) {
      removingIds.value = [...removingIds.value, favoriteId];
    }
    return;
  }
  removingIds.value = removingIds.value.filter((id) => id !== favoriteId);
};

const removeFavorite = async (favoriteId, postId) => {
  if (removingIds.value.includes(favoriteId)) return;

  triggerHaptic("tap");
  setRemoving(favoriteId, true);
  try {
    await deleteFavorite(favoriteId);
    if (postId) {
      session.removeFavoritePostId(postId);
    }
    favorites.value = favorites.value.filter((item) => item.id !== favoriteId);
    triggerHaptic("success");
    uni.showToast({ title: "已取消收藏", icon: "success" });
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: "取消收藏失败", icon: "none" });
  } finally {
    setRemoving(favoriteId, false);
  }
};

const goToSearch = () => {
  triggerHaptic("tap");
  uni.switchTab({ url: "/pages/search/index" });
};
</script>

<style scoped>
.favorites-page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background:
    radial-gradient(circle at top, rgba(var(--brand-primary-rgb), 0.12), transparent 34%),
    linear-gradient(180deg, var(--brand-surface) 0%, #ffffff 42%);
}

.state-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 18rpx;
  padding: 60rpx 32rpx;
  border-radius: 28rpx;
  background: linear-gradient(180deg, #ffffff 0%, var(--brand-surface-soft) 100%);
  box-shadow: 0 20rpx 48rpx rgba(126, 105, 171, 0.14);
  text-align: center;
}

.state-title {
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.state-subtitle {
  font-size: 24rpx;
  line-height: 1.6;
  color: #7c6f98;
}

.favorites-list {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.favorite-item {
  padding: 28rpx;
  border-radius: 28rpx;
  background: linear-gradient(180deg, #ffffff 0%, #fcfaff 100%);
  box-shadow: 0 18rpx 42rpx rgba(126, 105, 171, 0.12);
}

.item-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16rpx;
}

.post-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.post-author {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  color: #7c6f98;
}

.post-type {
  padding: 10rpx 16rpx;
  border-radius: 999rpx;
  font-size: 22rpx;
  color: var(--brand-primary-deep);
  background: rgba(var(--brand-primary-rgb), 0.1);
}

.post-content {
  display: block;
  margin-top: 18rpx;
  font-size: 26rpx;
  line-height: 1.6;
  color: #5b5570;
}

.meta-list {
  display: flex;
  flex-direction: column;
  gap: 8rpx;
  margin-top: 18rpx;
}

.meta-item {
  font-size: 24rpx;
  color: #8a7ca5;
}

.primary-btn,
.danger-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 24rpx;
  padding: 20rpx 24rpx;
  border-radius: 18rpx;
  font-size: 28rpx;
}

.primary-btn {
  background: linear-gradient(135deg, var(--brand-primary) 0%, var(--brand-primary-deep) 100%);
  color: #fff;
  box-shadow: 0 14rpx 32rpx rgba(126, 105, 171, 0.2);
}

.danger-btn {
  background: rgba(var(--brand-primary-rgb), 0.1);
  color: var(--brand-primary-deep);
}

.skeleton-line,
.skeleton-btn {
  border-radius: 18rpx;
}

.title-line {
  width: 56%;
  height: 42rpx;
}

.subtitle-line {
  width: 34%;
  height: 28rpx;
  margin-top: 18rpx;
}

.content-line {
  height: 30rpx;
  margin-top: 18rpx;
}

.content-line.short {
  width: 72%;
}

.skeleton-btn {
  width: 36%;
  height: 80rpx;
  margin-top: 24rpx;
}
</style>
