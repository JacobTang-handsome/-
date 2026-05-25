<template>
  <AppLoadingScreen
    v-if="!sessionReady"
    message="加载中..."
    subtitle="正在准备搜索数据"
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
    </view>

    <template v-else>
      <view class="search-header">
        <view class="search-box" :class="{ 'search-box--focused': isSearchFocused }">
          <input
            v-model="searchQuery"
            class="search-input"
            :placeholder="role === 'teacher' ? '搜索家教需求关键词' : '搜索老师擅长科目或关键词'"
            confirm-type="search"
            @focus="setSearchFocused(true)"
            @blur="setSearchFocused(false)"
            @confirm="search"
          />
          <button v-if="searchQuery" class="clear-btn feedback-button" @click="clearSearch">清空</button>
        </view>

        <button
          class="search-btn feedback-button"
          :class="{ 'is-pending': isSearching, 'is-disabled': !canSearch || isSearching }"
          :disabled="!canSearch || isSearching"
          @click="search"
        >
          {{ isSearching ? "搜索中..." : "立即搜索" }}
        </button>

        <view class="region-filters">
          <input
            v-model="selectedCity"
            class="filter-input"
            placeholder="城市筛选，例如：深圳市"
            placeholder-style="color:#94a3b8;"
          />
          <input
            v-model="selectedDistrict"
            class="filter-input"
            placeholder="区县筛选，例如：南山区"
            placeholder-style="color:#94a3b8;"
          />
          <input
            v-model="selectedSubwayStation"
            class="filter-input"
            placeholder="地铁站筛选，例如：后海站"
            placeholder-style="color:#94a3b8;"
          />
        </view>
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
                <text class="result-count">优先展示最近可联系的帖子</text>
              </view>
              <text v-if="isLoadingRecommendations" class="result-status">正在刷新推荐...</text>
            </view>

            <view v-if="recommendedPosts.length === 0" class="panel empty-panel feedback-card">
              <text class="panel-title">暂时还没有推荐老师</text>
              <text class="panel-text">
                {{ recommendationLoadFailed ? "推荐加载失败，请稍后再试。" : "等老师发布后，这里会优先展示匹配度更高的老师。" }}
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
                :post="post"
                :primary-text="primaryButtonText(post)"
                :favorited="isFavorited(post.id)"
                :favorite-pending="isFavoritePending(post.id)"
                :intent-pending="isIntentPending(post.id)"
                :disabled="isActionDisabled(post.id)"
                compact
                @select="openDetail(post.id, $event)"
                @favorite="toggleFavorite(post.id)"
                @intent="submitIntent(post)"
              />
            </view>
          </view>
        </template>

        <view v-else-if="!hasSearched" class="panel empty-panel feedback-card">
          <text class="panel-title">准备搜索 “{{ queryTrim }}”</text>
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

          <view v-if="searchResults.length === 0" class="panel empty-panel feedback-card">
            <text class="panel-title">暂时没有找到匹配内容</text>
            <text class="panel-text">可以换个关键词，或者调整城市、区县、地铁站筛选试试。</text>
          </view>

          <view v-else class="results-list" :class="{ dimmed: isSearching }">
            <PostFeedbackCard
              v-for="post in searchResults"
              :key="post.id"
              :post="post"
              :primary-text="primaryButtonText(post)"
              :favorited="isFavorited(post.id)"
              :favorite-pending="isFavoritePending(post.id)"
              :intent-pending="isIntentPending(post.id)"
              :disabled="isActionDisabled(post.id)"
              compact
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
import { ensurePrivacyConsent } from "@/utils/privacy-consent";
import { stageSharedTransition } from "@/utils/shared-transition";

const session = useSessionStore();
const searchQuery = ref("");
const selectedCity = ref("");
const selectedDistrict = ref("");
const selectedSubwayStation = ref("");
const isSearchFocused = ref(false);
const hasSearched = ref(false);
const isSearching = ref(false);
const searchResults = ref([]);
const recommendedPosts = ref([]);
const isLoadingRecommendations = ref(false);
const recommendationLoadFailed = ref(false);
const favoritePendingIds = ref([]);
const intentPendingIds = ref([]);

