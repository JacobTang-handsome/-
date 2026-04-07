<template>
  <view class="page p-4">
    <view class="card">
      <text class="title mb-3 block">我的收藏</text>
      <view v-if="rows.length === 0" class="empty">暂无收藏</view>
      <view v-for="item in rows" :key="item.id" class="row">
        <text class="subject">{{ item.post_subject || `帖子 #${item.post}` }}</text>
        <text class="meta">{{ item.post_type === 'parent' ? '家长找家教' : '大学生找兼职' }} · ¥{{ item.post_unlock_fee }}</text>
        <button class="danger-btn mt-2" @click="remove(item.id)">取消收藏</button>
      </view>
    </view>
  </view>
</template>

<script>
import { deleteFavorite, listFavorites } from '../../api/tutors';

export default {
  data() {
    return { rows: [] };
  },
  onShow() {
    this.load();
  },
  methods: {
    async load() {
      try {
        const res = await listFavorites();
        this.rows = Array.isArray(res) ? res : res.results || [];
      } catch (e) {
        uni.showToast({ title: '加载失败', icon: 'none' });
      }
    },
    async remove(id) {
      try {
        await deleteFavorite(id);
        uni.showToast({ title: '已取消', icon: 'success' });
        this.load();
      } catch (e) {
        uni.showToast({ title: '操作失败', icon: 'none' });
      }
    },
  },
};
</script>

<style scoped>
.page { min-height: 100vh; background: #f1f5f9; }
.card { background: #fff; border-radius: 20rpx; padding: 24rpx; }
.title { font-size: 32rpx; font-weight: 600; color: #0f172a; }
.row { border-top: 2rpx solid #f1f5f9; padding: 20rpx 0; }
.subject { display:block; font-weight: 600; color:#0f172a; }
.meta { display:block; color:#64748b; font-size: 24rpx; margin-top: 6rpx; }
.danger-btn { background:#fee2e2; color:#b91c1c; border-radius: 12rpx; padding: 8rpx 16rpx; font-size:24rpx; }
.empty { color:#94a3b8; padding: 24rpx 0; }
</style>

