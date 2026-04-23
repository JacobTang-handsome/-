<template>
  <view class="messages-page">
    <view class="tab-row">
      <button
        v-for="tab in tabs"
        :key="tab.value"
        class="tab-btn feedback-button"
        :class="{ active: activeTab === tab.value, 'is-pending': switchingTab === tab.value }"
        @click="switchTab(tab.value)"
      >
        {{ tab.label }}
      </button>
    </view>

    <view v-if="loading" class="messages-list">
      <view v-for="n in 4" :key="n" class="message-item feedback-card feedback-skeleton">
        <view class="skeleton-line title-line feedback-skeleton-block"></view>
        <view class="skeleton-line subtitle-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line short feedback-skeleton-block"></view>
      </view>
    </view>

    <view v-else-if="messages.length === 0" class="state-box feedback-card">
      <text class="state-title">暂无消息</text>
      <text class="state-subtitle">{{ loadError || "系统通知和用户消息会显示在这里。" }}</text>
    </view>

    <view v-else class="messages-list">
      <view
        v-for="message in messages"
        :key="message.id"
        class="message-item feedback-card is-pressable"
        :class="{ unread: !message.is_read, 'is-pending': markingIds.includes(message.id) }"
        @click="markAsRead(message)"
      >
        <view class="message-head">
          <view>
            <text class="message-title">{{ message.title || "消息通知" }}</text>
            <text class="message-from">{{ message.sender_name || message.message_type_display }}</text>
          </view>
          <text class="message-time">{{ formatDate(message.created_at) }}</text>
        </view>
        <text class="message-content">{{ message.content || "暂无内容" }}</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { listMessages, markMessageRead } from "@/api/interactions";
import { triggerHaptic } from "@/utils/haptics";

const tabs = [
  { label: "全部", value: "" },
  { label: "系统消息", value: "system" },
  { label: "用户消息", value: "user" },
];

const activeTab = ref("");
const switchingTab = ref("");
const messages = ref([]);
const loading = ref(true);
const loadError = ref("");
const markingIds = ref([]);

onMounted(async () => {
  await loadMessagesData();
});

const switchTab = async (value) => {
  if (switchingTab.value || activeTab.value === value) return;
  triggerHaptic("tap");
  switchingTab.value = value;
  activeTab.value = value;
  await loadMessagesData();
  switchingTab.value = "";
};

const loadMessagesData = async () => {
  loading.value = true;
  loadError.value = "";
  try {
    const result = await listMessages({ message_type: activeTab.value });
    messages.value = Array.isArray(result) ? result : result.results || [];
  } catch (error) {
    messages.value = [];
    loadError.value = "无法连接后端，请先启动 Django 服务。";
  } finally {
    loading.value = false;
  }
};

const formatDate = (dateStr) => {
  if (!dateStr) return "未知";
  const date = new Date(dateStr);
  if (Number.isNaN(date.getTime())) return "未知";
  return date.toLocaleString("zh-CN");
};

const setMarking = (id, active) => {
  if (active) {
    if (!markingIds.value.includes(id)) {
      markingIds.value = [...markingIds.value, id];
    }
    return;
  }
  markingIds.value = markingIds.value.filter((item) => item !== id);
};

const markAsRead = async (message) => {
  if (!message || message.is_read || markingIds.value.includes(message.id)) return;
  triggerHaptic("tap");
  setMarking(message.id, true);
  try {
    await markMessageRead(message.id);
    message.is_read = true;
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: "标记失败", icon: "none" });
  } finally {
    setMarking(message.id, false);
  }
};
</script>

<style scoped>
.messages-page { min-height: 100vh; padding: 24rpx; box-sizing: border-box; background: #ffffff; }
.tab-row { display: flex; gap: 16rpx; margin-bottom: 20rpx; }
.tab-btn { flex: 1; padding: 18rpx; border-radius: 18rpx; background: var(--brand-surface); color: var(--brand-primary-deep); font-size: 26rpx; }
.tab-btn.active { background: var(--brand-primary-strong); color: #fff; }
.state-box { display: flex; flex-direction: column; align-items: center; gap: 18rpx; padding: 60rpx 32rpx; border-radius: 24rpx; background: #ffffff; text-align: center; }
.state-title { font-size: 30rpx; font-weight: 600; color: #2e1065; }
.state-subtitle { font-size: 24rpx; line-height: 1.6; color: #6b7280; }
.messages-list { display: flex; flex-direction: column; gap: 20rpx; }
.message-item { padding: 24rpx; border-radius: 24rpx; background: #ffffff; }
.message-item.unread { box-shadow: inset 0 0 0 2rpx rgba(var(--brand-primary-rgb), 0.14); }
.message-head { display: flex; justify-content: space-between; gap: 16rpx; }
.message-title { display: block; font-size: 30rpx; font-weight: 600; color: #2e1065; }
.message-from { display: block; margin-top: 8rpx; font-size: 22rpx; color: #6b7280; }
.message-time { font-size: 22rpx; color: rgba(var(--brand-primary-rgb), 0.82); }
.message-content { display: block; margin-top: 16rpx; font-size: 26rpx; line-height: 1.6; color: #374151; }
.skeleton-line { border-radius: 18rpx; }
.title-line { width: 52%; height: 40rpx; }
.subtitle-line { width: 28%; height: 28rpx; margin-top: 16rpx; }
.content-line { margin-top: 18rpx; height: 30rpx; }
.content-line.short { width: 74%; }
</style>
