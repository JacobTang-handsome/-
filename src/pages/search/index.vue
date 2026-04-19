<template>
  <AppLoadingScreen
    v-if="!sessionReady"
    message="加载中...."
    subtitle="音符正在飘起来"
  />

  <view v-else class="page">
    <view v-if="isGuest" class="guest-wrap">
      <view class="panel feedback-card">
        <text class="panel-title">游客暂时不能使用搜索</text>
        <text class="panel-text">登录后才能搜索真实信息、查看详情、收藏和发起联系。</text>
        <button class="primary-btn feedback-button" @click="goLogin">去登录</button>
      </view>

      <view class="panel intro-panel feedback-card">
        <text class="panel-title">搜索结果会长什么样？</text>
        <text class="panel-text">
          这里和发布页里的示例卡片使用同一个帖子组件，后续你调整视觉后，真实搜索结果会自动同步。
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
          <button v-if="searchQuery" class="clear-btn feedback-button" @click="clearSearch">清空</button>
        </view>
        <button
          class="search-btn feedback-button"
          :class="{ 'is-pending': isSearching, 'is-disabled': !queryTrim || isSearching }"
          :disabled="!queryTrim || isSearching"
          @click="search"
        >
          {{ isSearching ? "搜索中..." : "立即搜索" }}
        </button>
      </view>

      <view class="content-wrap">
        <view v-if="!queryTrim" class="panel feedback-card">
          <text class="panel-title">热门关键词</text>
          <text class="panel-text">可以先从这些常见标签开始搜索。</text>
          <view class="tags">
            <button
              v-for="tag in hotTags"
              :key="tag"
              class="tag-btn feedback-button"
              :class="{ active: searchQuery === tag && isSearching }"
              @click="selectHotTag(tag)"
            >
              {{ tag }}
            </button>
          </view>
        </view>

        <view v-else-if="!hasSearched" class="panel empty-panel feedback-card">
          <text class="panel-title">准备搜索“{{ queryTrim }}”</text>
          <text class="panel-text">点击下方按钮开始查询相关帖子。</text>
          <button class="primary-btn feedback-button" @click="search">立即搜索</button>
        </view>

        <view v-else>
          <view class="result-head">
            <view>
              <text class="result-title">搜索结果</text>
              <text class="result-count">共 {{ searchResults.length }} 条</text>
            </view>
            <text v-if="isSearching" class="result-status">正在更新结果...</text>
          </view>

          <view v-if="isSearching && searchResults.length === 0" class="results-list">
            <view v-for="n in 3" :key="`search-skeleton-${n}`" class="result-card feedback-card feedback-skeleton skeleton-card">
              <view class="skeleton-row">
                <view class="skeleton-line title-line feedback-skeleton-block"></view>
                <view class="skeleton-pill feedback-skeleton-block"></view>
              </view>
              <view class="skeleton-tags">
                <view v-for="idx in 3" :key="idx" class="skeleton-tag feedback-skeleton-block"></view>
              </view>
              <view class="skeleton-line content-line feedback-skeleton-block"></view>
              <view class="skeleton-line content-line short feedback-skeleton-block"></view>
              <view class="skeleton-actions">
                <view class="skeleton-btn feedback-skeleton-block"></view>
                <view class="skeleton-btn feedback-skeleton-block"></view>
              </view>
            </view>
          </view>

          <view v-else-if="searchResults.length === 0" class="panel empty-panel feedback-card">
            <text class="panel-title">没有找到匹配内容</text>
            <text class="panel-text">换个关键词试试，或者稍后再回来看看。</text>
          </view>

          <view v-else class="results-list" :class="{ dimmed: isSearching }">
            <PostFeedbackCard
              v-for="post in searchResults"
              :key="post.id"
              :post="buildDisplayPost(post)"
              :primary-text="primaryButtonText(post)"
              :favorited="isFavorited(post.id)"
              :favorite-pending="isFavoritePending(post.id)"
              :intent-pending="isIntentPending(post.id)"
              :disabled="isActionDisabled(post.id)"
              :active="isNavigating(post.id)"
              :pending="isActionDisabled(post.id)"
              compact
              :status-text="isNavigating(post.id) ? '正在打开详情...' : ''"
              @select="openDetail(post.id, $event)"
              @favorite="toggleFavorite(post.id)"
              @intent="submitIntent(post)"
            />
          </view>
        </view>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed, ref, watch } from "vue";
import { onShow } from "@dcloudio/uni-app";

