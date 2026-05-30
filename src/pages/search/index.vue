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

        <view class="filter-bar">
          <button class="filter-tab feedback-button" :class="{ active: activeFilterPanel === 'sort' }" @click="toggleFilterPanel('sort')">
            {{ selectedSortLabel }} <text class="tab-arrow">{{ activeFilterPanel === 'sort' ? '⌃' : '⌄' }}</text>
          </button>
          <button class="filter-tab feedback-button" :class="{ active: activeFilterPanel === 'method' || selectedTeachingMethod }" @click="toggleFilterPanel('method')">
            {{ selectedTeachingMethodLabel }} <text class="tab-arrow">{{ activeFilterPanel === 'method' ? '⌃' : '⌄' }}</text>
          </button>
          <button class="filter-tab feedback-button" :class="{ active: activeFilterPanel === 'price' || hasPriceFilter }" @click="toggleFilterPanel('price')">
            {{ priceFilterLabel }} <text class="tab-arrow">{{ activeFilterPanel === 'price' ? '⌃' : '⌄' }}</text>
          </button>
          <button class="filter-tab feedback-button" :class="{ active: activeFilterPanel === 'more' || hasMoreFilters }" @click="toggleFilterPanel('more')">
            更多筛选 <text class="tab-arrow">{{ activeFilterPanel === 'more' ? '⌃' : '⌄' }}</text>
          </button>
        </view>

        <view v-if="activeFilterPanel" class="filter-panel">
          <view v-if="activeFilterPanel === 'sort'" class="option-list">
            <button
              v-for="item in sortOptions"
              :key="item.value"
              class="option-btn feedback-button"
              :class="{ active: selectedOrdering === item.value }"
              @click="selectOrdering(item.value)"
            >
              {{ item.label }}
            </button>
          </view>

          <view v-else-if="activeFilterPanel === 'method'" class="option-list">
            <button
              v-for="item in teachingMethodOptions"
              :key="item.value"
              class="option-btn feedback-button"
              :class="{ active: selectedTeachingMethod === item.value }"
              @click="selectTeachingMethod(item.value)"
            >
              {{ item.label }}
            </button>
          </view>

          <view v-else-if="activeFilterPanel === 'price'" class="price-filter-row">
            <input v-model="minPrice" class="filter-input" type="number" placeholder="最低课时费" placeholder-style="color:#94a3b8;" />
            <text class="price-separator">-</text>
            <input v-model="maxPrice" class="filter-input" type="number" placeholder="最高课时费" placeholder-style="color:#94a3b8;" />
            <button class="panel-action feedback-button" @click="applyFilters">确定</button>
          </view>

          <view v-else class="more-panel more-panel--split">
            <view class="more-sidebar">
              <button
                v-for="item in visibleMoreFilterCategories"
                :key="item.value"
                class="more-side-item feedback-button"
                :class="{ active: activeMoreCategory === item.value }"
                @click="selectMoreCategory(item.value)"
              >
                {{ item.label }}
              </button>
            </view>

            <view class="more-content">
              <view v-if="activeMoreCategory === 'gender'" class="more-content-section">
                <text class="filter-section-title">性别</text>
                <view class="chip-grid">
                  <button v-for="item in genderOptions" :key="item.value" class="filter-chip feedback-button" :class="{ active: selectedGender === item.value }" @click="selectGender(item.value)">
                    {{ item.label }}
                  </button>
                </view>
              </view>

              <view v-else-if="activeMoreCategory === 'location'" class="more-content-section">
                <text class="filter-section-title">城市</text>
                <view class="chip-grid">
                  <button v-for="item in locationMatchOptions" :key="item.value" class="filter-chip feedback-button" :class="{ active: selectedLocationMatch === item.value }" @click="selectLocationMatch(item.value)">
                    {{ item.label }}
                  </button>
                </view>
                <view class="location-inputs">
                  <input v-model="selectedCity" class="filter-input" placeholder="城市，如深圳市" placeholder-style="color:#94a3b8;" />
                  <input v-model="selectedDistrict" class="filter-input" placeholder="区县，如南山区" placeholder-style="color:#94a3b8;" />
                  <input v-model="selectedSubwayStation" class="filter-input" placeholder="地铁站，可选" placeholder-style="color:#94a3b8;" />
                </view>
              </view>

              <view v-else-if="activeMoreCategory === 'verified'" class="more-content-section">
                <text class="filter-section-title">是否认证</text>
                <view class="chip-grid">
                  <button class="filter-chip feedback-button" :class="{ active: verifiedOnly === '' }" @click="selectVerified('')">不限</button>
                  <button class="filter-chip feedback-button" :class="{ active: verifiedOnly === '1' }" @click="selectVerified('1')">只看认证</button>
                </view>
              </view>

              <view v-else class="more-content-section">
                <text class="filter-section-title">科目筛选</text>
                <view class="subject-groups">
                  <view v-for="group in subjectGroups" :key="group.level" class="subject-group subject-group--stacked">
                    <text class="subject-level">{{ group.level }}</text>
                    <view class="subject-options">
                      <button v-for="item in group.items" :key="getSubjectFilterKey(group.level, item)" class="filter-chip feedback-button" :class="{ active: selectedSubject === getSubjectFilterKey(group.level, item) }" @click="selectSubject(group.level, item)">
                        {{ item }}
                      </button>
                    </view>
                  </view>
                </view>
              </view>
            </view>

            <view class="more-actions">
              <button class="panel-action secondary feedback-button" @click="resetFilters">清空</button>
              <button class="panel-action feedback-button" @click="applyFilters">完成</button>
            </view>
          </view>
        </view>
      </view>
      <view v-if="activeFilterPanel" class="filter-mask" @click="closeFilterPanel"></view>

      <view class="content-wrap">
        <template v-if="!hasSearched && !queryTrim">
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
const selectedOrdering = ref("orders_desc");
const selectedTeachingMethod = ref("");
const minPrice = ref("");
const maxPrice = ref("");
const selectedGender = ref("");
const selectedLocationMatch = ref("");
const verifiedOnly = ref("");
const selectedSubject = ref("");
const activeFilterPanel = ref("");
const activeMoreCategory = ref("gender");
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
const sortOptions = [
  { label: "推荐排序", value: "orders_desc" },
  { label: "综合评分高", value: "rating_desc" },
  { label: "订单成交率高", value: "success_rate_desc" },
  { label: "价格从低到高", value: "price_asc" },
  { label: "价格从高到低", value: "price_desc" },
  { label: "发布时间最新", value: "newest" },
];
const teachingMethodOptions = [
  { label: "不限", value: "" },
  { label: "线上", value: "online" },
  { label: "线下", value: "offline" },
];
const genderOptions = [
  { label: "不限", value: "" },
  { label: "男", value: "male" },
  { label: "女", value: "female" },
];
const locationMatchOptions = [
  { label: "不限", value: "" },
  { label: "同城", value: "same_city" },
  { label: "同区", value: "same_district" },
];
const moreFilterCategories = [
  { label: "性别", value: "gender" },
  { label: "城市", value: "location" },
  { label: "是否认证", value: "verified", employerOnly: true },
  { label: "科目筛选", value: "subject" },
];
const subjectGroups = [
  { level: "小学", items: ["语文", "数学", "英语", "科学"] },
  { level: "初中", items: ["语文", "数学", "英语", "物理", "化学", "生物", "地理", "历史", "政治"] },
  { level: "高中", items: ["语文", "数学", "英语", "物理", "化学", "生物", "地理", "历史", "政治", "技术"] },
  { level: "语言", items: ["语言学习"] },
];

