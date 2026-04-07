<template>
  <view class="page p-4">
    <view class="card">
      <text class="title mb-3 block">我的消息</text>
      <view v-if="rows.length === 0" class="empty">暂无消息</view>
      <view v-for="item in rows" :key="item.id" class="row" @click="read(item)">
        <text class="subject">{{ item.title || '系统通知' }}</text>
        <text class="content">{{ item.content }}</text>
        <text class="meta">{{ item.is_read ? '已读' : '未读' }} · {{ item.created_at }}</text>
      </view>
    </view>
  </view>
</template>

<script>
import { listMessages, markMessageRead } from '../../api/tutors';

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
        const res = await listMessages();
        this.rows = Array.isArray(res) ? res : res.results || [];
      } catch (e) {
        uni.showToast({ title: '加载失败', icon: 'none' });
      }
    },
    async read(item) {
      if (item.is_read) return;
      try {
        await markMessageRead(item.id);
        item.is_read = true;
      } catch (e) {
        uni.showToast({ title: '标记失败', icon: 'none' });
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
.content { display:block; color:#334155; margin-top: 8rpx; }
.meta { display:block; color:#64748b; font-size: 24rpx; margin-top: 8rpx; }
.empty { color:#94a3b8; padding: 24rpx 0; }
</style>

