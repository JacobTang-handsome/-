<template>
  <view class="page">
    <view class="hero-card feedback-card">
      <text class="hero-title">合作进度</text>
      <text class="hero-subtitle">在这里查看联系意向、付款进度、联系方式释放、72小时保障和投诉处理。</text>
    </view>

    <view v-if="showFreezeBanner" class="freeze-banner feedback-card">
      <text class="freeze-title">账号处于临时限制中</text>
      <text class="freeze-text">限制至 {{ freezeUntilText }}。当前不能发起新的联系，但已有合作流程仍可继续处理。</text>
    </view>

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

    <view v-if="loading" class="list-wrap">
      <view v-for="n in 3" :key="n" class="card feedback-card feedback-skeleton">
        <view class="skeleton-line title-line feedback-skeleton-block"></view>
        <view class="skeleton-line subtitle-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line short feedback-skeleton-block"></view>
      </view>
    </view>

    <template v-else>
      <view v-if="isIntentTab" class="list-wrap">
        <view v-if="currentIntents.length === 0" class="state-box feedback-card">
          <text class="state-title">{{ intentEmptyTitle }}</text>
          <text class="state-subtitle">{{ intentEmptySubtitle }}</text>
        </view>

        <view v-for="intent in currentIntents" :key="`${intent.contactScope}-${intent.id}`" class="card feedback-card intent-card">
          <view class="row-between intent-head">
            <view class="title-wrap intent-title-wrap">
              <text class="card-title">{{ intent.post_detail?.subject || "未命名帖子" }}</text>
              <text class="card-subtitle">
                {{ intent.contactScope === "received" ? "联系方" : "发布方" }}：
                {{ intent.contactScope === "received" ? displayUserName(intent.candidate_user_detail) : displayUserName(intent.publisher_user_detail) }}
              </text>
            </view>
            <text class="status-chip">{{ formatIntentStatus(intent.status) }}</text>
          </view>

          <view class="meta-group">
            <text class="meta-text">类型：{{ intent.contactScope === "received" ? "收到的联系" : "发起的联系" }}</text>
            <text class="meta-text">提交时间：{{ formatDateTime(intent.created_at) }}</text>
          </view>
          <view class="progress-block">
            <text class="progress-label">当前进度：{{ getIntentProgress(intent) }}</text>
            <text class="hint-text">{{ getIntentHint(intent) }}</text>
          </view>

          <view v-if="intent.contactScope === 'received' && intent.status === 'pending'" class="action-row">
            <button
              class="primary-btn small feedback-button"
              :class="{ 'is-pending': pendingIntentIds.includes(intent.id), 'is-disabled': pendingIntentIds.includes(intent.id) }"
              :disabled="pendingIntentIds.includes(intent.id)"
              @click="handleIntent(intent, 'select')"
            >
              {{ pendingIntentIds.includes(intent.id) ? "处理中..." : "确认并进入合作" }}
            </button>
            <button
              class="ghost-btn small feedback-button"
              :class="{ 'is-disabled': pendingIntentIds.includes(intent.id) }"
              :disabled="pendingIntentIds.includes(intent.id)"
              @click="handleIntent(intent, 'reject')"
            >
              拒绝
            </button>
          </view>

          <view v-else-if="intent.contactScope === 'sent' && ['pending', 'frozen'].includes(intent.status)" class="action-row">
            <button
              class="ghost-btn small feedback-button"
              :class="{ 'is-pending': pendingIntentIds.includes(intent.id), 'is-disabled': pendingIntentIds.includes(intent.id) }"
              :disabled="pendingIntentIds.includes(intent.id)"
              @click="handleIntent(intent, 'withdraw')"
            >
              {{ pendingIntentIds.includes(intent.id) ? "处理中..." : "撤回" }}
            </button>
          </view>

          <view v-else-if="intent.order_id" class="action-row">
            <button class="primary-btn small feedback-button" @click="openOrderDetail(intent.order_id)">进入合作流程</button>
          </view>
        </view>
      </view>

      <view v-else-if="activeTab === 'orders'" class="list-wrap">
        <view v-if="orders.length === 0" class="state-box feedback-card">
          <text class="state-title">你还没有合作记录</text>
          <text class="state-subtitle">双方确认联系后，系统会自动创建合作流程。</text>
        </view>

        <view
          v-for="order in decoratedOrders"
          :key="order.id"
          class="card feedback-card intent-card"
          :class="{ 'intent-card--unread': order.isUnread }"
        >
          <view class="row-between intent-head">
            <view class="title-wrap intent-title-wrap">
              <text class="card-title">{{ order.title }}</text>
              <text class="card-subtitle">{{ order.current_user_role === "publisher" ? "你是信息发布方" : "你是浏览联系方" }}</text>
            </view>
            <text class="status-chip strong">{{ order.status_tag }}</text>
          </view>

          <view class="meta-group">
            <text class="meta-text">对方：{{ getCounterpartyName(order) }}</text>
            <text class="meta-text">提交时间：{{ formatDateTime(order.created_at) }}</text>
            <text v-if="order.payment_remaining_seconds > 0" class="meta-text">48小时付款期剩余：{{ formatRemainingSeconds(order.payment_remaining_seconds) }}</text>
            <text v-if="order.protection_remaining_seconds > 0" class="meta-text">72小时联系保障剩余：{{ formatRemainingSeconds(order.protection_remaining_seconds) }}</text>
          </view>
          <view class="progress-block">
            <text class="progress-label">当前进度：{{ order.display_status }}</text>
            <text class="hint-text">{{ order.next_action_text }}</text>
          </view>

          <view class="action-row">
            <button class="primary-btn small feedback-button" @click="openOrderDetail(order.id)">进入合作流程</button>
          </view>
        </view>
      </view>

      <view v-else class="list-wrap">
        <view v-if="walletLedgers.length === 0" class="state-box feedback-card">
          <text class="state-title">你还没有资金流水</text>
          <text class="state-subtitle">防欺诈保证金、退款、信息服务费和奖励都会显示在这里。</text>
        </view>

        <view v-for="ledger in walletLedgers" :key="ledger.id" class="card feedback-card">
          <view class="row-between">
            <text class="card-title">{{ formatLedgerType(ledger.entry_type) }}</text>
            <text class="amount-text">¥{{ formatMoney(ledger.amount) }}</text>
          </view>
          <text class="meta-text">{{ ledger.description || "暂无说明" }}</text>
          <text class="meta-text">时间：{{ formatDateTime(ledger.created_at) }}</text>
        </view>
      </view>
    </template>

    <view v-if="loadError && !loading" class="error-box feedback-card">
      <text class="error-text">{{ loadError }}</text>
    </view>
  </view>