const sessionReady = computed(() => session.state.initialized);
const queryTrim = computed(() => (searchQuery.value || "").trim());
const hasPriceFilter = computed(() => !!minPrice.value || !!maxPrice.value);
const hasMoreFilters = computed(
  () =>
    !!selectedGender.value ||
    !!selectedLocationMatch.value ||
    !!selectedCity.value ||
    !!selectedDistrict.value ||
    !!selectedSubwayStation.value ||
    !!verifiedOnly.value ||
    !!selectedSubject.value
);
const hasActiveFilters = computed(
  () =>
    selectedOrdering.value !== "orders_desc" ||
    !!selectedTeachingMethod.value ||
    hasPriceFilter.value ||
    hasMoreFilters.value
);
const canSearch = computed(() => !!queryTrim.value || hasActiveFilters.value);
const favoriteIds = computed(() => session.state.favoritePostIds || []);
const isGuest = computed(() => session.state.isGuest);
const role = computed(() => session.state.role);
const isEmployer = computed(() => role.value === "employer");
const platformSettings = computed(() => session.state.platformSettings || {});
const guestEnabled = computed(() => false);
const visibleMoreFilterCategories = computed(() =>
  moreFilterCategories.filter((item) => !item.employerOnly || isEmployer.value)
);
const selectedSortLabel = computed(() => {
  const labels = {
    orders_desc: "推荐排序",
    rating_desc: "评分高",
    success_rate_desc: "成交率",
    price_asc: "价格低",
    price_desc: "价格高",
    newest: "最新发布",
  };
  return labels[selectedOrdering.value] || "推荐排序";
});
const selectedTeachingMethodLabel = computed(
  () => teachingMethodOptions.find((item) => item.value === selectedTeachingMethod.value)?.label || "上课方式"
);
const priceFilterLabel = computed(() => {
  if (!hasPriceFilter.value) return "价格";
  if (minPrice.value && maxPrice.value) return `¥${minPrice.value}-${maxPrice.value}`;
  if (minPrice.value) return `¥${minPrice.value}+`;
  return `≤¥${maxPrice.value}`;
});
const selectedSubjectFilter = computed(() => {
  for (const group of subjectGroups) {
    const item = group.items.find((subject) => getSubjectFilterKey(group.level, subject) === selectedSubject.value);
    if (item) {
      return {
        level: group.level,
        subject: item,
        taggedSubject: group.level === "语言" ? item : `${group.level}${item}`,
      };
    }
  }
  return null;
});
const selectedSubjectSearchValue = computed(() => {
  const item = selectedSubjectFilter.value;
  if (!item) return "";
  return isEmployer.value ? item.subject : item.taggedSubject;
});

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
    uni.reLaunch({ url: "/pages/onboarding/identity" });
    hasSearched.value = false;
    searchResults.value = [];
    recommendedPosts.value = [];
    return;
  }
  await session.loadFavoritePostIds();
  await loadRecommendedPosts();
}

