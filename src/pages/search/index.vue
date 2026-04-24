<template>
  <AppLoadingScreen
    v-if="!sessionReady"
    message="加载中..."
    subtitle="音符正在飘起来"
  />

  <view v-else class="page">
    <view v-if="isGuest" class="guest-wrap">
      <view class="panel feedback-card">
        <text class="panel-title">{{ guestEnabled ? "游客暂时不能使用搜索" : "当前需要登录后使用搜索" }}</text>
        <text class="panel-text">
          {{
            guestEnabled
              ? "登录后才能搜索真实信息、查看详情、收藏和发起联系。"
              : "管理员已关闭游客模式，请先登录后再搜索真实帖子。"
          }}
        </text>
        <button class="primary-btn feedback-button" @click="goLogin">去登录</button>
      </view>

      <view v-if="guestEnabled && exampleEnabled" class="panel intro-panel feedback-card">
        <text class="panel-title">搜索结果会长什么样？</text>
        <text class="panel-text">
          这里和发布页里的示例卡片使用同一个帖子组件，方便统一调整正式版视觉和信息结构。
        </text>
      </view>
    </view>

    <template v-else>
      <view class="search-header">
        <view class="search-box" :class="{ 'search-box--focused': isSearchFocused }">
          <input
            v-model="searchQuery"
            class="search-input"
            :placeholder="role === 'teacher' ? '搜索家教需求关键词' : '搜索老师擅长学科或关键词'"
            confirm-type="search"
            @focus="setSearchFocused(true)"
            @blur="setSearchFocused(false)"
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
        <template v-if="!queryTrim">
          <view class="panel feedback-card">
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

          <view v-if="isEmployer" class="recommend-section">
            <view class="result-head">
              <view>
                <text class="result-title">为你推荐老师</text>
                <text class="result-count">按平台推荐度优先展示</text>
              </view>
              <text v-if="isLoadingRecommendations" class="result-status">正在刷新推荐...</text>
            </view>

            <view v-if="isLoadingRecommendations && recommendedPosts.length === 0" class="results-list">
              <view
                v-for="n in 3"
                :key="`recommend-skeleton-${n}`"
                class="result-card feedback-card feedback-skeleton skeleton-card"
              >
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

            <view v-else-if="recommendedPosts.length === 0" class="panel empty-panel feedback-card">
              <text class="panel-title">暂时还没有推荐老师</text>
              <text class="panel-text">
                {{ recommendationLoadFailed ? "推荐加载失败，请稍后再试。" : "等老师发布后，这里会优先展示推荐度高的老师。" }}
              </text>
              <button
                v-if="recommendationLoadFailed"
                class="primary-btn feedback-button retry-btn"
                @click="loadRecommendedPosts({ showErrorToast: true })"
              >
                刷新推荐
              </button>
            </view>

            <view v-else class="results-list" :class="{ dimmed: isLoadingRecommendations }">
              <PostFeedbackCard
                v-for="post in recommendedPosts"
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
        </template>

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

          <view v-else-if="searchResults.length === 0" class="panel empty-panel search-empty-state feedback-card">
            <image class="empty-bird" :src="emptyStateBirdSrc" mode="aspectFit" @error="handleEmptyBirdError" />
            <text class="panel-title empty-state-title">暂时没有找到匹配内容</text>
            <text class="panel-text empty-state-text">换个关键词试试吧。</text>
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
import { searchEmptyBirdSrc, teacherRoleBirdSrc } from "@/constants/static-images";
import { createFavorite, deleteFavorite, listFavorites } from "@/api/interactions";
import { listPosts } from "@/api/posts";
import { createHireIntent } from "@/api/transactions";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";
import { ensurePrivacyConsent } from "@/utils/privacy-consent";
import { stageSharedTransition } from "@/utils/shared-transition";

const session = useSessionStore();
const searchQuery = ref("");
const isSearchFocused = ref(false);
const hasSearched = ref(false);
const isSearching = ref(false);
const searchResults = ref([]);
const recommendedPosts = ref([]);
const isLoadingRecommendations = ref(false);
const recommendationLoadFailed = ref(false);
const emptyStateBirdSrc = ref(searchEmptyBirdSrc);
const favoritePendingIds = ref([]);
const intentPendingIds = ref([]);
const navigatingPostId = ref(null);

