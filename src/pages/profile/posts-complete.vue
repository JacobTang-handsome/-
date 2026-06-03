<template>
  <view class="posts-page">
    <view v-if="loading" class="loading-spinner">
      <text>加载中...</text>
    </view>

    <view v-else-if="posts.length === 0" class="empty-state">
      <text class="empty-title">你还没有发布过帖子</text>
      <text class="empty-tip">去首页发布一条新的家教动态吧</text>
      <button class="create-btn" @click="navigateToCreate">去发布</button>
    </view>

    <view v-else class="posts-list">
      <view v-for="post in posts" :key="post.id" class="post-item">
        <view class="post-header">
          <view class="post-meta">
            <text class="post-title">{{ post.subject }}</text>
            <view class="type-badge" :class="`type-${post.post_type}`">
              {{ post.post_type_display }}
            </view>
          </view>
          <text class="post-status" :class="`status-${post.is_active ? 'active' : 'inactive'}`">
            {{ post.is_active ? '已上架' : '已下架' }}
          </text>
        </view>

        <text class="post-content">{{ post.content }}</text>

        <view class="post-info">
          <text class="info-item">课时费：{{ Number(post.unlock_fee || 0).toFixed(2) }} 元</text>
          <text class="info-item">发布时间：{{ formatDate(post.created_at) }}</text>
        </view>

        <view class="post-actions">
          <button class="action-btn edit-btn" @click="editPost(post.id)">编辑</button>
          <button class="action-btn toggle-btn" @click="togglePostStatus(post.id, post.is_active)">
            {{ post.is_active ? '下架' : '上架' }}
          </button>
          <button class="action-btn delete-btn" @click="deletePost(post.id)">删除</button>
        </view>
      </view>
    </view>

    <button v-if="posts.length > 0" class="fab-btn" @click="navigateToCreate">+</button>
  </view>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { deactivatePost, listMyPosts, togglePostActive } from '@/api/posts'

const posts = ref([])
const loading = ref(true)

onMounted(async () => {
  await loadPosts()
})

const loadPosts = async () => {
  loading.value = true
  try {
    const res = await listMyPosts()
    posts.value = Array.isArray(res) ? res : res.results || []
  } catch (err) {
    console.error('加载帖子失败:', err)
    uni.showToast({ title: '加载失败', icon: 'none' })
  } finally {
    loading.value = false
  }
}

const formatDate = (dateStr) => {
  const date = new Date(dateStr)
  const today = new Date()
  const yesterday = new Date(today)
  yesterday.setDate(yesterday.getDate() - 1)

  if (date.toDateString() === today.toDateString()) {
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  }

  if (date.toDateString() === yesterday.toDateString()) {
    return '昨天'
  }

  return date.toLocaleDateString('zh-CN')
}

const navigateToCreate = () => {
  uni.navigateTo({ url: '/pages/index/index' })
}

const editPost = (postId) => {
      uni.navigateTo({ url: `/packageProfile/posts-edit?id=${postId}` })
}

const togglePostStatus = async (postId, isActive) => {
  try {
    await togglePostActive(postId)
    uni.showToast({
      title: isActive ? '已下架' : '已上架',
      icon: 'success',
    })
    await loadPosts()
  } catch (err) {
    console.error('更新帖子状态失败:', err)
    uni.showToast({ title: '操作失败', icon: 'none' })
  }
}

const deletePost = (postId) => {
  uni.showModal({
    title: '确认删除',
    content: '删除后无法恢复，确定要删除这条帖子吗？',
    success: async (res) => {
      if (!res.confirm) {
        return
      }

      try {
        await deactivatePost(postId)
        uni.showToast({ title: '删除成功', icon: 'success' })
        await loadPosts()
      } catch (err) {
        console.error('删除帖子失败:', err)
        uni.showToast({ title: '删除失败', icon: 'none' })
      }
    },
  })
}
</script>

<style scoped>
.posts-page {
  min-height: 100vh;
  padding: 24rpx;
  padding-bottom: 120rpx;
  background: #faf7ff;
}

.loading-spinner,
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 420rpx;
  color: #6d5bb3;
}

.empty-title {
  font-size: 34rpx;
  font-weight: 700;
  color: #3f2a78;
}

.empty-tip {
  margin-top: 12rpx;
  margin-bottom: 28rpx;
  font-size: 26rpx;
  color: #7f73ad;
}

.create-btn,
.fab-btn {
  background: linear-gradient(135deg, #8f6bff, #6a48f3);
  color: #fff;
  border: none;
}

.create-btn {
  padding: 0 36rpx;
  border-radius: 999rpx;
  font-size: 28rpx;
}

.posts-list {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.post-item {
  background: #fff;
  border: 1rpx solid #eee6ff;
  border-radius: 24rpx;
  padding: 24rpx;
  box-shadow: 0 12rpx 30rpx rgba(111, 76, 255, 0.08);
}

.post-header {
  display: flex;
  justify-content: space-between;
  gap: 16rpx;
  margin-bottom: 16rpx;
}

.post-meta {
  display: flex;
  flex: 1;
  align-items: center;
  gap: 12rpx;
}

.post-title {
  font-size: 32rpx;
  font-weight: 700;
  color: #2f1e67;
}

.type-badge,
.post-status {
  padding: 6rpx 16rpx;
  border-radius: 999rpx;
  font-size: 22rpx;
}

.type-parent {
  background: #f1eaff;
  color: #6d48db;
}

.type-student {
  background: #efe6ff;
  color: #7c4dff;
}

.status-active {
  background: #efe6ff;
  color: #6a48f3;
}

.status-inactive {
  background: #f4f1ff;
  color: #9c8ad6;
}

.post-content {
  display: block;
  margin-bottom: 16rpx;
  font-size: 28rpx;
  line-height: 1.6;
  color: #5c4f86;
}

.post-info {
  display: flex;
  flex-direction: column;
  gap: 8rpx;
  margin-bottom: 20rpx;
}

.info-item {
  font-size: 24rpx;
  color: #8579ae;
}

.post-actions {
  display: flex;
  gap: 12rpx;
}

.action-btn {
  flex: 1;
  border-radius: 999rpx;
  font-size: 24rpx;
  background: #fff;
}

.edit-btn {
  border: 1rpx solid #7c4dff;
  color: #7c4dff;
}

.toggle-btn {
  border: 1rpx solid #9b7fff;
  color: #9b7fff;
}

.delete-btn {
  border: 1rpx solid #d4588f;
  color: #d4588f;
}

.fab-btn {
  position: fixed;
  right: 32rpx;
  bottom: 32rpx;
  width: 96rpx;
  height: 96rpx;
  border-radius: 50%;
  font-size: 56rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 20rpx 40rpx rgba(111, 76, 255, 0.25);
}
</style>
