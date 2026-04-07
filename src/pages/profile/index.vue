<template>
  <view class="page">
    <view class="hero">
      <view class="avatar">{{ userName.slice(0, 1) }}</view>
      <view class="hero-copy">
        <text class="username">{{ userName }}</text>
        <text class="subtitle">{{ isAuthenticated ? '已登录' : '游客模式' }}</text>
      </view>
    </view>

    <view class="card">
      <text class="card-title">资料概览</text>

      <view class="field">
        <text class="label">真实姓名</text>
        <input v-model="editForm.real_name" class="input" placeholder="请输入真实姓名" />
      </view>

      <view class="field">
        <text class="label">所在地</text>
        <input v-model="editForm.location_text" class="input" placeholder="请输入城市或地区" />
      </view>

      <button class="primary-btn" :disabled="saving" @click="saveProfile">
        {{ saving ? '保存中...' : '保存资料' }}
      </button>
    </view>

    <view class="summary-grid">
      <view class="summary-card">
        <text class="summary-value">{{ summary.posts }}</text>
        <text class="summary-label">我的帖子</text>
      </view>
      <view class="summary-card">
        <text class="summary-value">{{ summary.favorites }}</text>
        <text class="summary-label">我的收藏</text>
      </view>
      <view class="summary-card">
        <text class="summary-value">{{ summary.orders }}</text>
        <text class="summary-label">撮合订单</text>
      </view>
      <view class="summary-card">
        <text class="summary-value">{{ resumeStatusLabel }}</text>
        <text class="summary-label">学历认证</text>
      </view>
    </view>

    <view v-if="loadError" class="hint-card">
      <text class="hint-title">后端暂时不可用</text>
      <text class="hint-text">{{ loadError }}</text>
    </view>

    <view class="card menu-card">
      <button v-for="item in menuItems" :key="item.label" class="menu-item" @click="onMenu(item.url)">
        <view>
          <text class="menu-label">{{ item.label }}</text>
          <text class="menu-desc">{{ item.desc }}</text>
        </view>
        <text class="menu-arrow">></text>
      </button>
    </view>

    <button v-if="isAuthenticated" class="danger-btn" @click="logout">退出登录</button>
    <button v-else class="primary-btn" @click="goLogin">去登录</button>
  </view>
</template>

<script>
import { listFavorites, getMessageStats } from '../../api/interactions';
import { listMyPosts } from '../../api/posts';
import { getMyProfile, getMyResume, upsertMyProfile } from '../../api/profiles';
import { listMatchOrders } from '../../api/transactions';
import { useSessionStore } from '../../store/session';

const session = useSessionStore();

export default {
  data() {
    return {
      saving: false,
      loadError: '',
      editForm: {
        real_name: '',
        location_text: '',
      },
      summary: {
        posts: 0,
        favorites: 0,
        orders: 0,
        unreadMessages: 0,
      },
      resumeStatus: 'pending',
      menuItems: [
        { label: '我的帖子', desc: '管理自己发布的帖子', url: '/pages/profile/posts' },
        { label: '我的收藏', desc: '查看收藏的帖子', url: '/pages/profile/favorites' },
        { label: '我的消息', desc: '查看系统消息和用户消息', url: '/pages/profile/messages' },
        { label: '撮合订单', desc: '处理招聘申请、订单、评价和举报', url: '/pages/profile/matches' },
        { label: '我的简历', desc: '维护学科、经验与学历认证', url: '/pages/profile/resume' },
      ],
    };
  },
  computed: {
    isAuthenticated() {
      return session.state.isAuthenticated;
    },
    userName() {
      const me = session.state.me || {};
      return me.nickname || me.username || me.phone || '未登录用户';
    },
    resumeStatusLabel() {
      const map = {
        not_submitted: '未提交',
        pending: '审核中',
        verified: '已认证',
        rejected: '未通过',
      };
      return map[this.resumeStatus] || '审核中';
    },
  },
  onShow() {
    this.loadData();
  },
  methods: {
    syncFormFromSession() {
      const me = session.state.me || {};
      this.editForm.real_name = me.real_name || '';
      this.editForm.location_text = me.location_text || '';
    },
    async loadSummary() {
      try {
        const [postRes, favoriteRes, messageStats, resumeRes, orderRes] = await Promise.all([
          listMyPosts(),
          listFavorites(),
          getMessageStats(),
          getMyResume(),
          listMatchOrders(),
        ]);

        const posts = Array.isArray(postRes) ? postRes : postRes.results || [];
        const favorites = Array.isArray(favoriteRes) ? favoriteRes : favoriteRes.results || [];
        const resumes = Array.isArray(resumeRes) ? resumeRes : resumeRes.results || [];
        const orders = Array.isArray(orderRes) ? orderRes : orderRes.results || [];

        this.summary = {
          posts: posts.length,
          favorites: favorites.length,
          orders: orders.length,
          unreadMessages: messageStats?.unread || 0,
        };

        this.resumeStatus = resumes[0]?.chsi_verification_status || 'not_submitted';
      } catch (error) {
        this.loadError = '无法连接后端，请先启动 Django 服务，并检查微信开发者工具是否允许访问本地接口。';
      }
    },
    async loadData() {
      this.loadError = '';
      this.syncFormFromSession();

      if (!this.isAuthenticated) return;

      try {
        await session.refreshMe(true);
        const profileRes = await getMyProfile();
        const rows = Array.isArray(profileRes) ? profileRes : profileRes.results || [];
        if (rows.length > 0) {
          const profile = rows[0];
          session.patchMe({
            real_name: profile.real_name || session.state.me?.real_name,
            location_text: profile.location_text || session.state.me?.location_text,
          });
        }
      } catch (error) {
        this.loadError = '个人资料加载失败，请检查接口地址与登录状态。';
      } finally {
        this.syncFormFromSession();
      }

      await this.loadSummary();
    },
    async saveProfile() {
      if (!this.isAuthenticated) {
        uni.showToast({ title: '请先登录', icon: 'none' });
        return;
      }

      this.saving = true;
      try {
        const result = await upsertMyProfile({
          real_name: this.editForm.real_name,
          location_text: this.editForm.location_text,
        });
        session.patchMe({
          real_name: result.real_name || this.editForm.real_name,
          location_text: result.location_text || this.editForm.location_text,
        });
        uni.showToast({ title: '保存成功', icon: 'success' });
      } catch (error) {
        uni.showToast({ title: '保存失败', icon: 'none' });
      } finally {
        this.saving = false;
      }
    },
    onMenu(url) {
      uni.navigateTo({ url });
    },
    goLogin() {
      uni.navigateTo({ url: '/pages/login/index' });
    },
    logout() {
      session.logout();
      this.syncFormFromSession();
      uni.navigateTo({ url: '/pages/login/index' });
    },
  },
};
</script>

