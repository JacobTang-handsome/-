<template>
  <view class="posts-page">
    <view v-if="loading" class="loading-spinner">
      <text>鍔犺浇涓?..</text>
    </view>

    <view v-else-if="posts.length === 0" class="empty-state">
      <text class="empty-title">杩樻病鏈夊彂甯冭繃甯栧瓙</text>
      <text class="empty-tip">鍙戝竷涓€鏉″笘瀛愶紝寮€濮嬭禋鍙栨敹鍏ュ惂锛?/text>
      <button class="create-btn" @click="navigateToCreate">鍙戝竷鏂板笘瀛?/button>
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
            {{ post.is_active ? '宸蹭笂鏋? : '宸蹭笅鏋? }}
          </text>
        </view>

        <text class="post-content">{{ post.content }}</text>

        <view class="post-info">
          <text class="info-item">
            <text class="icon">馃挵</text>
            <text>瑙ｉ攣璐癸細楼{{ parseFloat(post.unlock_fee).toFixed(2) }}</text>
          </text>
          <text class="info-item">
            <text class="icon">馃搮</text>
            <text>{{ formatDate(post.created_at) }}</text>
          </text>
        </view>

        <view class="post-actions">
          <button class="action-btn edit-btn" @click="editPost(post.id)">缂栬緫</button>
          <button class="action-btn toggle-btn" @click="togglePostStatus(post.id, post.is_active)">
            {{ post.is_active ? '涓嬫灦' : '涓婃灦' }}
          </button>
          <button class="action-btn delete-btn" @click="deletePost(post.id)">鍒犻櫎</button>
        </view>
      </view>
    </view>

    <button v-if="posts.length > 0" class="fab-btn" @click="navigateToCreate">+</button>
  </view>
</template>

<script setup>
import { ref, onMounted } from 'vue'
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
    console.error('鍔犺浇甯栧瓙澶辫触:', err)
    uni.showToast({ title: '鍔犺浇澶辫触', icon: 'error' })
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
  } else if (date.toDateString() === yesterday.toDateString()) {
    return '鏄ㄥぉ'
  } else {
    return date.toLocaleDateString('zh-CN')
  }
}

const navigateToCreate = () => {
  uni.navigateTo({ url: '/pages/index/index' })
}

const editPost = (postId) => {
  uni.navigateTo({ url: `/pages/profile/posts-edit?id=${postId}` })
}

const togglePostStatus = async (postId, isActive) => {
  try {
    await togglePostActive(postId)
    uni.showToast({
      title: isActive ? '宸蹭笅鏋? : '宸蹭笂鏋?,
      icon: 'success'
    })
    await loadPosts()
  } catch (err) {
    console.error('鍒囨崲鐘舵€佸け璐?', err)
    uni.showToast({ title: '鎿嶄綔澶辫触', icon: 'error' })
  }
}

const deletePost = (postId) => {
  uni.showModal({
    title: '鍒犻櫎纭',
    content: '纭畾瑕佸垹闄よ繖鏉″笘瀛愬悧锛熷垹闄ゅ悗鏃犳硶鎭㈠銆?,
    success: async (res) => {
      if (res.confirm) {
        try {
          await deactivatePost(postId)
          uni.showToast({ title: '鍒犻櫎鎴愬姛', icon: 'success' })
          await loadPosts()
        } catch (err) {
          console.error('鍒犻櫎澶辫触:', err)
          uni.showToast({ title: '鍒犻櫎澶辫触', icon: 'error' })
        }
      }
    }
  })
}
</script>

<style scoped>
.posts-page {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  background-color: #f5f5f5;
  padding-bottom: 60px;
}

.loading-spinner {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 200px;
  font-size: 14px;
  color: #999;
}

.empty-state {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  flex: 1;
  text-align: center;
  padding: 50px 20px;
}

.empty-title {
  font-size: 18px;
  font-weight: bold;
  color: #333;
  margin-bottom: 8px;
}

.empty-tip {
  font-size: 14px;
  color: #999;
  margin-bottom: 20px;
}

.create-btn {
  background-color: #007aff;
  color: white;
  padding: 10px 30px;
  border-radius: 6px;
  font-size: 14px;
  border: none;
}

.posts-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 12px;
}

.post-item {
  background-color: white;
  border-radius: 8px;
  padding: 12px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.08);
}

.post-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 8px;
}

.post-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.post-title {
  font-size: 16px;
  font-weight: bold;
  color: #333;
}

.type-badge {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 12px;
  white-space: nowrap;
}

.type-parent {
  background-color: #e3f2fd;
  color: #1976d2;
}

.type-student {
  background-color: #f3e5f5;
  color: #7b1fa2;
}

.post-status {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 4px;
}

.status-active {
  background-color: #e8f5e9;
  color: #2e7d32;
}

.status-inactive {
  background-color: #ffebee;
  color: #c62828;
}

.post-content {
  font-size: 14px;
  color: #666;
  line-height: 1.5;
  margin-bottom: 8px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.post-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 12px;
  font-size: 13px;
  color: #999;
}

.info-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.icon {
  font-size: 14px;
}

.post-actions {
  display: flex;
  gap: 8px;
}

.action-btn {
  flex: 1;
  padding: 8px 12px;
  font-size: 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
  background-color: white;
}

.edit-btn {
  color: #007aff;
  border-color: #007aff;
}

.toggle-btn {
  color: #ff9500;
  border-color: #ff9500;
}

.delete-btn {
  color: #f4333c;
  border-color: #f4333c;
}

.fab-btn {
  position: fixed;
  bottom: 20px;
  right: 20px;
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background-color: #007aff;
  color: white;
  font-size: 28px;
  border: none;
  box-shadow: 0 4px 12px rgba(0, 122, 255, 0.3);
  display: flex;
  justify-content: center;
  align-items: center;
}
</style>
