<template>
  <view class="page">
    <view v-if="loading" class="state-box">
      <text class="state-title">正在加载帖子详情...</text>
    </view>

    <view v-else-if="!post" class="state-box">
      <text class="state-title">帖子不存在或暂时不可查看</text>
      <text class="state-subtitle">请返回上一页后重新尝试。</text>
    </view>

    <template v-else>
      <view class="detail-card">
        <view class="top-row">
          <view class="title-wrap">
            <text class="title">{{ post.subject || "未命名帖子" }}</text>
            <view class="tags">
              <text class="tag">{{ formatPostType(post) }}</text>
              <text class="tag">意向 {{ post.active_candidate_count || 0 }}</text>
              <text class="tag">成交率 {{ formatPercent(post.author_success_rate) }}</text>
              <text v-if="post.author_is_demo" class="tag demo-tag">演示资料</text>
            </view>
          </view>

          <view class="price-wrap">
            <text class="price-label">课时价 / 信息费</text>
            <text class="price-value">¥{{ formatMoney(post.unlock_fee) }}</text>
          </view>
        </view>

        <view class="publisher-card">
          <view class="avatar">{{ (post.author_name || "匿").slice(0, 1) }}</view>
          <view class="publisher-copy">
            <text class="publisher-name">{{ post.author_name || "匿名用户" }}</text>
            <text class="publisher-meta">
              {{ post.author_role === "teacher" ? "老师" : "家长/学生" }} · 成交 {{ post.author_completed_order_count || 0 }} 单
            </text>
            <text class="publisher-meta">
              {{ post.author_role === "teacher" ? "平台推荐度" : "发布活跃度" }}
              {{ post.author_role === "teacher" ? formatScore(post.author_total_score) : formatScore(post.author_exposure_score) }}
            </text>
          </view>
        </view>

        <view class="section">
          <text class="section-title">完整内容</text>
          <text class="content">{{ post.content || "暂无正文内容" }}</text>
        </view>

        <view class="section">
          <text class="section-title">当前状态</text>
          <text class="status-text">{{ currentStatusText }}</text>
        </view>

        <view class="action-row">
          <button class="primary-btn" @click="submitIntent">{{ primaryButtonText }}</button>
          <button class="ghost-btn" :class="{ active: isFavorited(post.id) }" @click="toggleFavorite">
            {{ isFavorited(post.id) ? "已收藏" : "收藏" }}
          </button>
        </view>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed, ref } from "vue";
import { onLoad } from "@dcloudio/uni-app";

import { createFavorite, deleteFavorite, listFavorites } from "@/api/interactions";
import { getPost } from "@/api/posts";
import { createHireIntent } from "@/api/transactions";
import { useSessionStore } from "@/store/session";

const session = useSessionStore();
const loading = ref(true);
const post = ref(null);
const isTeacherFrozen = computed(
  () => session.state.role === "teacher" && session.state.isTemporarilyFrozen
);

onLoad(async (options) => {
  if (!options?.id) {
    loading.value = false;
    return;
  }
  await loadPost(Number(options.id));
});

const primaryButtonText = computed(() => {
  if (!post.value) return "处理中";
  if (post.value.author_is_demo) return "仅供浏览";
  if (post.value.viewer_intent_status === "pending") return "已发起联系";
  if (post.value.viewer_intent_status === "frozen") return "等待当前合作结束";
  if (post.value.viewer_intent_status === "selected") return "已进入合作流程";
  if (isTeacherFrozen.value) return "账号冻结中";
  return "发起联系";
});

const currentStatusText = computed(() => {
  if (!post.value) return "";
  if (post.value.author_is_demo) {
    return "这是演示资料，只用于测试展示，不会进入正式合作流程。";
  }
  if (post.value.viewer_intent_status === "selected") {
    return "你已经进入合作流程，接下来请去合作进度继续操作。";
  }
  if (post.value.viewer_intent_status === "frozen") {
    return "当前信息已有进行中的合作流程，你的联系申请正在排队等待。";
  }
  if (post.value.viewer_intent_status === "pending") {
    return "你已经发起联系，等待对方确认。";
  }
  if (isTeacherFrozen.value) {
    return `老师账号当前处于冻结期，冻结至 ${formatFreezeDeadline(session.state.freezeUntil)}。${session.state.freezeReason || "完成一单即可清零。"} `;
  }
  if (post.value.has_active_order) {
    return "当前信息已有进行中的合作流程，你现在发起联系会先进入等待状态。";
  }
  return "当前信息可以立即发起联系。";
});

