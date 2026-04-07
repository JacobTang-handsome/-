<template>
  <view class="page safe-bottom">
    <view class="header">
      <view>
        <text class="header-title">首页动态</text>
        <text class="header-subtitle">发现身边优质家教与最新学习需求</text>
      </view>
      <view class="header-actions">
        <button class="primary-chip" @click="onPublish">发布</button>
        <button class="secondary-chip" @click="goToMatches">订单</button>
      </view>
    </view>

    <view v-if="loading" class="state-box">
      <text class="state-title">正在加载动态...</text>
    </view>

    <view v-else-if="posts.length === 0" class="state-box">
      <text class="state-title">还没有可展示的动态</text>
      <text class="state-subtitle">{{ loadError || '等第一条家教需求发布后，这里会展示最新内容。' }}</text>
    </view>

    <view v-else class="posts-container">
      <view v-for="post in posts" :key="post.id" class="post-card">
        <view class="post-head">
          <view class="avatar">{{ (post.author_name || '教').slice(0, 1) }}</view>
          <view class="post-user">
            <text class="username">{{ post.author_name || '匿名用户' }}</text>
            <text class="time">{{ formatDate(post.created_at) }}</text>
          </view>
          <text class="score-chip">曝光 {{ formatScore(post.author_exposure_score) }}</text>
        </view>

        <view class="type-row">
          <text class="type-chip">{{ post.post_type_display || post.post_type || '帖子' }}</text>
          <text class="fee-text">信息费 ¥{{ formatFee(post.unlock_fee) }}</text>
        </view>

        <text class="title">{{ post.subject || '未命名帖子' }}</text>
        <text class="content">{{ post.content || '暂无内容' }}</text>

        <view class="action-bar">
          <button class="link-btn primary" @click="hirePost(post)">我想招聘</button>
          <button class="link-btn" :class="{ active: isFavorited(post.id) }" @click="toggleFavorite(post.id)">
            {{ isFavorited(post.id) ? '已收藏' : '收藏' }}
          </button>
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
const loading = ref(true);
const loadError = ref('');
const posts = ref([]);
const favoriteIds = computed(() => session.state.favoritePostIds);

onMounted(async () => {
  await Promise.allSettled([session.loadFavoritePostIds(), loadPosts()]);
});

const loadPosts = async () => {
  loading.value = true;
  loadError.value = '';
  try {
    const result = await listPosts();
    posts.value = Array.isArray(result) ? result : result.results || [];
  } catch (error) {
    posts.value = [];
    loadError.value = '动态加载失败，请检查后端服务是否已启动。';
  } finally {
    loading.value = false;
  }
};

const formatDate = (value) => {
  if (!value) return '未知时间';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return '未知时间';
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
    uni.showToast({ title: '收藏失败', icon: 'none' });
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
    uni.showToast({ title: '申请失败，请稍后再试', icon: 'none' });
  }
};

const onPublish = () => {
  uni.navigateTo({ url: '/pages/profile/posts-edit' });
};

const goToMatches = () => {
  uni.navigateTo({ url: '/pages/profile/matches' });
};
</script>

<style scoped>
.page { min-height: 100vh; box-sizing: border-box; background: linear-gradient(180deg, #ede9fe 0%, #faf5ff 100%); }
.header { display: flex; align-items: center; justify-content: space-between; padding: 24rpx 32rpx; background: linear-gradient(135deg, #8b5cf6, #5b21b6); }
.header-title { display: block; font-size: 34rpx; font-weight: 700; color: #ffffff; }
.header-subtitle { display: block; margin-top: 8rpx; font-size: 22rpx; color: rgba(255,255,255,.85); }
.header-actions { display: flex; gap: 16rpx; }
.primary-chip, .secondary-chip { padding: 14rpx 24rpx; border-radius: 9999rpx; font-size: 24rpx; }
.primary-chip { background: #ffffff; color: #6d28d9; }
.secondary-chip { background: rgba(255,255,255,.16); color: #ffffff; border: 1rpx solid rgba(255,255,255,.24); }
.state-box { margin: 24rpx 32rpx 0; padding: 44rpx 32rpx; border-radius: 28rpx; background: #ffffff; text-align: center; }
.state-title { display: block; font-size: 30rpx; font-weight: 600; color: #2e1065; }
.state-subtitle { display: block; margin-top: 10rpx; font-size: 24rpx; line-height: 1.6; color: #6b7280; }
.posts-container { padding: 24rpx 32rpx 32rpx; }
.post-card { margin-bottom: 24rpx; overflow: hidden; border-radius: 28rpx; background: #ffffff; padding: 28rpx; box-shadow: 0 10rpx 28rpx rgba(91, 33, 182, 0.08); }
.post-head { display: flex; align-items: center; gap: 16rpx; }
.avatar { width: 88rpx; height: 88rpx; border-radius: 9999rpx; background: #ede9fe; color: #6d28d9; font-size: 30rpx; font-weight: 700; display: flex; align-items: center; justify-content: center; }
.post-user { flex: 1; display: flex; flex-direction: column; gap: 6rpx; }
.username { display: block; font-size: 28rpx; font-weight: 600; color: #2e1065; }
.time { display: block; font-size: 22rpx; color: #9ca3af; }
.score-chip { padding: 8rpx 16rpx; border-radius: 9999rpx; background: #f5f3ff; color: #7c3aed; font-size: 22rpx; }
.type-row { display: flex; align-items: center; justify-content: space-between; margin-top: 18rpx; }
.type-chip { padding: 8rpx 16rpx; border-radius: 9999rpx; background: #ede9fe; color: #6d28d9; font-size: 22rpx; }
.fee-text { font-size: 24rpx; color: #6b7280; }
.title { display: block; margin-top: 18rpx; font-size: 30rpx; font-weight: 700; color: #2e1065; }
.content { display: block; margin-top: 14rpx; font-size: 27rpx; line-height: 1.7; color: #374151; }
.action-bar { display: flex; gap: 12rpx; margin-top: 22rpx; padding-top: 20rpx; border-top: 1rpx solid #f3e8ff; }
.link-btn { flex: 1; display: flex; align-items: center; justify-content: center; padding: 18rpx; border-radius: 18rpx; background: #f5f3ff; color: #7c3aed; font-size: 24rpx; }
.link-btn.primary { background: #7c3aed; color: #ffffff; }
.link-btn.active { background: #ede9fe; color: #6d28d9; }
</style>
