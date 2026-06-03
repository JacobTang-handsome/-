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

const legacyMessageTitles = {
  "Post submitted for review": "帖子已提交审核",
  "Post status updated": "帖子状态已更新",
  "Post published": "帖子已发布",
  "Post resubmitted for review": "帖子已重新提交审核",
  "Post updated": "帖子已更新",
  "Post disabled": "帖子已下架",
  "Resume updated": "简历已更新",
  "Resume saved": "简历已保存",
  "Publisher deposit paid": "发布方押金已支付",
  "Please pay your deposit": "请支付押金",
  "Contact details unlocked": "联系方式已解锁",
  "Received a new application": "收到新的申请",
  "Order confirmation started": "订单确认已开始",
  "Order completed": "订单已完成",
  "Please confirm order result": "请确认订单结果",
  "Counterparty marked order failed": "对方标记订单失败",
  "Order has been reported": "订单已被举报",
  "Order feedback submitted": "订单反馈已提交",
  "Report approved": "举报已通过",
  "Referral reward pending": "邀请奖励待审核",
  "Referral reward available": "邀请奖励已到账",
  "Freeze streak cleared": "冻结记录已清除",
};

const translateLegacyContent = (content = "") => {
  if (!content) return content;
  let text = String(content);
  text = text.replace(/^Your post "(.+)" has been submitted for moderation\.$/, "你的帖子《$1》已提交审核，请等待平台处理。");
  text = text.replace(/^Your post "(.+)" is now active\.$/, "你的帖子《$1》现在已上架。");
  text = text.replace(/^Your post "(.+)" is now inactive\.$/, "你的帖子《$1》现在已下架。");
  text = text.replace(/^Your post "(.+)" is now live\.$/, "你的帖子《$1》已发布，现在会正常展示。");
  text = text.replace(/^Your post "(.+)" has been updated and is waiting for review again\.$/, "你的帖子《$1》已更新，并重新进入审核。");
  text = text.replace(/^Your post "(.+)" has been updated successfully\.$/, "你的帖子《$1》已更新成功。");
  text = text.replace(/^Your post "(.+)" has been taken offline\.$/, "你的帖子《$1》已下架。");
  text = text.replace(/^Your post "(.+)" received a new candidate\.$/, "你的帖子《$1》收到了新的候选人申请。");
  text = text.replace(/^Your application for (.+) was selected\. Please wait for the publisher deposit\.$/, "你申请的《$1》已被选中，请等待发布方支付押金。");
  text = text.replace(/^Your referral reward of (.+) yuan is pending review\.$/, "你的邀请奖励 $1 元正在等待审核。");
  text = text.replace(/^Referral reward (.+) yuan is now available\.$/, "邀请奖励 $1 元已到账。");

  const exactMap = {
    "Your teacher resume has been updated.": "你的老师简历已更新。",
    "Your teacher resume has been saved.": "你的老师简历已保存。",
    "Your deposit has been paid through WeChat Pay. Please wait for the candidate deposit.": "你的押金已通过微信支付完成，请等待候选人支付押金。",
    "The publisher deposit has been paid. Please pay your deposit to unlock contact details.": "发布方已支付押金，请支付你的押金以解锁联系方式。",
    "Both deposits have been paid. You can now negotiate with the candidate.": "双方押金均已支付，你现在可以和候选人协商。",
    "Your deposit has been paid and both sides can now see contact details.": "你的押金已支付，双方现在都可以查看联系方式。",
    "Both sides confirmed success. The publisher deposit has been refunded.": "双方已确认成功，发布方押金已发起退款。",
    "Both sides confirmed success. Your deposit has been converted to the platform information fee.": "双方已确认成功，你的押金已转为平台信息服务费。",
    "The counterparty confirmed success. Please confirm the result soon.": "对方已确认订单成功，请尽快确认结果。",
    "The counterparty marked this order as failed. You can confirm failure or report within 2 days.": "对方已将此订单标记为失败，你可以在 2 天内确认失败或提交举报。",
    "The counterparty reported this order during the cooling period.": "对方已在冷静期内举报此订单。",
    "The counterparty submitted feedback for this order.": "对方已提交此订单的反馈。",
    "The report was approved. Your deposit has been refunded and the bounty has been issued.": "举报已通过，你的押金已发起退款，奖励已发放。",
    "You completed a real order. The failure streak and freeze state have been cleared.": "你已完成真实订单，失败记录和冻结状态已清除。",
  };
  return exactMap[text] || text;
};

const normalizeMessageDisplay = (message) => ({
  ...message,
  title: legacyMessageTitles[message?.title] || message?.title,
  content: translateLegacyContent(message?.content),
});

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
    const list = Array.isArray(result) ? result : result.results || [];
    messages.value = list.map(normalizeMessageDisplay);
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