</template>

<script setup>
import { computed, ref } from "vue";
import { onShow } from "@dcloudio/uni-app";

import { listHireIntents, listMatchOrders, listWalletLedgers, rejectHireIntent, selectHireIntent, withdrawHireIntent } from "@/api/transactions";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";
import { displayUserName, formatDateTime, formatMoney, formatRemainingSeconds, getCounterpartyName, normalizeRows } from "@/utils/match-order";
import { getOrderNoticeUserKey, isOrderUnread } from "@/utils/order-notice";

const session = useSessionStore();
const loading = ref(true);
const loadError = ref("");
const activeTab = ref("received");
const switchingTab = ref("");
const receivedIntents = ref([]);
const sentIntents = ref([]);
const orders = ref([]);
const walletLedgers = ref([]);
const pendingIntentIds = ref([]);
const orderNoticeUserKey = computed(() => getOrderNoticeUserKey(session.state.me));

const role = computed(() => session.state.role || "teacher");
const showFreezeBanner = computed(() => role.value === "teacher" && session.state.isTemporarilyFrozen);
const freezeUntilText = computed(() => {
  if (!session.state.freezeUntil) return "未知";
  const date = new Date(session.state.freezeUntil);
  return Number.isNaN(date.getTime()) ? "未知" : date.toLocaleString("zh-CN");
});

const tabs = [
  { label: "收到的联系", value: "received" },
  { label: "发起的联系", value: "sent" },
  { label: "合作流程", value: "orders" },
  { label: "资金流水", value: "wallet" },
];

const normalizedReceivedIntents = computed(() =>
  receivedIntents.value
    .map((intent) => ({ ...intent, contactScope: "received" }))
    .sort((left, right) => new Date(right.created_at || 0).getTime() - new Date(left.created_at || 0).getTime())
);

const normalizedSentIntents = computed(() =>
  sentIntents.value
    .map((intent) => ({ ...intent, contactScope: "sent" }))
    .sort((left, right) => new Date(right.created_at || 0).getTime() - new Date(left.created_at || 0).getTime())
);

const isIntentTab = computed(() => ["received", "sent"].includes(activeTab.value));
const currentIntents = computed(() => (activeTab.value === "sent" ? normalizedSentIntents.value : normalizedReceivedIntents.value));
const decoratedOrders = computed(() => (
  orders.value.map((order) => ({
    ...order,
    isUnread: isOrderUnread(order, orderNoticeUserKey.value),
  }))
));
const intentEmptyTitle = computed(() => (activeTab.value === "sent" ? "你还没有发起的联系" : "你还没有收到的联系"));
const intentEmptySubtitle = computed(() =>
  activeTab.value === "sent"
    ? "你主动发起的联系意向会显示在这里。"
    : "其他人发给你的联系意向会显示在这里。"
);

