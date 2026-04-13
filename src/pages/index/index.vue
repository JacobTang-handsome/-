<template>
  <view class="page safe-bottom">
    <view class="header">
      <view>
        <text class="header-title">{{ isGuest ? "家教平台" : pageTitle }}</text>
        <text class="header-subtitle">{{ isGuest ? guestSubtitle : roleSubtitle }}</text>
      </view>
      <view class="header-actions">
        <button v-if="isGuest" class="primary-chip" @click="goLogin">去登录</button>
        <template v-else>
          <button class="primary-chip" @click="onPublish">发布</button>
          <button class="secondary-chip" @click="goToMatches">订单</button>
        </template>
      </view>
    </view>

    <view v-if="isGuest" class="guest-wrap">
      <view class="guest-card">
        <text class="guest-title">游客模式</text>
        <text class="guest-copy">
          未登录时你可以先了解平台和双方角色，但不能查看帖子、搜索内容、发起应聘或招聘，也不能下单。
        </text>
      </view>

      <view class="intro-grid">
        <view class="intro-card">
          <text class="intro-title">老师侧</text>
          <text class="intro-text">完善基础资料、老师简历和学历认证后，可发布老师动态、参与订单流程、获得评价和曝光。</text>
        </view>
        <view class="intro-card">
          <text class="intro-title">家长/学生侧</text>
          <text class="intro-text">完善基础资料和需求信息后，可发布找老师需求、发起招聘、确认成交并支付信息费。</text>
        </view>
      </view>

      <view class="cta-card">
        <text class="cta-title">登录后才能开始使用完整功能</text>
        <button class="primary-btn" @click="goLogin">选择身份并登录</button>
      </view>
    </view>

    <template v-else>
      <view v-if="profileHint" class="hint-card">
        <text class="hint-title">发布前还需要完善资料</text>
        <text class="hint-text">当前缺少：{{ profileHint }}</text>
        <button class="ghost-btn" @click="goProfile">去完善资料</button>
      </view>

      <view v-if="loading" class="state-box">
        <text class="state-title">正在加载动态...</text>
      </view>

      <view v-else-if="posts.length === 0" class="state-box">
        <text class="state-title">暂时还没有可展示的动态</text>
        <text class="state-subtitle">{{ loadError || emptyText }}</text>
      </view>

      <view v-else class="posts-container">
        <view v-for="post in posts" :key="post.id" class="post-card">
          <view class="post-head">
            <view class="avatar">{{ (post.author_name || "用").slice(0, 1) }}</view>
            <view class="post-user">
              <text class="username">{{ post.author_name || "匿名用户" }}</text>
              <text class="time">{{ formatDate(post.created_at) }}</text>
            </view>
            <text class="score-chip">曝光 {{ formatScore(post.author_exposure_score) }}</text>
          </view>

          <view class="type-row">
            <text class="type-chip">{{ post.post_type_display || post.post_type || "帖子" }}</text>
            <view class="type-side">
              <text v-if="post.author_is_demo" class="demo-chip">演示资料</text>
              <text class="fee-text">信息费 ￥{{ formatFee(post.unlock_fee) }}</text>
            </view>
          </view>

          <text class="title">{{ post.subject || "未命名帖子" }}</text>
          <text class="content">{{ post.content || "暂无内容" }}</text>

          <view class="action-bar">
            <button class="link-btn primary" @click="hirePost(post)">{{ hireButtonText }}</button>
            <button class="link-btn" :class="{ active: isFavorited(post.id) }" @click="toggleFavorite(post.id)">
              {{ isFavorited(post.id) ? "已收藏" : "收藏" }}
            </button>
          </view>
        </view>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { onShow } from "@dcloudio/uni-app";

import { createFavorite, deleteFavorite, listFavorites } from "@/api/interactions";
import { listPosts } from "@/api/posts";
import { createHireIntent } from "@/api/transactions";
import { useSessionStore } from "@/store/session";

const session = useSessionStore();
const loading = ref(true);
const loadError = ref("");
const posts = ref([]);
const favoriteIds = computed(() => session.state.favoritePostIds);
const isGuest = computed(() => session.state.isGuest);
const role = computed(() => session.state.role);
const profileHint = computed(() => (session.state.missingProfileFields || []).join("、"));

const pageTitle = computed(() => (role.value === "teacher" ? "找雇主机会" : "找老师动态"));
const roleSubtitle = computed(() =>
  role.value === "teacher" ? "浏览雇主方需求并发起应聘" : "浏览老师动态并发起招聘",
);
const guestSubtitle = "游客可以先了解平台，但无法查看真实帖子或搜索结果";
const emptyText = computed(() =>
  role.value === "teacher"
    ? "等新的雇主方需求发布后，这里会展示最新内容。"
    : "等新的老师动态发布后，这里会展示最新内容。",
);
const hireButtonText = computed(() => (role.value === "teacher" ? "我要应聘" : "我要招聘"));

onShow(async () => {
  await refreshPage();
});

watch([isGuest, role], async () => {
  await refreshPage();
});

const refreshPage = async () => {
  if (isGuest.value) {
    posts.value = [];
    loadError.value = "";
    loading.value = false;
    return;
  }

  await Promise.allSettled([session.loadFavoritePostIds(), loadPosts()]);
};

const loadPosts = async () => {
  loading.value = true;
  loadError.value = "";
  try {
    const result = await listPosts();
    posts.value = Array.isArray(result) ? result : result.results || [];
  } catch (error) {
    posts.value = [];
    loadError.value = "动态加载失败，请检查后端服务是否已启动。";
  } finally {
    loading.value = false;
  }
};

const formatDate = (value) => {
  if (!value) return "未知时间";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知时间";
  return date.toLocaleDateString("zh-CN");
};