const loadPost = async (id) => {
  loading.value = true;
  try {
    post.value = await getPost(id);
  } catch (error) {
    post.value = null;
    uni.showToast({ title: "详情加载失败", icon: "none" });
  } finally {
    loading.value = false;
  }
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

const isFavorited = (postId) => session.state.favoritePostIds.includes(postId);

const toggleFavorite = async () => {
  if (!post.value) return;
  try {
    if (isFavorited(post.value.id)) {
      const result = await listFavorites();
      const favorites = Array.isArray(result) ? result : result.results || [];
      const favorite = favorites.find((item) => item.post === post.value.id);
      if (favorite) {
        await deleteFavorite(favorite.id);
      }
      session.removeFavoritePostId(post.value.id);
      uni.showToast({ title: "已取消收藏", icon: "success" });
      return;
    }

    await createFavorite(post.value.id);
    session.addFavoritePostId(post.value.id);
    uni.showToast({ title: "收藏成功", icon: "success" });
  } catch (error) {
    uni.showToast({ title: "收藏失败", icon: "none" });
  }
};

const submitIntent = async () => {
  if (!post.value) return;
  if (post.value.author_is_demo) {
    uni.showToast({ title: "演示资料仅供浏览", icon: "none" });
    return;
  }
  if (post.value.viewer_intent_status) {
    uni.showToast({ title: primaryButtonText.value, icon: "none" });
    return;
  }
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

  try {
    await createHireIntent(post.value.id);
    uni.showToast({ title: "已发起联系", icon: "success" });
    await loadPost(post.value.id);
  } catch (error) {
    uni.showToast({ title: error.message || "申请失败，请稍后重试", icon: "none" });
  }
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background: linear-gradient(180deg, #faf5ff 0%, #ffffff 40%);
}

.detail-card,
.state-box {
  padding: 28rpx;
  border-radius: 28rpx;
  background: #ffffff;
  box-shadow: 0 12rpx 30rpx rgba(91, 33, 182, 0.08);
}

.state-title,
.section-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.state-subtitle,
.content,
.status-text {
  display: block;
  margin-top: 12rpx;
  font-size: 26rpx;
  line-height: 1.8;
  color: #5b5570;
}

.top-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20rpx;
}

.title-wrap {
  flex: 1;
}

.title {
  display: block;
  font-size: 36rpx;
  line-height: 1.45;
  font-weight: 700;
  color: #24104f;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 18rpx;
}

.tag {
  padding: 10rpx 18rpx;
  border-radius: 9999rpx;
  background: rgba(124, 58, 237, 0.1);
  color: #6d28d9;
  font-size: 22rpx;
}

.demo-tag {
  background: rgba(245, 158, 11, 0.12);
  color: #b45309;
}

.price-wrap {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8rpx;
}

.price-label {
  font-size: 20rpx;
  color: #8a7ca5;
}

.price-value {
  font-size: 36rpx;
  font-weight: 700;
  color: #6d28d9;
}

.publisher-card {
  display: flex;
  gap: 16rpx;
  margin-top: 24rpx;
  padding: 22rpx;
  border-radius: 22rpx;
  background: #faf5ff;
}

.avatar {
  width: 92rpx;
  height: 92rpx;
  border-radius: 9999rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #ede9fe, #ddd6fe);
  color: #6d28d9;
  font-size: 32rpx;
  font-weight: 700;
}

.publisher-copy {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.publisher-name {
  font-size: 28rpx;
  font-weight: 600;
  color: #2e1065;
}

.publisher-meta {
  font-size: 24rpx;
  color: #8a7ca5;
}

.section {
  margin-top: 24rpx;
}

.action-row {
  display: flex;
  gap: 12rpx;
  margin-top: 28rpx;
}

.primary-btn,
.ghost-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 22rpx 24rpx;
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
</style>