<style scoped>
.page { min-height: 100vh; padding: 24rpx; box-sizing: border-box; background: #ffffff; }
.hero { display: flex; align-items: center; gap: 24rpx; padding: 32rpx; border-radius: 28rpx; background: linear-gradient(135deg, #8b5cf6, #5b21b6); color: #fff; }
.avatar { width: 120rpx; height: 120rpx; border-radius: 9999rpx; background: rgba(255,255,255,.15); display: flex; align-items: center; justify-content: center; font-size: 42rpx; font-weight: 700; }
.hero-copy { display: flex; flex-direction: column; gap: 8rpx; }
.username { font-size: 36rpx; font-weight: 700; }
.subtitle { font-size: 24rpx; color: rgba(255,255,255,.86); }
.card, .hint-card { margin-top: 24rpx; padding: 28rpx; border-radius: 24rpx; background: #ffffff; box-shadow: 0 8rpx 24rpx rgba(91,33,182,.08); }
.card-title { display: block; margin-bottom: 16rpx; font-size: 30rpx; font-weight: 600; color: #2e1065; }
.field { margin-bottom: 20rpx; }
.label { display: block; margin-bottom: 10rpx; font-size: 24rpx; color: #6b21a8; }
.input { width: 100%; box-sizing: border-box; padding: 22rpx 24rpx; border: 2rpx solid #e9d5ff; border-radius: 18rpx; background: #faf5ff; font-size: 28rpx; color: #3b0764; }
.summary-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16rpx; margin-top: 24rpx; }
.summary-card { padding: 28rpx 24rpx; border-radius: 24rpx; background: #ffffff; box-shadow: 0 8rpx 24rpx rgba(91,33,182,.06); }
.summary-value { display: block; font-size: 32rpx; font-weight: 700; color: #7c3aed; }
.summary-label { display: block; margin-top: 8rpx; font-size: 24rpx; color: #6b7280; }
.hint-title { display: block; font-size: 28rpx; font-weight: 600; color: #7c2d12; }
.hint-text { display: block; margin-top: 10rpx; font-size: 24rpx; line-height: 1.6; color: #9a3412; }
.menu-card { padding: 8rpx 28rpx; }
.menu-item { display: flex; align-items: center; justify-content: space-between; width: 100%; padding: 24rpx 0; border-bottom: 1rpx solid #f3e8ff; }
.menu-item:last-child { border-bottom: none; }
.menu-label { display: block; font-size: 28rpx; color: #2e1065; }
.menu-desc { display: block; margin-top: 8rpx; font-size: 22rpx; color: #6b7280; }
.menu-arrow { font-size: 26rpx; color: #a78bfa; }
.primary-btn, .danger-btn { display: flex; align-items: center; justify-content: center; width: 100%; margin-top: 24rpx; padding: 24rpx; border-radius: 18rpx; font-size: 28rpx; }
.primary-btn { background: #7c3aed; color: #fff; }
.danger-btn { background: #fff1f2; color: #be123c; border: 2rpx solid #fecdd3; }
</style>