const formatFee = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
};

const formatScore = (value) => {
  const score = Number(value);
  return Number.isFinite(score) ? score.toFixed(2) : "0.00";
};

const isFavorited = (postId) => favoriteIds.value.includes(postId);

const ensureAuthed = (message = "请先登录") => {
  if (!session.state.isAuthenticated) {
    uni.showToast({ title: message, icon: "none" });
    return false;
  }
  return true;
};

const ensureCompleteProfile = () => {
  if (session.state.isProfileComplete) {
    return true;
  }
  uni.showToast({ title: "请先完善资料后再继续", icon: "none" });
  goProfile();
  return false;
};

const toggleFavorite = async (postId) => {
  if (!ensureAuthed("请先登录后再收藏")) return;

  try {
    if (isFavorited(postId)) {
      const result = await listFavorites();
      const favorites = Array.isArray(result) ? result : result.results || [];
      const favorite = favorites.find((item) => item.post === postId);
      if (favorite) {
        await deleteFavorite(favorite.id);
      }
      session.removeFavoritePostId(postId);
      uni.showToast({ title: "已取消收藏", icon: "success" });
      return;
    }

    await createFavorite(postId);
    session.addFavoritePostId(postId);
    uni.showToast({ title: "收藏成功", icon: "success" });
  } catch (error) {
    uni.showToast({ title: "收藏失败", icon: "none" });
  }
};

const hirePost = async (post) => {
  if (!ensureAuthed("请先登录后再申请")) return;
  if (!ensureCompleteProfile()) return;
  if (post.author_is_demo) {
    uni.showToast({ title: "演示资料仅供查看，不能进入订单流程", icon: "none" });
    return;
  }

  try {
    await createHireIntent(post.id);
    uni.showToast({ title: "申请已发出", icon: "success" });
  } catch (error) {
    uni.showToast({ title: "申请失败，请稍后重试", icon: "none" });
  }
};

const onPublish = () => {
  if (!ensureCompleteProfile()) return;
  uni.navigateTo({ url: "/pages/profile/posts-edit" });
};

const goToMatches = () => {
  if (!ensureAuthed()) return;
  uni.navigateTo({ url: "/pages/profile/matches" });
};

const goProfile = () => {
  uni.switchTab({ url: "/pages/profile/index" });
};

const goLogin = () => {
  uni.navigateTo({ url: "/pages/login/index" });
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
.guest-wrap, .posts-container { padding: 24rpx 32rpx 32rpx; }
.guest-card, .intro-card, .cta-card, .hint-card, .state-box, .post-card { border-radius: 28rpx; background: #ffffff; box-shadow: 0 10rpx 28rpx rgba(91, 33, 182, 0.08); }
.guest-card, .cta-card, .hint-card, .state-box, .post-card { padding: 28rpx; }
.guest-title, .cta-title, .hint-title, .state-title, .title { display: block; font-size: 30rpx; font-weight: 700; color: #2e1065; }
.guest-copy, .hint-text, .state-subtitle, .content { display: block; margin-top: 14rpx; font-size: 26rpx; line-height: 1.7; color: #5b5570; }
.intro-grid { display: grid; grid-template-columns: 1fr; gap: 20rpx; margin-top: 20rpx; }
.intro-card { padding: 28rpx; }
.intro-title { display: block; font-size: 28rpx; font-weight: 700; color: #6d28d9; }
.intro-text { display: block; margin-top: 10rpx; font-size: 24rpx; line-height: 1.7; color: #6b7280; }
.cta-card, .hint-card, .state-box { margin-top: 20rpx; }
.primary-btn, .ghost-btn { display: flex; align-items: center; justify-content: center; margin-top: 18rpx; padding: 20rpx 24rpx; border-radius: 18rpx; font-size: 28rpx; }
.primary-btn { background: #7c3aed; color: #ffffff; }
.ghost-btn { background: #f5f3ff; color: #7c3aed; }
.post-card { margin-bottom: 24rpx; }
.post-head { display: flex; align-items: center; gap: 16rpx; }
.avatar { width: 88rpx; height: 88rpx; border-radius: 9999rpx; background: #ede9fe; color: #6d28d9; font-size: 30rpx; font-weight: 700; display: flex; align-items: center; justify-content: center; }
.post-user { flex: 1; display: flex; flex-direction: column; gap: 6rpx; }
.username { display: block; font-size: 28rpx; font-weight: 600; color: #2e1065; }
.time { display: block; font-size: 22rpx; color: #9ca3af; }
.score-chip { padding: 8rpx 16rpx; border-radius: 9999rpx; background: #f5f3ff; color: #7c3aed; font-size: 22rpx; }
.type-row { display: flex; align-items: center; justify-content: space-between; margin-top: 18rpx; }
.type-side { display: flex; align-items: center; gap: 12rpx; }
.type-chip { padding: 8rpx 16rpx; border-radius: 9999rpx; background: #ede9fe; color: #6d28d9; font-size: 22rpx; }
.demo-chip { padding: 8rpx 14rpx; border-radius: 9999rpx; background: #fff7ed; color: #c2410c; font-size: 22rpx; }
.fee-text { font-size: 24rpx; color: #6b7280; }
.title { margin-top: 18rpx; }
.action-bar { display: flex; gap: 12rpx; margin-top: 22rpx; padding-top: 20rpx; border-top: 1rpx solid #f3e8ff; }
.link-btn { flex: 1; display: flex; align-items: center; justify-content: center; padding: 18rpx; border-radius: 18rpx; background: #f5f3ff; color: #7c3aed; font-size: 24rpx; }
.link-btn.primary { background: #7c3aed; color: #ffffff; }
.link-btn.active { background: #ede9fe; color: #6d28d9; }
</style>
