<template>
  <view class="search-page">
    <view class="search-header">
      <view class="search-box">
        <input
          v-model="searchQuery"
          class="search-input"
          placeholder="搜索科目、关键词或需求"
          confirm-type="search"
          @confirm="search"
        />
        <button v-if="searchQuery" class="clear-btn" @click="clearSearch">清空</button>
      </view>
    </view>

    <view class="search-content">
      <view v-if="!queryTrim" class="panel">
        <text class="panel-title">热门搜索</text>
        <text class="panel-subtitle">试试这些常见家教需求</text>
        <view class="tags">
          <button v-for="tag in hotTags" :key="tag" class="tag-btn" @click="selectHotTag(tag)">
            {{ tag }}
          </button>
        </view>
      </view>

      <view v-else-if="!hasSearched" class="panel empty-panel">
        <text class="panel-title">准备搜索“{{ queryTrim }}”</text>
        <text class="panel-subtitle">点击下方按钮开始查询相关帖子</text>
        <button class="primary-btn" @click="search">立即搜索</button>
      </view>

      <view v-else>
        <view class="result-header">
          <text class="result-title">搜索结果</text>
          <text class="result-count">共 {{ searchResults.length }} 条</text>
        </view>

        <view v-if="searchResults.length === 0" class="panel empty-panel">
          <text class="panel-title">没有找到匹配内容</text>
          <text class="panel-subtitle">换个关键词，或者稍后再试试</text>
        </view>

        <view v-else class="results-list">
          <view v-for="post in searchResults" :key="post.id" class="result-item">
            <view class="post-header">
              <view class="post-main">
                <text class="post-title">{{ post.subject || '未命名帖子' }}</text>
                <text class="post-type">{{ post.post_type_display || post.post_type || '帖子' }}</text>
              </view>
              <button class="favorite-btn" :class="{ favorited: isFavorited(post.id) }" @click="toggleFavorite(post.id)">
                {{ isFavorited(post.id) ? '已收藏' : '收藏' }}
              </button>
            </view>

            <text class="post-content">{{ post.content || '暂无内容' }}</text>

            <view class="post-info">
              <text class="info-item">发布者：{{ post.author_name || '匿名用户' }}</text>
              <text class="info-item">曝光分：{{ formatScore(post.author_exposure_score) }}</text>
              <text class="info-item">信息费：¥{{ formatFee(post.unlock_fee) }}</text>
              <text class="info-item">发布时间：{{ formatDate(post.created_at) }}</text>
            </view>

            <view class="action-row">
              <button class="primary-btn compact" @click="hirePost(post)">我想招聘</button>
              <button class="ghost-btn compact" @click="goToMatches">查看撮合订单</button>
            </view>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue';

import { createFavorite, deleteFavorite, listFavorites } from '@/api/interactions';
import { listPosts } from '@/api/posts';
import { createHireIntent } from '@/api/transactions';
import { useSessionStore } from '@/store/session';

const session = useSessionStore();
const searchQuery = ref('');
const hasSearched = ref(false);
const searchResults = ref([]);

const hotTags = ['数学', '英语', '语文', '初中家教', '高中家教', '作业辅导'];

const queryTrim = computed(() => (searchQuery.value || '').trim());
const favoriteIds = computed(() => session.state.favoritePostIds);

onMounted(async () => {
  await session.loadFavoritePostIds();
});

const search = async () => {
  if (!queryTrim.value) return;
  hasSearched.value = true;
  try {
    const result = await listPosts({ search: queryTrim.value });
    searchResults.value = Array.isArray(result) ? result : result.results || [];
  } catch (error) {
    searchResults.value = [];
    uni.showToast({ title: '搜索失败', icon: 'none' });
  }
};

const clearSearch = () => {
  searchQuery.value = '';
  hasSearched.value = false;
  searchResults.value = [];
};

const selectHotTag = (tag) => {
  searchQuery.value = tag;
  search();
};

const formatDate = (dateStr) => {
  if (!dateStr) return '未知';
  const date = new Date(dateStr);
  if (Number.isNaN(date.getTime())) return '未知';
  return date.toLocaleDateString('zh-CN');
};

const formatFee = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : '0.00';
};

const formatScore = (value) => {
  const score = Number(value);
  return Number.isFinite(score) ? score.toFixed(2) : '0.00';
};