onShow(async () => {
  await loadAll();
});

async function loadAll() {
  loading.value = true;
  loadError.value = "";
  try {
    const [receivedRes, sentRes, orderRes, walletRes] = await Promise.all([
      listHireIntents({ scope: "received" }),
      listHireIntents({ scope: "sent" }),
      listMatchOrders(),
      listWalletLedgers(),
    ]);
    receivedIntents.value = normalizeRows(receivedRes);
    sentIntents.value = normalizeRows(sentRes);
    orders.value = normalizeRows(orderRes);
    walletLedgers.value = normalizeRows(walletRes);
  } catch (error) {
    loadError.value = "合作数据加载失败，请确认后端服务和登录状态正常。";
  } finally {
    loading.value = false;
  }
}

function switchTab(value) {
  if (switchingTab.value || activeTab.value === value) return;
  triggerHaptic("tap");
  switchingTab.value = value;
  activeTab.value = value;
  setTimeout(() => {
    switchingTab.value = "";
  }, 180);
}

function formatIntentStatus(status) {
  return {
    pending: "待处理",
    selected: "已选中",
    rejected: "已拒绝",
    withdrawn: "已撤回",
    frozen: "联系处理中",
    closed_due_to_other_success: "因其他合作成功已关闭",
  }[status] || status || "未知";
}

function getIntentProgress(intent) {
  if (intent.order_id) return "已进入合作流程";
  if (intent.contactScope === "received" && intent.status === "pending") return "等待你处理";
  if (intent.contactScope === "sent" && intent.status === "pending") return "等待发布方处理";
  if (intent.status === "frozen") return "当前帖子已有合作流程进行中";
  return formatIntentStatus(intent.status);
}

function getIntentHint(intent) {
  if (intent.order_id) return "已选中并进入合作流程，点击可查看完整付款顺序、联系方式释放和保障状态。";
  if (intent.contactScope === "received" && intent.status === "pending") return "你处理后，系统才会决定是否进入合作流程。";
  if (intent.contactScope === "sent" && intent.status === "pending") return "等待发布方决定是否继续，未进入流程前不会要求付款。";
  if (intent.status === "frozen") return "这条联系当前无法继续推进，请等待已有合作流程结束。";
  return "当前联系状态已更新。";
}

async function handleIntent(intent, action) {
  if (pendingIntentIds.value.includes(intent.id)) return;
  const actionMap = {
    select: { fn: selectHireIntent, success: "已进入合作流程" },
    reject: { fn: rejectHireIntent, success: "已拒绝" },
    withdraw: { fn: withdrawHireIntent, success: "已撤回" },
  };
  const current = actionMap[action];
  if (!current) return;

  triggerHaptic("tap");
  pendingIntentIds.value = [...pendingIntentIds.value, intent.id];
  try {
    await current.fn(intent.id);
    triggerHaptic("success");
    uni.showToast({ title: current.success, icon: "success" });
    await loadAll();
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error.message || "操作失败", icon: "none" });
  } finally {
    pendingIntentIds.value = pendingIntentIds.value.filter((item) => item !== intent.id);
  }
}

function openOrderDetail(orderId) {
  triggerHaptic("tap");
  uni.navigateTo({
    url: `/packageProfile/match-order-detail?orderId=${orderId}`,
  });
}

