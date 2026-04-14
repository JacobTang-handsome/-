<template>
  <view class="page safe-bottom">
    <view class="hero">
      <view class="hero-copy">
        <text class="hero-title">{{ isGuest ? "家教平台" : pageTitle }}</text>
        <text class="hero-subtitle">{{ isGuest ? guestSubtitle : pageSubtitle }}</text>
      </view>
      <view class="hero-actions">
        <button v-if="isGuest" class="hero-btn primary" @click="goLogin">立即登录</button>
        <template v-else>
          <button class="hero-btn primary" @click="goPublish">发布帖子</button>
          <button class="hero-btn secondary" @click="goOrders">合作进度</button>
        </template>
      </view>
    </view>

    <view v-if="isGuest" class="section">
      <view class="panel">
        <text class="panel-title">游客模式</text>
        <text class="panel-text">
          游客可以先了解平台规则、老师侧和家长/学生侧的使用方式，但不能查看真实帖子、搜索结果、合作记录和消息。
        </text>
      </view>

      <view class="intro-grid">
        <view class="intro-card">
          <text class="intro-title">老师侧</text>
          <text class="intro-text">
            完善资料后可以发布找家长或学生的帖子、进入订单流程，并积累成交率与已验证评价。
          </text>
        </view>
        <view class="intro-card">
          <text class="intro-title">家长/学生侧</text>
          <text class="intro-text">
            完善资料后可以发布找老师的信息、筛选意向老师、确认合作并完成支付。
          </text>
        </view>
      </view>
    </view>

    <template v-else>
      <view v-if="profileHint" class="hint-card">
        <text class="hint-title">发布前还需要完善资料</text>
        <text class="hint-text">{{ profileHint }}</text>
        <button class="ghost-btn" @click="goProfile">去完善资料</button>
      </view>

      <view class="section-head">
        <view>
          <text class="section-title">{{ role === "teacher" ? "最新家教需求" : "最新老师信息" }}</text>
          <text class="section-subtitle">
            整张卡片可以直接进入详情，更多操作放到详情页和合作进度里。
          </text>
        </view>
      </view>

      <view v-if="loading" class="state-box">
        <text class="state-title">正在加载内容...</text>
      </view>

      <view v-else-if="posts.length === 0" class="state-box">
        <text class="state-title">暂时还没有可展示的帖子</text>
        <text class="state-subtitle">{{ loadError || emptyText }}</text>
      </view>

      <view v-else class="feed">
        <view
          v-for="post in posts"
          :key="post.id"
          class="post-card"
          @click="openDetail(post.id)"
        >
          <view class="post-top">
            <view class="author-wrap">
              <view class="avatar">{{ (post.author_name || "匿").slice(0, 1) }}</view>
              <view class="author-copy">
                <text class="author-name">{{ post.author_name || "匿名用户" }}</text>
                <text class="author-meta">
                  {{ role === "teacher" ? "家长/学生" : "老师" }} ·
                  {{ role === "teacher" ? "发布活跃度" : "平台推荐度" }}
                  {{ role === "teacher" ? formatScore(post.author_exposure_score) : formatScore(post.author_total_score) }}
                </text>
              </view>
            </view>

          </view>

          <view class="title-row">
            <view class="title-main">
              <text class="post-title">{{ post.subject || "未命名帖子" }}</text>
            </view>
            <view class="price-wrap title-price-wrap">
              <text class="price-label">课时价 / 信息费</text>
              <text class="price-value">¥{{ formatMoney(post.unlock_fee) }}</text>
            </view>
          </view>

          <view class="tags">
            <text class="tag">{{ formatPostType(post) }}</text>
            <text class="tag">意向 {{ post.active_candidate_count || 0 }}</text>
            <text class="tag">
              {{ role === "teacher" ? "活跃" : "推荐" }}
              {{ role === "teacher" ? formatScore(post.author_exposure_score) : formatScore(post.author_total_score) }}
            </text>
            <text v-if="role !== 'teacher'" class="tag">成交率 {{ formatPercent(post.author_success_rate) }}</text>
            <text v-if="post.author_is_demo" class="tag demo-tag">演示资料</text>
          </view>

          <text class="post-content">{{ post.content || "暂无正文内容" }}</text>

          <view class="card-footer">
            <text class="footer-time">{{ formatDate(post.created_at) }}</text>
            <view class="footer-actions">
              <button class="card-btn primary" @click.stop="submitIntent(post)">
                {{ primaryButtonText(post) }}
              </button>
              <button
                class="card-btn secondary"
                :class="{ active: isFavorited(post.id) }"
                @click.stop="toggleFavorite(post.id)"
              >
                {{ isFavorited(post.id) ? "已收藏" : "收藏" }}
              </button>
            </view>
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

