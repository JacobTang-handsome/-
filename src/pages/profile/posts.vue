<template>
  <view class="posts-page">
    <view class="top-actions">
      <button class="primary-btn" @click="navigateToCreate">发布新帖子</button>
      <button class="ghost-btn" @click="goToMatches">查看合作进度</button>
    </view>

    <view v-if="loading" class="state-box">
      <text class="state-title">正在加载帖子...</text>
    </view>

    <view v-else-if="posts.length === 0" class="state-box">
      <text class="state-title">还没有发布的帖子</text>
      <text class="state-subtitle">{{ loadError || '你可以从这里创建第一条帖子。' }}</text>
      <button class="primary-btn" @click="navigateToCreate">去发布</button>
    </view>

    <view v-else class="posts-list">
      <view v-for="post in posts" :key="post.id" class="post-item">
        <view class="item-head">
          <view>
            <text class="post-title">{{ post.subject || '未命名帖子' }}</text>
            <text class="post-type">{{ post.post_type_display || post.post_type || '帖子' }}</text>
          </view>
          <text class="post-status" :class="{ inactive: !post.is_active }">
            {{ post.is_active ? '进行中' : '已停用' }}
          </text>
        </view>

        <text class="post-content">{{ post.content || '暂无内容' }}</text>

        <view class="meta-list">
          <text class="meta-item">曝光分：{{ formatScore(post.author_exposure_score) }}</text>
          <text class="meta-item">课时价 / 信息费：¥{{ formatFee(post.unlock_fee) }}</text>
          <text class="meta-item">发布时间：{{ formatDate(post.created_at) }}</text>
        </view>

        <view class="action-row">
          <button class="ghost-btn small" @click="editPost(post.id)">编辑</button>
          <button class="warn-btn small" @click="togglePostStatus(post.id, post.is_active)">
            {{ post.is_active ? '停用' : '启用' }}
          </button>
          <button class="danger-btn small" @click="deletePost(post.id)">删除</button>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { onMounted, ref } from 'vue';

import { deactivatePost, listMyPosts, togglePostActive } from '@/api/posts';

const posts = ref([]);
const loading = ref(true);
const loadError = ref('');

onMounted(async () => {
  await loadPosts();
});

const loadPosts = async () => {
  loading.value = true;
  loadError.value = '';
  try {
    const result = await listMyPosts();
    posts.value = Array.isArray(result) ? result : result.results || [];
  } catch (error) {
    posts.value = [];
    loadError.value = '无法连接后端，请先启动 Django 服务。';
  } finally {
    loading.value = false;
  }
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

const navigateToCreate = () => {
  uni.navigateTo({ url: '/pages/profile/posts-edit' });
};

const goToMatches = () => {
  uni.navigateTo({ url: '/pages/profile/matches' });
};

const editPost = (postId) => {
  uni.navigateTo({ url: `/pages/profile/posts-edit?id=${postId}` });
};

const togglePostStatus = async (postId, isActive) => {
  try {
    await togglePostActive(postId);
    uni.showToast({ title: isActive ? '已停用' : '已启用', icon: 'success' });
    await loadPosts();
  } catch (error) {
    uni.showToast({ title: '操作失败', icon: 'none' });
  }
};

const deletePost = (postId) => {
  uni.showModal({
    title: '删除帖子',
    content: '确认删除这条帖子吗？',
    success: async (res) => {
      if (!res.confirm) return;
      try {
        await deactivatePost(postId);
        uni.showToast({ title: '删除成功', icon: 'success' });
        await loadPosts();
      } catch (error) {
        uni.showToast({ title: '删除失败', icon: 'none' });
      }
    },
  });
};
</script>

<style scoped>
.posts-page { min-height: 100vh; padding: 24rpx; box-sizing: border-box; background: #ffffff; }
.top-actions { display: flex; gap: 12rpx; margin-bottom: 20rpx; }
.state-box { display: flex; flex-direction: column; align-items: center; gap: 18rpx; padding: 60rpx 32rpx; border-radius: 24rpx; background: #ffffff; box-shadow: 0 8rpx 24rpx rgba(91,33,182,.08); text-align: center; }
.state-title { font-size: 30rpx; font-weight: 600; color: #2e1065; }
.state-subtitle { font-size: 24rpx; line-height: 1.6; color: #6b7280; }
.posts-list { display: flex; flex-direction: column; gap: 20rpx; }
.post-item { padding: 28rpx; border-radius: 24rpx; background: #ffffff; box-shadow: 0 8rpx 24rpx rgba(91,33,182,.06); }
.item-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16rpx; }
.post-title { display: block; font-size: 30rpx; font-weight: 600; color: #2e1065; }
.post-type { display: block; margin-top: 8rpx; font-size: 22rpx; color: #7c3aed; }
.post-status { padding: 8rpx 16rpx; border-radius: 9999rpx; background: #ede9fe; color: #6d28d9; font-size: 22rpx; }
.post-status.inactive { background: #f3e8ff; color: #7e22ce; }
.post-content { display: block; margin-top: 18rpx; font-size: 26rpx; line-height: 1.6; color: #374151; }
.meta-list { display: flex; flex-direction: column; gap: 8rpx; margin-top: 18rpx; }
.meta-item { font-size: 24rpx; color: #6b7280; }
.action-row { display: flex; gap: 12rpx; margin-top: 20rpx; }
.primary-btn, .ghost-btn, .warn-btn, .danger-btn { display: flex; align-items: center; justify-content: center; padding: 18rpx 20rpx; border-radius: 18rpx; font-size: 24rpx; }
.small { flex: 1; }
.primary-btn { background: #7c3aed; color: #fff; }
.ghost-btn { flex: 1; background: #f5f3ff; color: #7c3aed; }
.warn-btn { background: #ede9fe; color: #6d28d9; }
.danger-btn { background: #fff1f2; color: #be123c; }
</style>
