<template>
  <view class="page">
    <view v-if="isGuest" class="guest-wrap">
      <view class="panel">
        <text class="panel-title">游客暂时不能使用搜索</text>
        <text class="panel-text">登录后才能搜索真实信息、查看详情、收藏和发起联系。</text>
        <button class="primary-btn" @click="goLogin">去登录</button>
      </view>

      <view class="panel intro-panel">
        <text class="panel-title">搜索会看到什么</text>
        <text class="panel-text">
          老师会看到家教需求，家长/学生会看到老师信息，双方再通过平台流程完成合作确认。
        </text>
      </view>
    </view>

    <template v-else>
      <view class="search-header">
        <view class="search-box">
          <input
            v-model="searchQuery"
            class="search-input"
            :placeholder="role === 'teacher' ? '搜索家教需求关键词' : '搜索老师擅长学科或关键词'"
            confirm-type="search"
            @confirm="search"
          />
          <button v-if="searchQuery" class="clear-btn" @click="clearSearch">清空</button>
        </view>
      </view>

      <view class="content-wrap">
        <view v-if="!queryTrim" class="panel">
          <text class="panel-title">热门关键词</text>
          <text class="panel-text">可以先从这些常见标签开始搜索。</text>
          <view class="tags">
            <button v-for="tag in hotTags" :key="tag" class="tag-btn" @click="selectHotTag(tag)">
              {{ tag }}
            </button>
          </view>
        </view>

        <view v-else-if="!hasSearched" class="panel empty-panel">
          <text class="panel-title">准备搜索“{{ queryTrim }}”</text>
          <text class="panel-text">点击下方按钮开始查询相关帖子。</text>
          <button class="primary-btn" @click="search">立即搜索</button>
        </view>

        <view v-else>
          <view class="result-head">
            <text class="result-title">搜索结果</text>
            <text class="result-count">共 {{ searchResults.length }} 条</text>
          </view>

          <view v-if="searchResults.length === 0" class="panel empty-panel">
            <text class="panel-title">没有找到匹配内容</text>
            <text class="panel-text">换个关键词试试，或者稍后再回来看看。</text>
          </view>

          <view v-else class="results-list">
            <view
              v-for="post in searchResults"
              :key="post.id"
              class="result-card"
              @click="openDetail(post.id)"
            >
              <view class="card-top">
                <view class="card-title-wrap">
                  <view class="title-line">
                    <text class="card-title">{{ post.subject || "未命名帖子" }}</text>
                    <view class="price-wrap title-price-wrap">
                      <text class="price-label">课时价 / 信息费</text>
                      <text class="price-value">¥{{ formatMoney(post.unlock_fee) }}</text>
                    </view>
                  </view>

                  <view class="tags compact-tags">
                    <text class="tag">{{ formatPostType(post) }}</text>
                    <text class="tag">意向 {{ post.active_candidate_count || 0 }}</text>
                    <text v-if="post.author_is_demo" class="tag demo-tag">演示资料</text>
                  </view>
                </view>
              </view>

              <text class="card-content">{{ post.content || "暂无正文内容" }}</text>

              <view class="info-row">
                <text class="info-text">发布者：{{ post.author_name || "匿名用户" }}</text>
                <text class="info-text">成交率：{{ formatPercent(post.author_success_rate) }}</text>
                <text class="info-text">
                  {{ role === "teacher" ? "活跃度" : "平台推荐度" }}：
                  {{ role === "teacher" ? formatScore(post.author_exposure_score) : formatScore(post.author_total_score) }}
                </text>
              </view>

              <view class="action-row">
                <button class="primary-btn compact" @click.stop="submitIntent(post)">
                  {{ primaryButtonText(post) }}
                </button>
                <button
                  class="ghost-btn compact"
                  :class="{ active: isFavorited(post.id) }"
                  @click.stop="toggleFavorite(post.id)"
                >
                  {{ isFavorited(post.id) ? "已收藏" : "收藏" }}
                </button>
              </view>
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
const searchQuery = ref("");
const hasSearched = ref(false);
const searchResults = ref([]);

const hotTags = ["数学", "英语", "初中辅导", "高中辅导", "作业辅导", "一对一"];