const isGuest = computed(() => session.state.isGuest);
const role = computed(() => session.state.role);
const favoriteIds = computed(() => session.state.favoritePostIds);
const profileHint = computed(() => (session.state.missingProfileFields || []).join("、"));
const isTeacherFrozen = computed(
  () => role.value === "teacher" && session.state.isTemporarilyFrozen
);

const pageTitle = computed(() => (role.value === "teacher" ? "找家教信息" : "找老师信息"));
const pageSubtitle = computed(() =>
  role.value === "teacher"
    ? "浏览家教需求，发起联系后进入合作确认流程。"
    : "浏览老师信息，发起联系后进入合作确认流程。"
);
const guestSubtitle = "未登录时可以先了解平台，但不能查看真实信息或搜索结果。";
const emptyText = computed(() =>
  role.value === "teacher"
    ? "等待新的家教需求发布后，这里会展示最新内容。"
    : "等待新的老师帖子发布后，这里会展示最新内容。"
);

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
    loadError.value = "帖子加载失败，请检查后端服务是否已经启动。";
  } finally {
    loading.value = false;
  }
};

const formatMoney = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
};

const formatScore = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
};

const formatPercent = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? `${amount.toFixed(0)}%` : "0%";
};

const formatDate = (value) => {
  if (!value) return "未知时间";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知时间";
  return date.toLocaleDateString("zh-CN");
};

const formatFreezeDeadline = (value) => {
  if (!value) return "未知时间";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知时间";
  return date.toLocaleString("zh-CN");
};

const formatPostType = (post) => {
  if (post?.post_type === "parent") return "找老师信息";
  if (post?.post_type === "student") return "老师信息";
  return "信息";
};

const isFavorited = (postId) => favoriteIds.value.includes(postId);

const primaryButtonText = (post) => {
  if (post.author_is_demo) return "仅供浏览";
  if (post.viewer_intent_status === "pending") return "已发起联系";
  if (post.viewer_intent_status === "frozen") return "等待当前合作结束";
  if (post.viewer_intent_status === "selected") return "已进入合作流程";
  if (isTeacherFrozen.value) return "账号冻结中";
  return "发起联系";
};

const canSubmitIntent = (post) => !post.author_is_demo && !post.viewer_intent_status;

const ensureAuthed = (message = "请先登录") => {
  if (!session.state.isAuthenticated) {
    uni.showToast({ title: message, icon: "none" });
    return false;
  }
  return true;
};

