<template>
  <view class="page p-4">
    <view class="card mb-4">
      <text class="title mb-3 block">发布新帖子</text>
      <input class="input mb-2" v-model="form.subject" placeholder="科目，如：高中数学" />
      <textarea class="input mb-2" v-model="form.content" placeholder="帖子内容" />
      <view class="mb-2 flex gap-2">
        <button class="chip" :class="form.post_type === 'parent' ? 'chip-active' : ''" @click="form.post_type = 'parent'">家长找家教</button>
        <button class="chip" :class="form.post_type === 'student' ? 'chip-active' : ''" @click="form.post_type = 'student'">大学生找兼职</button>
      </view>
      <input class="input mb-3" v-model="form.unlock_fee" placeholder="解锁费，例如 5.00" />
      <button class="primary-btn" @click="create">发布</button>
    </view>

    <view class="card">
      <text class="title mb-3 block">我的帖子</text>
      <view v-if="rows.length === 0" class="empty">暂无帖子</view>
      <view v-for="item in rows" :key="item.id" class="row">
        <text class="subject">{{ item.subject }}</text>
        <text class="meta">{{ item.post_type === 'parent' ? '家长找家教' : '大学生找兼职' }} · ¥{{ item.unlock_fee }}</text>
        <text class="content">{{ item.content }}</text>
        <view class="mt-2">
          <button class="danger-btn" @click="deactivate(item.id)">下架</button>
        </view>
      </view>
    </view>
  </view>
</template>

<script>
import { createJobPost, deactivatePost, listMyPosts } from '../../api/tutors';

export default {
  data() {
    return {
      rows: [],
      form: {
        post_type: 'parent',
        subject: '',
        content: '',
        unlock_fee: '5.00',
      },
    };
  },
  onShow() {
    this.load();
  },
  methods: {
    async load() {
      try {
        const res = await listMyPosts();
        this.rows = Array.isArray(res) ? res : res.results || [];
      } catch (e) {
        uni.showToast({ title: '加载失败', icon: 'none' });
      }
    },
    async create() {
      if (!this.form.subject || !this.form.content) {
        uni.showToast({ title: '请填写完整', icon: 'none' });
        return;
      }
      try {
        await createJobPost(this.form);
        uni.showToast({ title: '发布成功', icon: 'success' });
        this.form.subject = '';
        this.form.content = '';
        this.load();
      } catch (e) {
        uni.showToast({ title: '发布失败', icon: 'none' });
      }
    },
    async deactivate(id) {
      try {
        await deactivatePost(id);
        uni.showToast({ title: '已下架', icon: 'success' });
        this.load();
      } catch (e) {
        uni.showToast({ title: '下架失败', icon: 'none' });
      }
    },
  },
};
</script>

<style scoped>
.page { min-height: 100vh; background: #f1f5f9; }
.card { background: #fff; border-radius: 20rpx; padding: 24rpx; }
.title { font-size: 32rpx; font-weight: 600; color: #0f172a; }
.input { width: 100%; box-sizing: border-box; border: 2rpx solid #e2e8f0; border-radius: 16rpx; padding: 16rpx; background: #fff; }
.chip { padding: 10rpx 20rpx; border-radius: 9999rpx; background: #f1f5f9; color: #475569; font-size: 24rpx; }
.chip-active { background: #4f46e5; color: #fff; }
.primary-btn { background: #4f46e5; color: #fff; border-radius: 16rpx; padding: 16rpx 0; font-size: 28rpx; }
.row { border-top: 2rpx solid #f1f5f9; padding: 20rpx 0; }
.subject { display:block; font-weight: 600; color:#0f172a; }
.meta { display:block; color:#64748b; font-size: 24rpx; margin-top: 6rpx; }
.content { display:block; color:#334155; margin-top: 8rpx; }
.danger-btn { background:#fee2e2; color:#b91c1c; border-radius: 12rpx; padding: 8rpx 16rpx; font-size:24rpx; }
.empty { color:#94a3b8; padding: 24rpx 0; }
</style>

