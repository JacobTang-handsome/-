<template>
  <view class="posts-page">
    <view class="top-actions">
      <button class="primary-btn feedback-button" @click="navigateToCreate">发布新帖子</button>
      <button class="ghost-btn feedback-button" @click="goToMatches">查看合作进度</button>
    </view>

    <view v-if="loading" class="posts-list">
      <view v-for="n in 3" :key="n" class="post-item feedback-card feedback-skeleton">
        <view class="skeleton-line title-line feedback-skeleton-block"></view>
        <view class="skeleton-line subtitle-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line short feedback-skeleton-block"></view>
        <view class="skeleton-actions">
          <view class="skeleton-btn feedback-skeleton-block"></view>
          <view class="skeleton-btn feedback-skeleton-block"></view>
          <view class="skeleton-btn feedback-skeleton-block"></view>
        </view>
      </view>
    </view>

    <view v-else-if="posts.length === 0" class="state-box feedback-card">
      <text class="state-title">还没有发布的帖子</text>
      <text class="state-subtitle">{{ loadError || "你可以从这里创建第一条帖子。" }}</text>
      <button class="primary-btn feedback-button" @click="navigateToCreate">去发布</button>
    </view>

    <view v-else class="posts-list">
      <view
        v-for="post in posts"
        :key="post.id"
        class="post-item feedback-card"
        :class="{ 'is-pending': pendingPostIds.includes(post.id) }"
      >
        <view class="item-head">
          <view>
            <text class="post-title">{{ post.subject || "未命名帖子" }}</text>
            <text class="post-type">{{ post.post_type_display || post.post_type || "帖子" }}</text>
          </view>
          <view class="status-stack">
            <text class="audit-status" :class="auditStatusClass(post)">
              {{ auditStatusText(post) }}
            </text>
            <text class="post-status" :class="{ inactive: !post.is_active }">
              {{ post.is_active ? "进行中" : "已停用" }}
            </text>
          </view>
        </view>

        <text class="post-content">{{ post.content || "暂无内容" }}</text>

        <view class="meta-list">
          <text class="meta-item">发布活跃度：{{ formatScore(post.author_exposure_score) }}</text>
          <text class="meta-item">成交率：{{ formatPercent(post.author_success_rate) }}</text>
          <text class="meta-item">课时费：￥{{ formatFee(post.unlock_fee) }}</text>
          <text class="meta-item">发布时间：{{ formatDate(post.created_at) }}</text>
        </view>

        <view class="action-row">
          <button class="ghost-btn small feedback-button" :disabled="pendingPostIds.includes(post.id)" @click="editPost(post.id)">
            编辑
          </button>
          <button
            class="warn-btn small feedback-button"
            :class="{ 'is-pending': pendingPostIds.includes(post.id), 'is-disabled': pendingPostIds.includes(post.id) }"
            :disabled="pendingPostIds.includes(post.id)"
            @click="togglePostStatus(post.id, post.is_active)"
          >
            {{ pendingPostIds.includes(post.id) ? "处理中..." : post.is_active ? "停用" : "启用" }}
          </button>
          <button
            class="danger-btn small feedback-button"
            :class="{ 'is-pending': pendingPostIds.includes(post.id), 'is-disabled': pendingPostIds.includes(post.id) }"
            :disabled="pendingPostIds.includes(post.id)"
            @click="deletePost(post.id)"
          >
            {{ pendingPostIds.includes(post.id) ? "处理中..." : "删除" }}
          </button>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { onShow } from "@dcloudio/uni-app";
import { ref } from "vue";

import { deactivatePost, listMyPosts, togglePostActive } from "@/api/posts";
import { triggerHaptic } from "@/utils/haptics";

const posts = ref([]);
const loading = ref(true);
const loadError = ref("");
const pendingPostIds = ref([]);

onShow(async () => {
  await loadPosts();
});

const loadPosts = async () => {
  loading.value = true;
  loadError.value = "";
  try {
    const result = await listMyPosts();
    posts.value = Array.isArray(result) ? result : result.results || [];
  } catch (error) {
    posts.value = [];
    loadError.value = "无法连接后端，请先启动 Django 服务。";
  } finally {
    loading.value = false;
  }
};

const setPending = (id, active) => {
  if (active) {
    if (!pendingPostIds.value.includes(id)) {
      pendingPostIds.value = [...pendingPostIds.value, id];
    }
    return;
  }
  pendingPostIds.value = pendingPostIds.value.filter((item) => item !== id);
};

