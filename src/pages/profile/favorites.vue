<template>
  <view class="favorites-page">
    <view v-if="loading" class="state-box">
      <text class="state-title">正在加载收藏...</text>
    </view>

    <view v-else-if="favorites.length === 0" class="state-box">
      <text class="state-title">你还没有收藏任何帖子</text>
      <text class="state-subtitle">去搜索页看看，找到合适内容后就能统一同步到这里。</text>
      <button class="primary-btn" @click="goToSearch">去搜索</button>
    </view>

    <view v-else class="favorites-list">
      <view v-for="favorite in favorites" :key="favorite.id" class="favorite-item">
        <view class="item-head">
          <view>
            <text class="post-title">{{ favorite.post_detail?.subject || favorite.post_subject || '未命名帖子' }}</text>
            <text class="post-author">{{ favorite.post_detail?.author_name || '匿名用户' }}</text>
          </view>
          <text class="post-type">{{ favorite.post_detail?.post_type_display || favorite.post_detail?.post_type || favorite.post_type || '帖子' }}</text>
        </view>

        <text class="post-content">{{ favorite.post_detail?.content || '暂无内容' }}</text>

        <view class="meta-list">
          <text class="meta-item">解锁费：¥{{ formatFee(favorite.post_detail?.unlock_fee || favorite.post_unlock_fee) }}</text>
          <text class="meta-item">收藏时间：{{ formatDate(favorite.created_at || favorite.post_detail?.created_at) }}</text>
        </view>

        <button class="danger-btn" @click="removeFavorite(favorite.id, favorite.post)">取消收藏</button>
      </view>
    </view>
  </view>
</template>

<script setup>
import { onMounted, ref } from 'vue';

import { deleteFavorite, listFavorites } from '@/api/interactions';
import { useSessionStore } from '@/store/session';

const session = useSessionStore();
const favorites = ref([]);
const loading = ref(true);

onMounted(async () => {
  await Promise.all([session.loadFavoritePostIds(), loadFavorites()]);
});

const loadFavorites = async () => {
  loading.value = true;
  try {
    const result = await listFavorites();
    favorites.value = Array.isArray(result) ? result : result.results || [];
  } catch (error) {
    console.error('load favorites failed', error);
    favorites.value = [];
    uni.showToast({ title: '加载收藏失败', icon: 'none' });
  } finally {
    loading.value = false;
  }
};

const formatDate = (dateStr) => {
  if (!dateStr) return '未知';

  const date = new Date(dateStr);
  if (Number.isNaN(date.getTime())) return '未知';

  const today = new Date();
  const yesterday = new Date(today);
  yesterday.setDate(yesterday.getDate() - 1);

  if (date.toDateString() === today.toDateString()) {
    return `今天 ${date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}`;
  }

  if (date.toDateString() === yesterday.toDateString()) return '昨天';

  return date.toLocaleDateString('zh-CN');
};

const formatFee = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : '0.00';
};

const removeFavorite = async (favoriteId, postId) => {
  try {
    await deleteFavorite(favoriteId);
    if (postId) {
      session.removeFavoritePostId(postId);
    }
    favorites.value = favorites.value.filter((item) => item.id !== favoriteId);
    uni.showToast({ title: '已取消收藏', icon: 'success' });
  } catch (error) {
    console.error('remove favorite failed', error);
    uni.showToast({ title: '取消收藏失败', icon: 'none' });
  }
};

const goToSearch = () => {
  uni.switchTab({ url: '/pages/search/index' });
};
</script>

<style scoped>
.favorites-page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background: #f5f7fb;
}

.state-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 18rpx;
  padding: 60rpx 32rpx;
  border-radius: 24rpx;
  background: #fff;
  text-align: center;
}

.state-title {
  font-size: 30rpx;
  font-weight: 600;
  color: #0f172a;
}

.state-subtitle {
  font-size: 24rpx;
  line-height: 1.6;
  color: #64748b;
}

.favorites-list {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.favorite-item {
  padding: 28rpx;
  border-radius: 24rpx;
  background: #fff;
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
  font-weight: 600;
  color: #0f172a;
}

.post-author {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  color: #64748b;
}

.post-type {
  font-size: 22rpx;
  color: #2563eb;
}

.post-content {
  display: block;
  margin-top: 18rpx;
  font-size: 26rpx;
  line-height: 1.6;
  color: #334155;
}

.meta-list {
  display: flex;
  flex-direction: column;
  gap: 8rpx;
  margin-top: 18rpx;
}

.meta-item {
  font-size: 24rpx;
  color: #64748b;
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
  background: #2563eb;
  color: #fff;
}

.danger-btn {
  background: #fff1f2;
  color: #dc2626;
}
</style>