const ensureCompleteProfile = () => {
  if (session.state.isProfileComplete) return true;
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

const submitIntent = async (post) => {
  if (!ensureAuthed("请先登录后再申请")) return;
  if (!ensureCompleteProfile()) return;
  if (isTeacherFrozen.value) {
    uni.showToast({
      title: `冻结至 ${formatFreezeDeadline(session.state.freezeUntil)}，${session.state.freezeReason || "暂时无法发起新的联系"}`,
      icon: "none",
      duration: 3000,
    });
    return;
  }
  if (!canSubmitIntent(post)) {
    uni.showToast({ title: primaryButtonText(post), icon: "none" });
    return;
  }

  try {
    await createHireIntent(post.id);
    uni.showToast({ title: "已发起联系", icon: "success" });
    await loadPosts();
  } catch (error) {
    uni.showToast({ title: error.message || "申请失败，请稍后重试", icon: "none" });
  }
};

const openDetail = (postId) => {
  uni.navigateTo({ url: `/pages/post/detail?id=${postId}` });
};

const goPublish = () => {
  if (!ensureCompleteProfile()) return;
  uni.navigateTo({ url: "/pages/profile/posts-edit" });
};

const goOrders = () => {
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
.page {
  min-height: 100vh;
  box-sizing: border-box;
  background: linear-gradient(180deg, #f7f3ff 0%, #ffffff 44%);
}

.hero {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24rpx;
  padding: 28rpx 32rpx;
  background: linear-gradient(140deg, #8b5cf6 0%, #5b21b6 100%);
}

.hero-copy {
  flex: 1;
}

.hero-title {
  display: block;
  font-size: 38rpx;
  font-weight: 700;
  color: #ffffff;
}

.hero-subtitle {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: rgba(255, 255, 255, 0.9);
}

.hero-actions {
  display: flex;
  gap: 16rpx;
}

.hero-btn {
  padding: 16rpx 24rpx;
  border-radius: 9999rpx;
  font-size: 24rpx;
}

.hero-btn.primary {
  background: #ffffff;
  color: #6d28d9;
}

.hero-btn.secondary {
  background: rgba(255, 255, 255, 0.14);
  color: #ffffff;
  border: 1rpx solid rgba(255, 255, 255, 0.24);
}

.section,
.feed {
  padding: 24rpx 24rpx 32rpx;
}

.panel,
.intro-card,
.hint-card,
.post-card,
.state-box {
  border-radius: 28rpx;
  background: #ffffff;
  box-shadow: 0 12rpx 30rpx rgba(91, 33, 182, 0.08);
}

.panel,
.hint-card,
.post-card,
.state-box {
  padding: 28rpx;
}

.panel-title,
.hint-title,
.state-title,
.section-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.panel-text,
.hint-text,
.state-subtitle,
.section-subtitle {
  display: block;
  margin-top: 12rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.intro-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 18rpx;
  margin-top: 20rpx;
}

.intro-card {
  padding: 28rpx;
}

.intro-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #6d28d9;
}

.intro-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.hint-card {
  margin: 24rpx 24rpx 0;
}

.ghost-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 18rpx;
  padding: 18rpx 22rpx;
  border-radius: 18rpx;
  background: #f5f3ff;
  color: #7c3aed;
  font-size: 26rpx;
}

.section-head {
  padding: 24rpx 24rpx 0;
}

.post-card {
  margin-bottom: 22rpx;
}

.post-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20rpx;
}

.author-wrap {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 16rpx;
}

.avatar {
  width: 88rpx;
  height: 88rpx;
  border-radius: 9999rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #ede9fe, #ddd6fe);
  color: #6d28d9;
  font-size: 32rpx;
  font-weight: 700;
}

.author-copy {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.author-name {
  font-size: 28rpx;
  font-weight: 600;
  color: #2e1065;
}

.author-meta {
  font-size: 22rpx;
  color: #8a7ca5;
}

.price-wrap {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 6rpx;
  flex-shrink: 0;
}

.price-label {
  font-size: 20rpx;
  color: #8a7ca5;
}

.price-value {
  font-size: 38rpx;
  font-weight: 800;
  color: #6d28d9;
}

.title-row {
  margin-top: 20rpx;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20rpx;
}

.title-main {
  flex: 1;
  min-width: 0;
}

.title-price-wrap {
  padding: 14rpx 18rpx;
  border-radius: 20rpx;
  background: linear-gradient(135deg, rgba(124, 58, 237, 0.1), rgba(167, 139, 250, 0.18));
  box-shadow: inset 0 0 0 1rpx rgba(124, 58, 237, 0.08);
}

.post-title {
  display: block;
  font-size: 34rpx;
  line-height: 1.4;
  font-weight: 800;
  color: #24104f;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 14rpx;
  margin-top: 18rpx;
}

.tag {
  padding: 10rpx 20rpx;
  border-radius: 9999rpx;
  background: rgba(124, 58, 237, 0.08);
  border: 1rpx solid rgba(124, 58, 237, 0.08);
  color: #6d28d9;
  font-size: 22rpx;
  font-weight: 600;
}

.demo-tag {
  background: rgba(245, 158, 11, 0.12);
  border-color: rgba(245, 158, 11, 0.08);
  color: #b45309;
}

.post-content {
  display: -webkit-box;
  margin-top: 18rpx;
  font-size: 26rpx;
  line-height: 1.8;
  color: #5b5570;
  overflow: hidden;
  text-overflow: ellipsis;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
}

.card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-top: 22rpx;
  padding-top: 18rpx;
  border-top: 1rpx solid #f1e7ff;
}

.footer-time {
  font-size: 22rpx;
  color: #9ca3af;
}

.footer-actions {
  display: flex;
  gap: 12rpx;
}

.card-btn {
  min-width: 160rpx;
  padding: 16rpx 24rpx;
  border-radius: 18rpx;
  font-size: 24rpx;
}

.card-btn.primary {
  background: #7c3aed;
  color: #ffffff;
}

.card-btn.secondary {
  background: #f5f3ff;
  color: #7c3aed;
}

.card-btn.secondary.active {
  background: #ede9fe;
  color: #6d28d9;
}

.state-box {
  margin: 24rpx;
}
</style>