const formatDate = (dateStr) => {
  if (!dateStr) return "未知";
  const date = new Date(dateStr);
  if (Number.isNaN(date.getTime())) return "未知";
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

const formatPercent = (value) => {
  const percent = Number(value);
  return Number.isFinite(percent) ? `${percent.toFixed(0)}%` : "0%";
};

const normalizeReviewStatus = (post) => post?.review_status || (post?.is_audited === false ? "pending_review" : "approved");

const auditStatusText = (post) => {
  const status = normalizeReviewStatus(post);
  if (status === "approved") return "已通过";
  if (status === "rejected" || status === "removed") return "未通过";
  return "正在审核";
};

const auditStatusClass = (post) => {
  const status = normalizeReviewStatus(post);
  return {
    approved: status === "approved",
    rejected: status === "rejected" || status === "removed",
    pending: status !== "approved" && status !== "rejected" && status !== "removed",
  };
};

const navigateToCreate = () => {
  triggerHaptic("tap");
  uni.navigateTo({ url: "/packageProfile/posts-edit" });
};

const goToMatches = () => {
  triggerHaptic("tap");
  uni.navigateTo({ url: "/packageProfile/matches" });
};

const editPost = (postId) => {
  if (pendingPostIds.value.includes(postId)) return;
  triggerHaptic("tap");
  uni.navigateTo({ url: `/packageProfile/posts-edit?id=${postId}` });
};

const togglePostStatus = async (postId, isActive) => {
  if (pendingPostIds.value.includes(postId)) return;
  const post = posts.value.find((item) => item.id === postId);
  if (!isActive && normalizeReviewStatus(post) !== "approved") {
    uni.showToast({
      title: auditStatusText(post) === "正在审核" ? "审核通过后才能启用" : "未通过审核，无法启用",
      icon: "none",
    });
    return;
  }
  triggerHaptic("tap");
  setPending(postId, true);
  try {
    await togglePostActive(postId);
    triggerHaptic("success");
    uni.showToast({ title: isActive ? "已停用" : "已启用", icon: "success" });
    await loadPosts();
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: "操作失败", icon: "none" });
  } finally {
    setPending(postId, false);
  }
};

const deletePost = (postId) => {
  if (pendingPostIds.value.includes(postId)) return;
  uni.showModal({
    title: "删除帖子",
    content: "确认删除这条帖子吗？",
    success: async (res) => {
      if (!res.confirm) return;
      setPending(postId, true);
      try {
        triggerHaptic("tap");
        await deactivatePost(postId);
        triggerHaptic("success");
        uni.showToast({ title: "删除成功", icon: "success" });
        await loadPosts();
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: "删除失败", icon: "none" });
      } finally {
        setPending(postId, false);
      }
    },
  });
};
</script>

<style scoped>
.posts-page { min-height: 100vh; padding: 24rpx; box-sizing: border-box; background: #ffffff; }
.top-actions { display: flex; gap: 12rpx; margin-bottom: 20rpx; }
.state-box { display: flex; flex-direction: column; align-items: center; gap: 18rpx; padding: 60rpx 32rpx; border-radius: 24rpx; background: #ffffff; text-align: center; }
.state-title { font-size: 30rpx; font-weight: 600; color: #2e1065; }
.state-subtitle { font-size: 24rpx; line-height: 1.6; color: #6b7280; }
.posts-list { display: flex; flex-direction: column; gap: 20rpx; }
.post-item { padding: 28rpx; border-radius: 24rpx; background: #ffffff; }
.item-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16rpx; }
.post-title { display: block; font-size: 30rpx; font-weight: 600; color: #2e1065; }
.post-type { display: block; margin-top: 8rpx; font-size: 22rpx; color: var(--brand-primary-strong); }
.status-stack { display: flex; flex-direction: column; align-items: flex-end; gap: 8rpx; flex-shrink: 0; }
.audit-status { padding: 8rpx 16rpx; border-radius: 9999rpx; font-size: 22rpx; font-weight: 600; }
.audit-status.approved { background: #ecfdf5; color: #047857; }
.audit-status.pending { background: #fff7ed; color: #c2410c; }
.audit-status.rejected { background: #fff1f2; color: #be123c; }
.post-status { padding: 8rpx 16rpx; border-radius: 9999rpx; background: var(--brand-surface-strong); color: var(--brand-primary-deep); font-size: 22rpx; }
.post-status.inactive { background: rgba(var(--brand-primary-rgb), 0.16); color: var(--brand-primary-strong); }
.post-content { display: block; margin-top: 18rpx; font-size: 26rpx; line-height: 1.6; color: #374151; }
.meta-list { display: flex; flex-direction: column; gap: 8rpx; margin-top: 18rpx; }
.meta-item { font-size: 24rpx; color: #6b7280; }
.action-row { display: flex; gap: 12rpx; margin-top: 20rpx; }
.primary-btn, .ghost-btn, .warn-btn, .danger-btn { display: flex; align-items: center; justify-content: center; padding: 18rpx 20rpx; border-radius: 18rpx; font-size: 24rpx; }
.small { flex: 1; }
.primary-btn { background: var(--brand-primary-strong); color: #fff; }
.ghost-btn { flex: 1; background: var(--brand-surface); color: var(--brand-primary-strong); }
.warn-btn { background: var(--brand-surface-strong); color: var(--brand-primary-deep); }
.danger-btn { background: #fff1f2; color: #be123c; }
.skeleton-line, .skeleton-btn { border-radius: 18rpx; }
.title-line { width: 52%; height: 42rpx; }
.subtitle-line { width: 28%; height: 28rpx; margin-top: 16rpx; }
.content-line { margin-top: 18rpx; height: 30rpx; }
.content-line.short { width: 74%; }
.skeleton-actions { display: flex; gap: 12rpx; margin-top: 24rpx; }
.skeleton-btn { flex: 1; height: 80rpx; }
</style>