import AppLoadingScreen from "@/components/AppLoadingScreen.vue";
import PostFeedbackCard from "@/components/PostFeedbackCard.vue";
import { createFavorite, deleteFavorite, listFavorites } from "@/api/interactions";
import { listPosts } from "@/api/posts";
import { createHireIntent } from "@/api/transactions";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";
import { stageSharedTransition } from "@/utils/shared-transition";

const session = useSessionStore();
const searchQuery = ref("");
const hasSearched = ref(false);
const isSearching = ref(false);
const searchResults = ref([]);
const favoritePendingIds = ref([]);
const intentPendingIds = ref([]);
const navigatingPostId = ref(null);

const hotTags = ["数学", "英语", "初中辅导", "高中辅导", "作业辅导", "一对一"];

const sessionReady = computed(() => session.state.initialized);
const queryTrim = computed(() => (searchQuery.value || "").trim());
const favoriteIds = computed(() => session.state.favoritePostIds);
const isGuest = computed(() => session.state.isGuest);
const role = computed(() => session.state.role);
const isTeacherFrozen = computed(
  () => role.value === "teacher" && session.state.isTemporarilyFrozen
);

onShow(async () => {
  if (!sessionReady.value) return;
  await refreshPage();
});

watch([sessionReady, isGuest, role], async ([ready]) => {
  if (!ready) return;
  await refreshPage();
});

const updatePendingIds = (targetRef, id, active) => {
  if (active) {
    if (!targetRef.value.includes(id)) {
      targetRef.value = [...targetRef.value, id];
    }
    return;
  }
  targetRef.value = targetRef.value.filter((item) => item !== id);
};

const isFavoritePending = (postId) => favoritePendingIds.value.includes(postId);
const isIntentPending = (postId) => intentPendingIds.value.includes(postId);
const isNavigating = (postId) => navigatingPostId.value === postId;
const isActionDisabled = (postId) => isFavoritePending(postId) || isIntentPending(postId) || isNavigating(postId);

const refreshPage = async () => {
  if (!sessionReady.value) return;

  favoritePendingIds.value = [];
  intentPendingIds.value = [];
  navigatingPostId.value = null;

  if (isGuest.value) {
    hasSearched.value = false;
    isSearching.value = false;
    searchResults.value = [];
    return;
  }

  await session.loadFavoritePostIds();
  hasSearched.value = false;
  isSearching.value = false;
  searchResults.value = [];
};

const search = async () => {
  if (!queryTrim.value || isSearching.value) return;
  triggerHaptic("tap");
  hasSearched.value = true;
  isSearching.value = true;

  try {
    const result = await listPosts({ search: queryTrim.value });
    searchResults.value = Array.isArray(result) ? result : result.results || [];
  } catch (error) {
    searchResults.value = [];
    triggerHaptic("error");
    uni.showToast({ title: "搜索失败", icon: "none" });
  } finally {
    isSearching.value = false;
  }
};

const clearSearch = () => {
  searchQuery.value = "";
  hasSearched.value = false;
  isSearching.value = false;
  searchResults.value = [];
};

const selectHotTag = (tag) => {
  searchQuery.value = tag;
  triggerHaptic("tap");
  search();
};

const formatScore = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
};

const formatPercent = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? `${amount.toFixed(0)}%` : "0%";
};

const formatFreezeDeadline = (value) => {
  if (!value) return "未知时间";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知时间";
  return date.toLocaleString("zh-CN");
};

const formatPostType = (post) => {
  if (post?.post_type === "parent") return "家长/学生找老师";
  if (post?.post_type === "student") return "老师找家长/学生";
  return "信息";
};

const buildDisplayPost = (post) => ({
  ...post,
  author_role_text: role.value === "teacher" ? "家长/学生" : "老师",
  score_label: role.value === "teacher" ? "活跃度" : "平台推荐度",
  score: role.value === "teacher" ? post.author_exposure_score : post.author_total_score,
});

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

const goProfileWithHint = () => {
  uni.showToast({ title: "请先完善资料后再继续", icon: "none" });
  setTimeout(() => {
    uni.switchTab({ url: "/pages/profile/index" });
  }, 260);
};