const hotTags = ["数学", "英语", "初中辅导", "高中辅导", "作业辅导", "一对一"];

const sessionReady = computed(() => session.state.initialized);
const queryTrim = computed(() => (searchQuery.value || "").trim());
const favoriteIds = computed(() => session.state.favoritePostIds);
const isGuest = computed(() => session.state.isGuest);
const role = computed(() => session.state.role);
const isEmployer = computed(() => role.value === "employer");
const platformSettings = computed(() => session.state.platformSettings || {});
const guestEnabled = computed(() => !!platformSettings.value.enable_guest_mode);
const exampleEnabled = computed(() => !!platformSettings.value.enable_example_mode);
const demoAccountsReadOnly = computed(() => !!platformSettings.value.demo_accounts_read_only);
const isTeacherFrozen = computed(
  () => role.value === "teacher" && session.state.isTemporarilyFrozen,
);

onShow(async () => {
  if (!sessionReady.value) return;
  await refreshPage();
});

watch([sessionReady, isGuest, role, platformSettings], async ([ready]) => {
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
const normalizePostList = (payload) => (Array.isArray(payload) ? payload : payload?.results || []);

const loadRecommendedPosts = async ({ showErrorToast = false } = {}) => {
  if (isGuest.value || !isEmployer.value) {
    recommendedPosts.value = [];
    isLoadingRecommendations.value = false;
    recommendationLoadFailed.value = false;
    return;
  }

  isLoadingRecommendations.value = true;
  try {
    const result = await listPosts({ page_size: 6 });
    recommendedPosts.value = normalizePostList(result);
    recommendationLoadFailed.value = false;
  } catch (error) {
    recommendedPosts.value = [];
    recommendationLoadFailed.value = true;
    if (showErrorToast) {
      uni.showToast({ title: "推荐加载失败", icon: "none" });
    }
  } finally {
    isLoadingRecommendations.value = false;
  }
};

const refreshPage = async () => {
  if (!sessionReady.value) return;

  favoritePendingIds.value = [];
  intentPendingIds.value = [];
  navigatingPostId.value = null;
  recommendedPosts.value = [];
  recommendationLoadFailed.value = false;
  isLoadingRecommendations.value = false;
  emptyStateBirdSrc.value = searchEmptyBirdSrc;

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
  await loadRecommendedPosts();
};

const search = async () => {
  if (!queryTrim.value || isSearching.value) return;
  triggerHaptic("tap");
  hasSearched.value = true;
  isSearching.value = true;

  try {
    const result = await listPosts({ search: queryTrim.value });
    searchResults.value = normalizePostList(result);
  } catch (error) {
    searchResults.value = [];
    triggerHaptic("error");
    uni.showToast({ title: "搜索失败", icon: "none" });
  } finally {
    isSearching.value = false;
  }
};

const refreshCurrentList = async () => {
  if (queryTrim.value) {
    await search();
    return;
  }

  await loadRecommendedPosts();
};

const clearSearch = async () => {
  searchQuery.value = "";
  hasSearched.value = false;
  isSearching.value = false;
  searchResults.value = [];
  emptyStateBirdSrc.value = searchEmptyBirdSrc;
  await loadRecommendedPosts();
};

const setSearchFocused = (value) => {
  isSearchFocused.value = value;
};

const handleEmptyBirdError = (event) => {
  console.warn("Search empty-state image failed to load", event);
  emptyStateBirdSrc.value = teacherRoleBirdSrc;
};

const selectHotTag = (tag) => {
  searchQuery.value = tag;
  triggerHaptic("tap");
  search();
};

const formatFreezeDeadline = (value) => {
  if (!value) return "未知时间";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知时间";
  return date.toLocaleString("zh-CN");
};

const buildDisplayPost = (post) => ({
  ...post,
  author_role_text: role.value === "teacher" ? "家长/学生" : "老师",
  score_label: role.value === "teacher" ? "活跃度" : "平台推荐度",
  score: role.value === "teacher" ? post.author_exposure_score : post.author_total_score,
});

const isFavorited = (postId) => favoriteIds.value.includes(postId);

const primaryButtonText = (post) => {
  if (demoAccountsReadOnly.value && post.author_is_demo) return "仅供浏览";
  if (post.viewer_intent_status === "pending") return "已发起联系";
  if (post.viewer_intent_status === "frozen") return "等待当前合作结束";
  if (post.viewer_intent_status === "selected") return "已进入合作流程";
  if (isTeacherFrozen.value) return "账号冻结中";
  return "发起联系";
};

const canSubmitIntent = (post) => !post.viewer_intent_status && !(demoAccountsReadOnly.value && post.author_is_demo);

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

  if (!(await ensurePrivacyConsent("phone"))) {
    triggerHaptic("warning");
    return;
  }

  triggerHaptic("tap");
  updatePendingIds(intentPendingIds, post.id, true);
  try {
    await createHireIntent(post.id);
    triggerHaptic("success");
    uni.showToast({ title: "已发起联系", icon: "success" });
    await refreshCurrentList();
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
  background: var(--brand-page-end-soft);
}

.guest-wrap,
.content-wrap {
  padding: 32rpx 24rpx 48rpx;
}

.search-header {
  padding: 28rpx 24rpx 24rpx;
  background: #ffffff;
  border-bottom: 1rpx solid rgba(var(--brand-primary-rgb), 0.14);
}

.search-box {
  display: flex;
  align-items: center;
  gap: 16rpx;
  padding: 16rpx 20rpx;
  border-radius: 20rpx;
  background: #ffffff;
  border: 2rpx solid var(--brand-surface-strong);
}

.search-box--focused {
  border-color: var(--brand-primary-strong);
  background: #fdfbff;
  box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12);
}

.search-input {
  flex: 1;
  min-width: 0;
  font-size: 28rpx;
  color: #3b0764;
}

.clear-btn {
  color: var(--brand-primary-strong);
  font-size: 24rpx;
}

.search-btn {
  width: 100%;
  margin-top: 20rpx;
  padding: 20rpx 24rpx;
  border-radius: 18rpx;
  background: var(--brand-primary-strong);
  color: #ffffff;
  font-size: 28rpx;
}

.panel,
.result-card {
  padding: 32rpx;
  border-radius: 24rpx;
  background: #ffffff;
}

.intro-panel {
  margin-top: 28rpx;
}

.empty-panel {
  text-align: center;
}

.recommend-section {
  margin-top: 32rpx;
}

.search-empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 44rpx 28rpx 40rpx;
}