const queryTrim = computed(() => (searchQuery.value || "").trim());
const favoriteIds = computed(() => session.state.favoritePostIds);
const isGuest = computed(() => session.state.isGuest);
const role = computed(() => session.state.role);
const isTeacherFrozen = computed(
  () => role.value === "teacher" && session.state.isTemporarilyFrozen
);

onShow(async () => {
  await refreshPage();
});

watch([isGuest, role], async () => {
  await refreshPage();
});

const refreshPage = async () => {
  if (isGuest.value) {
    hasSearched.value = false;
    searchResults.value = [];
    return;
  }

  await session.loadFavoritePostIds();
  hasSearched.value = false;
  searchResults.value = [];
};

const search = async () => {
  if (!queryTrim.value) return;
  hasSearched.value = true;

  try {
    const result = await listPosts({ search: queryTrim.value });
    searchResults.value = Array.isArray(result) ? result : result.results || [];
  } catch (error) {
    searchResults.value = [];
    uni.showToast({ title: "搜索失败", icon: "none" });
  }
};

const clearSearch = () => {
  searchQuery.value = "";
  hasSearched.value = false;
  searchResults.value = [];
};

const selectHotTag = (tag) => {
  searchQuery.value = tag;
  search();
};

const formatMoney = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
};

const formatPercent = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? `${amount.toFixed(0)}%` : "0%";
};

const formatScore = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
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

const toggleFavorite = async (postId) => {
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
  if (!session.state.isProfileComplete) {
    uni.showToast({ title: "请先完善资料后再继续", icon: "none" });
    uni.switchTab({ url: "/pages/profile/index" });
    return;
  }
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
    await search();
  } catch (error) {
    uni.showToast({ title: error.message || "申请失败，请稍后重试", icon: "none" });
  }
};

const openDetail = (postId) => {
  uni.navigateTo({ url: `/pages/post/detail?id=${postId}` });
};

const goLogin = () => {
  uni.navigateTo({ url: "/pages/login/index" });
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #ffffff;
}

.guest-wrap,
.content-wrap {
  padding: 24rpx;
}

.search-header {
  padding: 24rpx;
  background: #ffffff;
  border-bottom: 1rpx solid #f3e8ff;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 16rpx 20rpx;
  border-radius: 20rpx;
  background: #faf5ff;
}

.search-input {
  flex: 1;
  min-width: 0;
  font-size: 28rpx;
  color: #3b0764;
}

.clear-btn {
  color: #7c3aed;
  font-size: 24rpx;
}

.panel,
.result-card {
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
  box-shadow: 0 10rpx 28rpx rgba(91, 33, 182, 0.08);
}

.intro-panel {
  margin-top: 20rpx;
}

.empty-panel {
  text-align: center;
}

.panel-title,
.result-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.panel-text,
.result-count {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 20rpx;
}

.compact-tags {
  margin-top: 14rpx;
}

.tag,
.tag-btn {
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

.primary-btn,
.ghost-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20rpx 24rpx;
  border-radius: 18rpx;
  font-size: 28rpx;
}

.primary-btn {
  background: #7c3aed;
  color: #ffffff;
}

.ghost-btn {
  background: #f5f3ff;
  color: #7c3aed;
}

.ghost-btn.active {
  background: #ede9fe;
  color: #6d28d9;
}

.compact {
  flex: 1;
  padding: 18rpx 20rpx;
  font-size: 24rpx;
}

.result-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16rpx;
}

.results-list {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.card-top {
  display: block;
}

.card-title-wrap {
  min-width: 0;
}

.title-line {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20rpx;
}

.card-title {
  display: block;
  flex: 1;
  min-width: 0;
  font-size: 32rpx;
  line-height: 1.42;
  font-weight: 800;
  color: #24104f;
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

.title-price-wrap {
  padding: 14rpx 18rpx;
  border-radius: 20rpx;
  background: linear-gradient(135deg, rgba(124, 58, 237, 0.1), rgba(167, 139, 250, 0.18));
  box-shadow: inset 0 0 0 1rpx rgba(124, 58, 237, 0.08);
}

.card-content {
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

.info-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx 18rpx;
  margin-top: 18rpx;
}

.info-text {
  font-size: 22rpx;
  color: #8a7ca5;
}

.action-row {
  display: flex;
  gap: 12rpx;
  margin-top: 20rpx;
}
</style>