const hotTags = ["数学", "英语", "初中辅导", "高中辅导", "作业辅导", "一对一"];

const sessionReady = computed(() => session.state.initialized);
const queryTrim = computed(() => (searchQuery.value || "").trim());
const canSearch = computed(() => !!queryTrim.value);
const favoriteIds = computed(() => session.state.favoritePostIds || []);
const isGuest = computed(() => session.state.isGuest);
const role = computed(() => session.state.role);
const isEmployer = computed(() => role.value === "employer");
const platformSettings = computed(() => session.state.platformSettings || {});
const guestEnabled = computed(() => !!platformSettings.value.enable_guest_mode);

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
const isActionDisabled = (postId) => isFavoritePending(postId) || isIntentPending(postId);
const normalizePostList = (payload) => (Array.isArray(payload) ? payload : payload?.results || []);
const isFavorited = (postId) => favoriteIds.value.includes(postId);

async function loadRecommendedPosts({ showErrorToast = false } = {}) {
  if (isGuest.value || !isEmployer.value) {
    recommendedPosts.value = [];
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
}

async function refreshPage() {
  if (isGuest.value) {
    hasSearched.value = false;
    searchResults.value = [];
    recommendedPosts.value = [];
    return;
  }
  await session.loadFavoritePostIds();
  await loadRecommendedPosts();
}

async function search() {
  if (!queryTrim.value || isSearching.value) return;
  hasSearched.value = true;
  isSearching.value = true;
  triggerHaptic("tap");

  try {
    const result = await listPosts({
      search: queryTrim.value,
      city: selectedCity.value.trim(),
      district: selectedDistrict.value.trim(),
      subway_station: selectedSubwayStation.value.trim(),
    });
    searchResults.value = normalizePostList(result);
  } catch (error) {
    searchResults.value = [];
    uni.showToast({ title: "搜索失败", icon: "none" });
  } finally {
    isSearching.value = false;
  }
}

async function clearSearch() {
  searchQuery.value = "";
  hasSearched.value = false;
  searchResults.value = [];
  await loadRecommendedPosts();
}

function selectHotTag(tag) {
  searchQuery.value = tag;
  search();
}

function setSearchFocused(value) {
  isSearchFocused.value = value;
}

function primaryButtonText(post) {
  if (post.viewer_intent_status === "pending") return "已发起联系";
  if (post.viewer_intent_status === "selected") return "已进入合作流程";
  if (post.viewer_intent_status === "frozen") return "等待当前合作结束";
  return "发起联系";
}

async function toggleFavorite(postId) {
  if (isActionDisabled(postId)) return;
  updatePendingIds(favoritePendingIds, postId, true);
  triggerHaptic("tap");
  try {
    if (isFavorited(postId)) {
      const result = await listFavorites();
      const rows = Array.isArray(result) ? result : result.results || [];
      const favorite = rows.find((item) => item.post === postId);
      if (favorite) {
        await deleteFavorite(favorite.id);
      }
      session.removeFavoritePostId(postId);
      uni.showToast({ title: "已取消收藏", icon: "success" });
    } else {
      await createFavorite(postId);
      session.addFavoritePostId(postId);
      uni.showToast({ title: "收藏成功", icon: "success" });
    }
  } catch (error) {
    uni.showToast({ title: "收藏失败", icon: "none" });
  } finally {
    updatePendingIds(favoritePendingIds, postId, false);
  }
}

async function submitIntent(post) {
  if (isActionDisabled(post.id) || post.viewer_intent_status) return;
  if (!(await ensurePrivacyConsent("phone"))) return;
  updatePendingIds(intentPendingIds, post.id, true);
  triggerHaptic("tap");
  try {
    await createHireIntent(post.id);
    uni.showToast({ title: "已发起联系", icon: "success" });
    if (queryTrim.value) {
      await search();
    } else {
      await loadRecommendedPosts();
    }
  } catch (error) {
    uni.showToast({ title: error?.message || "申请失败", icon: "none" });
  } finally {
    updatePendingIds(intentPendingIds, post.id, false);
  }
}

function openDetail(postId, eventPayload = null) {
  const transitionId = eventPayload?.transitionSource
    ? stageSharedTransition({
        kind: "post-to-detail",
        route: "/pages/post/detail",
        source: eventPayload.transitionSource,
        meta: { postId },
      })
    : "";
  const query = transitionId ? `&transitionId=${encodeURIComponent(transitionId)}` : "";
  uni.navigateTo({ url: `/pages/post/detail?id=${postId}${query}` });
}

function goLogin() {
  uni.navigateTo({ url: "/pages/login/index" });
}
</script>

<style scoped>
.page { min-height: 100vh; background: var(--brand-page-end-soft); }
.guest-wrap, .content-wrap { padding: 32rpx 24rpx 48rpx; }
.search-header { padding: 28rpx 24rpx 24rpx; background: #ffffff; border-bottom: 1rpx solid rgba(var(--brand-primary-rgb), 0.14); }
.search-box { display: flex; align-items: center; gap: 16rpx; padding: 16rpx 20rpx; border-radius: 20rpx; background: #ffffff; border: 2rpx solid var(--brand-surface-strong); }
.search-box--focused { border-color: var(--brand-primary-strong); background: #fdfbff; box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12); }
.search-input { flex: 1; min-width: 0; font-size: 28rpx; color: #3b0764; }
.clear-btn { color: var(--brand-primary-strong); font-size: 24rpx; }
.search-btn { width: 100%; margin-top: 20rpx; padding: 20rpx 24rpx; border-radius: 18rpx; background: var(--brand-primary-strong); color: #ffffff; font-size: 28rpx; }
.region-filters { display: grid; grid-template-columns: 1fr; gap: 12rpx; margin-top: 16rpx; }
.filter-input { width: 100%; min-height: 84rpx; box-sizing: border-box; padding: 18rpx 20rpx; border-radius: 18rpx; background: #ffffff; border: 2rpx solid var(--brand-surface-strong); font-size: 25rpx; color: #24104f; }
.panel, .result-card { padding: 32rpx; border-radius: 24rpx; background: #ffffff; }
.empty-panel { text-align: center; }
.recommend-section { margin-top: 32rpx; }
.panel-title, .result-title { display: block; font-size: 30rpx; font-weight: 700; color: #2e1065; }
.panel-text, .result-count { display: block; margin-top: 12rpx; font-size: 24rpx; line-height: 1.7; color: #6b7280; }
.result-status { display: inline-flex; align-items: center; justify-content: center; padding: 10rpx 16rpx; border-radius: 9999rpx; background: rgba(var(--brand-primary-rgb), 0.1); color: var(--brand-primary-deep); font-size: 22rpx; font-weight: 600; }
.tags { display: flex; flex-wrap: wrap; gap: 12rpx; margin-top: 24rpx; }
.tag-btn { padding: 10rpx 20rpx; border-radius: 9999rpx; background: rgba(var(--brand-primary-rgb), 0.08); border: 1rpx solid rgba(var(--brand-primary-rgb), 0.08); color: var(--brand-primary-deep); font-size: 22rpx; font-weight: 600; }
.primary-btn { display: flex; align-items: center; justify-content: center; padding: 20rpx 24rpx; border-radius: 18rpx; font-size: 28rpx; background: var(--brand-primary-strong); color: #ffffff; }
.retry-btn { margin-top: 24rpx; }
.result-head { display: flex; align-items: center; justify-content: space-between; gap: 16rpx; margin-bottom: 22rpx; }
.results-list { display: flex; flex-direction: column; gap: 24rpx; }
.results-list.dimmed { opacity: 0.82; }
</style>