function formatLedgerType(type) {
  return {
    publisher_deposit_lock: "发布方防欺诈保证金冻结",
    candidate_deposit_lock: "联系方防欺诈保证金冻结",
    publisher_deposit_refund: "发布方防欺诈保证金退回",
    candidate_deposit_refund: "联系方防欺诈保证金退回",
    candidate_deposit_burn: "信息服务费扣除",
    platform_info_fee_income: "平台信息服务费收入",
    report_bounty_reward: "举报奖励",
    platform_penalty_income: "平台违规扣款收入",
    manual_adjustment: "人工调账",
  }[type] || type || "流水";
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 20rpx;
  box-sizing: border-box;
  background:
    radial-gradient(circle at top, rgba(var(--brand-primary-rgb), 0.12), transparent 34%),
    linear-gradient(180deg, var(--brand-surface) 0%, #ffffff 42%);
}

.hero-card,
.card,
.state-box,
.error-box {
  padding: 28rpx;
  border-radius: 28rpx;
  background: #ffffff;
  border: 1rpx solid #efe7ff;
  box-shadow: 0 12rpx 30rpx rgba(126, 105, 171, 0.08);
}

.hero-title,
.card-title,
.state-title {
  display: block;
  color: #2e1065;
  font-size: 32rpx;
  font-weight: 700;
}

.hero-subtitle,
.card-subtitle,
.state-subtitle,
.freeze-text,
.meta-text,
.hint-text,
.error-text {
  display: block;
  color: #7c6f98;
  font-size: 24rpx;
  line-height: 1.7;
}

.freeze-banner {
  margin: 16rpx 0 18rpx;
  padding: 24rpx 28rpx;
  border-radius: 28rpx;
  background: #fff7ed;
  border: 1rpx solid #ffedd5;
  box-shadow: 0 12rpx 28rpx rgba(240, 171, 0, 0.08);
}

.freeze-title {
  display: block;
  margin-bottom: 8rpx;
  color: #9a3412;
  font-size: 28rpx;
  font-weight: 700;
}

.tab-row {
  display: flex;
  gap: 12rpx;
  margin: 20rpx 0;
  align-items: center;
}

.tab-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 82rpx;
  border-radius: 24rpx;
  background: #f4edff;
  color: #9b72e8;
  border: 1rpx solid #eadfff;
  font-size: 26rpx;
  font-weight: 600;
  text-align: center;
  box-shadow: none;
}

.tab-btn.active {
  background: #9f76f0;
  color: #ffffff;
  border: 1rpx solid #9f76f0;
  box-shadow: 0 8rpx 18rpx rgba(159, 118, 240, 0.18);
}

.list-wrap {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

.state-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 160rpx;
  text-align: center;
}

.state-title,
.state-subtitle {
  text-align: center;
}

.row-between {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16rpx;
}

.intent-card {
  padding: 30rpx 30rpx 28rpx;
}

.intent-card--unread {
  background: #fff4f4;
  border-color: #ffd9d9;
  box-shadow: 0 12rpx 30rpx rgba(239, 68, 68, 0.08);
}

.intent-head {
  margin-bottom: 14rpx;
}

.title-wrap {
  flex: 1;
  min-width: 0;
}

.intent-title-wrap .card-subtitle {
  margin-top: 10rpx;
}

.status-chip {
  flex-shrink: 0;
  padding: 10rpx 18rpx;
  border-radius: 999rpx;
  background: #f4edff;
  color: #9f76f0;
  border: 1rpx solid #eadfff;
  font-size: 22rpx;
  font-weight: 600;
}

.status-chip.strong {
  background: #f3ecff;
}

.progress-label {
  display: block;
  color: #2e1065;
  font-size: 28rpx;
  font-weight: 700;
}

.meta-group {
  display: flex;
  flex-direction: column;
  gap: 6rpx;
}

.progress-block {
  margin-top: 18rpx;
  padding-top: 18rpx;
  border-top: 1rpx solid #f1eaff;
}

.progress-block .hint-text {
  margin-top: 10rpx;
  color: #7c6f98;
}

.hint-text {
  margin-top: 8rpx;
  color: #7c6f98;
}

.meta-text + .meta-text {
  margin-top: 6rpx;
}

.action-row {
  display: flex;
  gap: 16rpx;
  margin-top: 20rpx;
  align-items: center;
}

.small {
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 34rpx;
  height: 74rpx;
  border-radius: 999rpx;
  font-size: 24rpx;
  font-weight: 600;
  text-align: center;
  line-height: 1;
}

.primary-btn {
  background: #9f76f0;
  color: #ffffff;
  border: 1rpx solid #9f76f0;
  box-shadow: 0 12rpx 26rpx rgba(159, 118, 240, 0.2);
}

.ghost-btn {
  background: #f4edff;
  color: #9f76f0;
  border: 1rpx solid #eadfff;
  box-shadow: 0 10rpx 22rpx rgba(167, 139, 250, 0.08);
}

.feedback-skeleton {
  min-height: 220rpx;
}

.feedback-skeleton-block {
  border-radius: 999rpx;
  background: linear-gradient(90deg, #f3f0ff 0%, #ebe4ff 50%, #f3f0ff 100%);
}

.skeleton-line {
  height: 28rpx;
  margin-top: 18rpx;
}

.title-line {
  width: 48%;
  height: 34rpx;
  margin-top: 0;
}

.subtitle-line {
  width: 66%;
}

.content-line {
  width: 100%;
}

.content-line.short {
  width: 72%;
}

.amount-text {
  color: #7f43f5;
  font-size: 30rpx;
  font-weight: 700;
}
</style>