const isFavorited = (postId) => favoriteIds.value.includes(postId);

const toggleFavorite = async (postId) => {
  if (!session.state.isAuthenticated) {
    uni.showToast({ title: '请先登录后再收藏', icon: 'none' });
    return;
  }

  try {
    if (isFavorited(postId)) {
      const result = await listFavorites();
      const favorites = Array.isArray(result) ? result : result.results || [];
      const favorite = favorites.find((item) => item.post === postId);
      if (favorite) {
        await deleteFavorite(favorite.id);
      }
      session.removeFavoritePostId(postId);
      uni.showToast({ title: '已取消收藏', icon: 'success' });
      return;
    }

    await createFavorite(postId);
    session.addFavoritePostId(postId);
    uni.showToast({ title: '收藏成功', icon: 'success' });
  } catch (error) {
    uni.showToast({ title: '收藏操作失败', icon: 'none' });
  }
};

const hirePost = async (post) => {
  if (!session.state.isAuthenticated) {
    uni.showToast({ title: '请先登录后再申请', icon: 'none' });
    return;
  }

  try {
    await createHireIntent(post.id);
    uni.showToast({ title: '招聘申请已发出', icon: 'success' });
  } catch (error) {
    uni.showToast({ title: '申请失败，请稍后重试', icon: 'none' });
  }
};

const goToMatches = () => {
  uni.navigateTo({ url: '/pages/profile/matches' });
};
</script>

<style scoped>
.search-page { min-height: 100vh; background: #ffffff; }
.search-header { padding: 24rpx; background: #ffffff; border-bottom: 1rpx solid #f3e8ff; }
.search-box { display: flex; align-items: center; gap: 16rpx; padding: 16rpx 20rpx; border-radius: 18rpx; background: #faf5ff; }
.search-input { flex: 1; min-width: 0; font-size: 28rpx; color: #3b0764; }
.clear-btn { color: #7c3aed; font-size: 24rpx; }
.search-content { padding: 24rpx; }
.panel { padding: 28rpx; border-radius: 24rpx; background: #ffffff; box-shadow: 0 10rpx 28rpx rgba(91, 33, 182, 0.08); }
.empty-panel { text-align: center; }
.panel-title, .result-title { display: block; font-size: 30rpx; font-weight: 600; color: #2e1065; }
.panel-subtitle, .result-count { display: block; margin-top: 10rpx; font-size: 24rpx; color: #6b7280; }
.tags { display: flex; flex-wrap: wrap; gap: 16rpx; margin-top: 24rpx; }
.tag-btn { padding: 12rpx 24rpx; border-radius: 9999rpx; background: #f5f3ff; color: #7c3aed; font-size: 24rpx; }
.primary-btn, .ghost-btn { display: flex; align-items: center; justify-content: center; padding: 20rpx 24rpx; border-radius: 18rpx; font-size: 28rpx; }
.primary-btn { background: #7c3aed; color: #ffffff; }
.ghost-btn { background: #f5f3ff; color: #7c3aed; }
.compact { flex: 1; padding: 18rpx 20rpx; font-size: 24rpx; }
.result-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16rpx; }
.results-list { display: flex; flex-direction: column; gap: 20rpx; }
.result-item { padding: 28rpx; border-radius: 24rpx; background: #ffffff; box-shadow: 0 10rpx 28rpx rgba(91, 33, 182, 0.06); }
.post-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 16rpx; }
.post-main { display: flex; flex-direction: column; gap: 10rpx; }
.post-title { font-size: 30rpx; font-weight: 600; color: #2e1065; }
.post-type { font-size: 22rpx; color: #7c3aed; }
.favorite-btn { min-width: 112rpx; padding: 12rpx 18rpx; border-radius: 9999rpx; background: #f5f3ff; color: #7c3aed; font-size: 24rpx; }
.favorite-btn.favorited { background: #ede9fe; color: #6d28d9; }
.post-content { display: block; margin-top: 18rpx; font-size: 26rpx; line-height: 1.6; color: #374151; }
.post-info { display: flex; flex-direction: column; gap: 8rpx; margin-top: 18rpx; }
.info-item { font-size: 24rpx; color: #6b7280; }
.action-row { display: flex; gap: 12rpx; margin-top: 20rpx; }
</style>