const toggleFavorite = async (postId) => {
  if (isActionDisabled(postId)) return;

  triggerHaptic("tap");
  updatePendingIds(favoritePendingIds, postId, true);
  try {
    if (isFavorited(postId)) {
      const result = await listFavorites();
      const favorites = Array.isArray(result) ? result : result.results || [];
      const favorite = favorites.find((item) => item.post === postId);
      if (favorite) {
        await deleteFavorite(favorite.id);
      }
      session.removeFavoritePostId(postId);
      triggerHaptic("success");
      uni.showToast({ title: "已取消收藏", icon: "success" });
      return;
    }

    await createFavorite(postId);
    session.addFavoritePostId(postId);
    triggerHaptic("success");
    uni.showToast({ title: "收藏成功", icon: "success" });
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: "收藏失败", icon: "none" });
  } finally {
    updatePendingIds(favoritePendingIds, postId, false);
  }
};

const submitIntent = async (post) => {
  if (isActionDisabled(post.id)) return;

  if (!session.state.isProfileComplete) {
    triggerHaptic("warning");
    goProfileWithHint();
    return;
  }
  if (isTeacherFrozen.value) {
    triggerHaptic("warning");
    uni.showToast({
      title: `冻结至 ${formatFreezeDeadline(session.state.freezeUntil)}，${session.state.freezeReason || "暂时无法发起新的联系"}`,
      icon: "none",
      duration: 3000,
    });
    return;
  }
  if (!canSubmitIntent(post)) {
    triggerHaptic("warning");
    uni.showToast({ title: primaryButtonText(post), icon: "none" });
    return;
  }

  triggerHaptic("tap");
  updatePendingIds(intentPendingIds, post.id, true);
  try {
    await createHireIntent(post.id);
    triggerHaptic("success");
    uni.showToast({ title: "已发起联系", icon: "success" });
    await search();
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error.message || "申请失败，请稍后重试", icon: "none" });
  } finally {
    updatePendingIds(intentPendingIds, post.id, false);
  }
};

const openDetail = (postId, eventPayload = null) => {
  if (isActionDisabled(postId) || isNavigating(postId)) return;

  triggerHaptic("tap");
  navigatingPostId.value = postId;
  setTimeout(() => {
    const transitionId = eventPayload?.transitionSource
      ? stageSharedTransition({
          kind: "post-to-detail",
          route: "/pages/post/detail",
          source: eventPayload.transitionSource,
          meta: {
            postId,
          },
        })
      : "";
    const query = transitionId ? `&transitionId=${encodeURIComponent(transitionId)}` : "";
    uni.navigateTo({ url: `/pages/post/detail?id=${postId}${query}` });
    setTimeout(() => {
      if (navigatingPostId.value === postId) {
        navigatingPostId.value = null;
      }
    }, 900);
  }, 80);
};

const goLogin = () => {
  triggerHaptic("tap");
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

.search-btn {
  width: 100%;
  margin-top: 16rpx;
  padding: 20rpx 24rpx;
  border-radius: 18rpx;
  background: #7c3aed;
  color: #ffffff;
  font-size: 28rpx;
}

.panel,
.result-card {
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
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

.result-status {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 10rpx 16rpx;
  border-radius: 9999rpx;
  background: rgba(124, 58, 237, 0.08);
  color: #6d28d9;
  font-size: 22rpx;
  font-weight: 600;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 20rpx;
}

.tag-btn {
  padding: 10rpx 20rpx;
  border-radius: 9999rpx;
  background: rgba(124, 58, 237, 0.08);
  border: 1rpx solid rgba(124, 58, 237, 0.08);
  color: #6d28d9;
  font-size: 22rpx;
  font-weight: 600;
}

.tag-btn.active {
  background: rgba(124, 58, 237, 0.16);
}

.primary-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20rpx 24rpx;
  border-radius: 18rpx;
  font-size: 28rpx;
  background: #7c3aed;
  color: #ffffff;
}

.result-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-bottom: 16rpx;
}

.results-list {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.results-list.dimmed {
  opacity: 0.82;
}

.skeleton-card {
  min-height: 320rpx;
}

.skeleton-row {
  display: flex;
  justify-content: space-between;
  gap: 20rpx;
}

.title-line {
  flex: 1;
  height: 72rpx;
}

.skeleton-pill {
  width: 180rpx;
  height: 96rpx;
  border-radius: 18rpx;
}

.skeleton-tags {
  display: flex;
  gap: 12rpx;
  margin-top: 20rpx;
}

.skeleton-tag {
  width: 132rpx;
  height: 48rpx;
  border-radius: 9999rpx;
}

.content-line {
  margin-top: 20rpx;
  height: 30rpx;
}

.content-line.short {
  width: 72%;
}

.skeleton-actions {
  display: flex;
  gap: 12rpx;
  margin-top: 24rpx;
}

.skeleton-btn {
  flex: 1;
  height: 84rpx;
  border-radius: 18rpx;
}
</style>