.empty-bird {
  width: 292rpx;
  height: 292rpx;
  display: block;
  margin-bottom: 8rpx;
}

.empty-state-title {
  max-width: 20em;
}

.empty-state-text {
  margin-top: 12rpx;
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
  margin-top: 12rpx;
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
  background: rgba(var(--brand-primary-rgb), 0.1);
  color: var(--brand-primary-deep);
  font-size: 22rpx;
  font-weight: 600;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 24rpx;
}

.tag-btn {
  padding: 10rpx 20rpx;
  border-radius: 9999rpx;
  background: rgba(var(--brand-primary-rgb), 0.08);
  border: 1rpx solid rgba(var(--brand-primary-rgb), 0.08);
  color: var(--brand-primary-deep);
  font-size: 22rpx;
  font-weight: 600;
}

.tag-btn.active {
  background: rgba(var(--brand-primary-rgb), 0.16);
}

.primary-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20rpx 24rpx;
  border-radius: 18rpx;
  font-size: 28rpx;
  background: var(--brand-primary-strong);
  color: #ffffff;
}

.retry-btn {
  margin-top: 24rpx;
}

.result-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-bottom: 22rpx;
}

.results-list {
  display: flex;
  flex-direction: column;
  gap: 24rpx;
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
  margin-top: 24rpx;
}

.skeleton-tag {
  width: 132rpx;
  height: 48rpx;
  border-radius: 9999rpx;
}

.content-line {
  margin-top: 24rpx;
  height: 30rpx;
}

.content-line.short {
  width: 72%;
}

.skeleton-actions {
  display: flex;
  gap: 12rpx;
  margin-top: 28rpx;
}

.skeleton-btn {
  flex: 1;
  height: 84rpx;
  border-radius: 18rpx;
}
</style>