async function search() {
  if ((!queryTrim.value && !hasActiveFilters.value) || isSearching.value) return;
  hasSearched.value = true;
  isSearching.value = true;
  triggerHaptic("tap");

  try {
    const result = await listPosts({
      search: queryTrim.value,
      ordering: selectedOrdering.value,
      teaching_method: selectedTeachingMethod.value,
      min_price: normalizeNumberFilter(minPrice.value),
      max_price: normalizeNumberFilter(maxPrice.value),
      gender: selectedGender.value,
      verified: isEmployer.value ? verifiedOnly.value : "",
      subject: selectedSubjectSearchValue.value,
      city: selectedCity.value.trim(),
      district: selectedLocationMatch.value === "same_city" ? "" : selectedDistrict.value.trim(),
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

function normalizeNumberFilter(value) {
  const text = `${value || ""}`.trim();
  if (!text) return "";
  const amount = Number(text);
  return Number.isFinite(amount) && amount >= 0 ? amount : "";
}

function toggleFilterPanel(panel) {
  activeFilterPanel.value = activeFilterPanel.value === panel ? "" : panel;
  if (activeFilterPanel.value === "more") {
    const currentVisible = visibleMoreFilterCategories.value.some((item) => item.value === activeMoreCategory.value);
    if (!currentVisible) {
      activeMoreCategory.value = visibleMoreFilterCategories.value[0]?.value || "gender";
    }
  }
}

function closeFilterPanel() {
  activeFilterPanel.value = "";
}

function selectOrdering(value) {
  selectedOrdering.value = value;
  activeFilterPanel.value = "";
  applyFilters();
}

function selectTeachingMethod(value) {
  selectedTeachingMethod.value = value;
  activeFilterPanel.value = "";
  applyFilters();
}

function selectGender(value) {
  selectedGender.value = value;
}

function selectLocationMatch(value) {
  selectedLocationMatch.value = value;
  if (value === "same_city") {
    selectedDistrict.value = "";
  }
}

function selectVerified(value) {
  verifiedOnly.value = value;
}

function getSubjectFilterKey(level, subject) {
  return level === "语言" ? subject : `${level}${subject}`;
}

function selectSubject(level, subject) {
  const key = getSubjectFilterKey(level, subject);
  selectedSubject.value = selectedSubject.value === key ? "" : key;
}

function selectMoreCategory(value) {
  activeMoreCategory.value = value;
}

function resetFilters() {
  selectedOrdering.value = "orders_desc";
  selectedTeachingMethod.value = "";
  minPrice.value = "";
  maxPrice.value = "";
  selectedGender.value = "";
  selectedLocationMatch.value = "";
  selectedCity.value = "";
  selectedDistrict.value = "";
  selectedSubwayStation.value = "";
  verifiedOnly.value = "";
  selectedSubject.value = "";
  activeFilterPanel.value = "";
  if (hasSearched.value) {
    if (!queryTrim.value) {
      hasSearched.value = false;
      searchResults.value = [];
      loadRecommendedPosts();
      return;
    }
    search();
  }
}

function applyFilters() {
  activeFilterPanel.value = "";
  search();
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
  uni.navigateTo({ url: "/pages/onboarding/identity" });
}
</script>

<style scoped>
.page { min-height: 100vh; background: var(--brand-page-end-soft); }
.guest-wrap, .content-wrap { padding: 32rpx 24rpx 48rpx; }
.search-header { position: relative; z-index: 20; padding: 28rpx 24rpx 24rpx; background: #ffffff; border-bottom: 1rpx solid rgba(var(--brand-primary-rgb), 0.14); }
.search-box { display: flex; align-items: center; gap: 16rpx; padding: 16rpx 20rpx; border-radius: 20rpx; background: #ffffff; border: 2rpx solid var(--brand-surface-strong); }
.search-box--focused { border-color: var(--brand-primary-strong); background: #fdfbff; box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12); }
.search-input { flex: 1; min-width: 0; font-size: 28rpx; color: #3b0764; }
.clear-btn { color: var(--brand-primary-strong); font-size: 24rpx; }
.search-btn { width: 100%; margin-top: 20rpx; padding: 20rpx 24rpx; border-radius: 18rpx; background: var(--brand-primary-strong); color: #ffffff; font-size: 28rpx; }
.filter-bar { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10rpx; margin-top: 18rpx; }
.filter-tab { display: flex; align-items: center; justify-content: center; min-height: 74rpx; padding: 0 8rpx; border-radius: 16rpx; background: #ffffff; border: 1rpx solid #e5e7eb; color: #111827; font-size: 24rpx; font-weight: 700; line-height: 1.2; }
.filter-tab.active { color: var(--brand-primary-strong); border-color: rgba(var(--brand-primary-rgb), 0.32); background: rgba(var(--brand-primary-rgb), 0.08); }
.tab-arrow { margin-left: 4rpx; font-size: 22rpx; }
.filter-mask { position: fixed; left: 0; right: 0; top: 0; bottom: 0; z-index: 10; background: rgba(15, 23, 42, 0.08); }
.filter-panel { position: absolute; left: 12rpx; right: 12rpx; top: 100%; z-index: 30; max-height: 72vh; overflow-y: auto; border-radius: 0 0 20rpx 20rpx; background: #ffffff; box-shadow: 0 20rpx 48rpx rgba(15, 23, 42, 0.14); }
.option-list { display: flex; flex-direction: column; }
.option-list, .price-filter-row { padding-left: 28rpx; padding-right: 28rpx; }
.option-grid { display: grid; grid-template-columns: 1fr; gap: 0; }
.option-grid--two, .option-grid--three { grid-template-columns: 1fr; }
.option-btn { display: flex; align-items: center; justify-content: flex-start; min-height: 112rpx; padding: 0; border-radius: 0; border-bottom: 1rpx solid #eef2f7; background: #ffffff; color: #111827; font-size: 32rpx; font-weight: 600; text-align: left; }
.option-btn.active { color: var(--brand-primary-strong); }
.subject-btn { display: flex; align-items: center; justify-content: center; min-height: 60rpx; padding: 0 16rpx; border-radius: 14rpx; background: #f8fafc; color: #334155; font-size: 24rpx; font-weight: 600; }
.subject-btn.active { background: rgba(var(--brand-primary-rgb), 0.12); color: var(--brand-primary-strong); }
.price-filter-row { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 12rpx; padding: 28rpx 12rpx; }
.price-filter-row .panel-action { grid-column: 1 / -1; }
.price-separator { color: #94a3b8; font-size: 26rpx; }
.more-panel, .filter-section { display: flex; flex-direction: column; gap: 16rpx; }
.more-panel { padding: 24rpx 0; }
.more-panel--split { display: grid; grid-template-columns: 176rpx minmax(0, 1fr); grid-template-rows: minmax(520rpx, 1fr) 112rpx; gap: 0; padding: 0; max-height: 72vh; overflow: hidden; }
.more-sidebar { display: flex; flex-direction: column; background: #f4f6fa; overflow-y: auto; }
.more-side-item { display: flex; align-items: center; justify-content: center; min-height: 108rpx; padding: 0 12rpx; color: #111827; font-size: 26rpx; font-weight: 600; background: transparent; border-radius: 0; line-height: 1.25; }
.more-side-item.active { color: var(--brand-primary-strong); background: #ffffff; font-weight: 800; }
.more-content { min-height: 0; padding: 28rpx 24rpx; overflow-y: auto; background: #ffffff; }
.more-content-section { display: flex; flex-direction: column; gap: 22rpx; }
.chip-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16rpx; }
.filter-chip { display: flex; align-items: center; justify-content: center; min-height: 72rpx; padding: 0 16rpx; border-radius: 10rpx; background: #f7f8fb; color: #111827; font-size: 24rpx; font-weight: 600; }
.filter-chip.active { color: var(--brand-primary-strong); background: rgba(var(--brand-primary-rgb), 0.1); }
.more-actions { grid-column: 1 / -1; display: grid; grid-template-columns: 1fr 1fr; gap: 18rpx; align-items: center; padding: 18rpx 24rpx; background: #ffffff; border-top: 1rpx solid #eef2f7; box-shadow: 0 -8rpx 24rpx rgba(15, 23, 42, 0.05); }
.filter-section { padding-bottom: 20rpx; border-bottom: 1rpx solid #f1f5f9; }
.filter-section-title { color: #111827; font-size: 26rpx; font-weight: 800; }
.location-inputs { display: grid; grid-template-columns: 1fr; gap: 12rpx; }
.subject-groups { display: flex; flex-direction: column; gap: 16rpx; }
.subject-group { display: grid; grid-template-columns: 112rpx 1fr; gap: 12rpx; align-items: start; }
.subject-group--stacked { display: flex; flex-direction: column; gap: 12rpx; }
.subject-level { padding-top: 14rpx; color: #64748b; font-size: 24rpx; font-weight: 700; }
.subject-group--stacked .subject-level { padding-top: 0; color: #111827; font-size: 26rpx; font-weight: 800; }
.subject-options { display: flex; flex-wrap: wrap; gap: 10rpx; }
.subject-btn { min-height: 60rpx; }
.panel-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 14rpx; margin-top: 2rpx; }
.panel-action { display: flex; align-items: center; justify-content: center; min-height: 72rpx; border-radius: 16rpx; background: var(--brand-primary-strong); color: #ffffff; font-size: 26rpx; font-weight: 700; }
.panel-action.secondary { background: #f1f5f9; color: #334155; }
.filter-input { width: 100%; min-height: 76rpx; box-sizing: border-box; padding: 16rpx 18rpx; border-radius: 16rpx; background: #ffffff; border: 2rpx solid var(--brand-surface-strong); font-size: 25rpx; color: #24104f; transition: border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease; }
.filter-input--focused { border-color: var(--brand-primary-strong); background: #fdfbff; box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12); }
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
