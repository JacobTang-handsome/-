<template>
  <view class="page">
    <view class="hero-card">
      <text class="hero-title">合作进度</text>
      <text class="hero-subtitle">统一处理联系记录、合作流程、评价反馈与异常申诉。</text>
    </view>

    <view v-if="showFreezeBanner" class="freeze-banner">
      <text class="freeze-title">老师账号冻结中</text>
      <text class="freeze-text">
        冻结至 {{ freezeUntilText }}。当前不能发起新的联系，但已有合作流程仍可继续处理。
      </text>
    </view>

    <view class="tab-row">
      <button
        v-for="tab in tabs"
        :key="tab.value"
        class="tab-btn"
        :class="{ active: activeTab === tab.value }"
        @click="activeTab = tab.value"
      >
        {{ tab.label }}
      </button>
    </view>

    <view v-if="loading" class="state-box">
      <text class="state-title">正在加载合作数据...</text>
    </view>

    <template v-else>
      <view v-if="activeTab === 'received'" class="list-wrap">
        <view v-if="receivedIntents.length === 0" class="state-box">
          <text class="state-title">暂时还没有收到联系</text>
          <text class="state-subtitle">信息被浏览并提交后，这里会显示联系记录。</text>
        </view>

        <view v-for="intent in receivedIntents" :key="intent.id" class="card">
          <view class="row-between">
            <view>
              <text class="card-title">{{ intent.post_detail?.subject || "未命名帖子" }}</text>
              <text class="card-subtitle">联系方：{{ displayUserName(intent.candidate_user_detail) }}</text>
            </view>
            <text class="status-chip">{{ formatIntentStatus(intent.status) }}</text>
          </view>
          <text class="meta-text">提交时间：{{ formatDateTime(intent.created_at) }}</text>
          <text class="meta-text">当前方向：{{ intent.post_detail?.post_type_display || "帖子" }}</text>

          <view v-if="intent.status === 'pending'" class="action-row">
            <button class="primary-btn small" @click="handleIntent(intent, 'select')">确认并进入合作</button>
            <button class="ghost-btn small" @click="handleIntent(intent, 'reject')">拒绝</button>
          </view>

          <view v-else-if="intent.status === 'frozen'" class="inline-note">
            当前信息已有进行中的合作流程，这位用户正在等待处理。
          </view>
        </view>
      </view>

      <view v-else-if="activeTab === 'sent'" class="list-wrap">
        <view v-if="sentIntents.length === 0" class="state-box">
          <text class="state-title">你还没有发起联系</text>
          <text class="state-subtitle">
            {{ role === "teacher" ? "可以从首页或搜索页点击“发起联系”。" : "可以从首页或搜索页点击“发起联系”。" }}
          </text>
        </view>

        <view v-for="intent in sentIntents" :key="intent.id" class="card">
          <view class="row-between">
            <view>
              <text class="card-title">{{ intent.post_detail?.subject || "未命名帖子" }}</text>
              <text class="card-subtitle">发布者：{{ displayUserName(intent.publisher_user_detail) }}</text>
            </view>
            <text class="status-chip">{{ formatIntentStatus(intent.status) }}</text>
          </view>
          <text class="meta-text">提交时间：{{ formatDateTime(intent.created_at) }}</text>

          <view v-if="['pending', 'frozen'].includes(intent.status)" class="action-row">
            <button class="ghost-btn small" @click="handleIntent(intent, 'withdraw')">撤回</button>
          </view>
        </view>
      </view>

      <view v-else-if="activeTab === 'orders'" class="list-wrap">
        <view v-if="orders.length === 0" class="state-box">
          <text class="state-title">你还没有合作记录</text>
          <text class="state-subtitle">双方确认联系后，系统会自动创建合作流程。</text>
        </view>

        <view v-for="order in orders" :key="order.id" class="card">
          <view class="row-between">
            <view>
              <text class="card-title">{{ order.post_detail?.subject || "未命名帖子" }}</text>
              <text class="card-subtitle">{{ order.viewer_side === "publisher" ? "你是信息发布方" : "你是联系方" }}</text>
            </view>
            <text class="status-chip strong">{{ formatOrderStatus(order.status) }}</text>
          </view>

          <view class="info-grid">
            <text class="meta-text">对方：{{ counterpartyName(order) }}</text>
            <text class="meta-text">发布方保障金：¥{{ formatMoney(order.publisher_deposit_amount) }}</text>
            <text class="meta-text">联系方保障金：¥{{ formatMoney(order.candidate_deposit_amount) }}</text>
            <text class="meta-text">
              冷却截止：{{ order.cooling_off_until ? formatDateTime(order.cooling_off_until) : "暂无" }}
            </text>
          </view>

          <view v-if="order.contact_phone_visible" class="contact-box">
            <text class="contact-label">已解锁联系方式</text>
            <text class="contact-phone">{{ order.contact_phone_visible }}</text>
          </view>

          <view class="action-row wrap">
            <button v-if="canPayPublisherDeposit(order)" class="primary-btn small" @click="handleOrderAction(order, 'payPublisherDeposit')">
              支付发布方保障金
            </button>
            <button v-if="canPayCandidateDeposit(order)" class="primary-btn small" @click="handleOrderAction(order, 'payCandidateDeposit')">
              支付联系方保障金
            </button>
            <button v-if="canConfirmSuccess(order)" class="ghost-btn small" @click="handleOrderAction(order, 'confirmSuccess')">
              确认成交
            </button>
            <button v-if="canConfirmFail(order)" class="warn-btn small" @click="handleOrderAction(order, 'confirmFail')">
              协商失败
            </button>
            <button v-if="canReview(order)" class="ghost-btn small" @click="openReviewDialog(order)">
              写评价
            </button>
            <button v-if="canReport(order)" class="danger-btn small" @click="openReportDialog(order)">
              跳单举报
            </button>
          </view>
        </view>
      </view>

      <view v-else class="list-wrap">
        <view v-if="walletLedgers.length === 0" class="state-box">
          <text class="state-title">你还没有资金流水</text>
          <text class="state-subtitle">保障金、退款、信息费和反馈奖励都会显示在这里。</text>
        </view>

        <view v-for="ledger in walletLedgers" :key="ledger.id" class="card">
          <view class="row-between">
            <text class="card-title">{{ formatLedgerType(ledger.entry_type) }}</text>
            <text class="amount-text">¥{{ formatMoney(ledger.amount) }}</text>
          </view>
          <text class="meta-text">{{ ledger.description || "暂无说明" }}</text>
          <text class="meta-text">时间：{{ formatDateTime(ledger.created_at) }}</text>
        </view>
      </view>
    </template>

    <view v-if="loadError" class="error-box">
      <text class="error-text">{{ loadError }}</text>
    </view>
  </view>
</template>

<script setup>
import { computed, ref } from "vue";
import { onShow } from "@dcloudio/uni-app";

import {
  confirmOrderFail,
  confirmOrderSuccess,
  createReview,
  listHireIntents,
  listMatchOrders,
  listReviews,
  listWalletLedgers,
  payCandidateDeposit,
  payPublisherDeposit,
  rejectHireIntent,
  reportMatchOrder,
  selectHireIntent,
  withdrawHireIntent,
} from "@/api/transactions";
import { useSessionStore } from "@/store/session";

const session = useSessionStore();
const loading = ref(true);
const loadError = ref("");
const activeTab = ref("received");
const receivedIntents = ref([]);
const sentIntents = ref([]);
const orders = ref([]);
const reviews = ref([]);
const walletLedgers = ref([]);

const role = computed(() => session.state.role || "teacher");
const currentUserId = computed(() => session.state.me?.id);
const showFreezeBanner = computed(
  () => role.value === "teacher" && session.state.isTemporarilyFrozen
);
const freezeUntilText = computed(() => {
  if (!session.state.freezeUntil) return "未知";
  const date = new Date(session.state.freezeUntil);
  if (Number.isNaN(date.getTime())) return "未知";
  return date.toLocaleString("zh-CN");
});

const tabs = [
  { label: "收到的联系", value: "received" },
  { label: "我发起的联系", value: "sent" },
  { label: "合作流程", value: "orders" },
  { label: "资金流水", value: "wallet" },
];

onShow(async () => {
  await loadAll();
});

const loadAll = async () => {
  loading.value = true;
  loadError.value = "";
  try {
    const [receivedRes, sentRes, orderRes, reviewRes, walletRes] = await Promise.all([
      listHireIntents({ scope: "received" }),
      listHireIntents({ scope: "sent" }),
      listMatchOrders(),
      listReviews(),
      listWalletLedgers(),
    ]);

    receivedIntents.value = normalizeRows(receivedRes);
    sentIntents.value = normalizeRows(sentRes);
    orders.value = normalizeRows(orderRes);
    reviews.value = normalizeRows(reviewRes);
    walletLedgers.value = normalizeRows(walletRes);
  } catch (error) {
    loadError.value = "合作数据加载失败，请确认后端服务和登录状态正常。";
  } finally {
    loading.value = false;
  }
};

const normalizeRows = (payload) => (Array.isArray(payload) ? payload : payload?.results || []);

const formatDateTime = (value) => {
  if (!value) return "未知";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "未知";
  return date.toLocaleString("zh-CN");
};

const formatMoney = (value) => {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
};

const formatIntentStatus = (status) => {
  const map = {
    pending: "待处理",
    selected: "已选中",
    rejected: "已拒绝",
    withdrawn: "已撤回",
    frozen: "联系处理中",
    closed_due_to_other_success: "因他人成交已关闭",
  };
  return map[status] || status || "未知";
};

const formatOrderStatus = (status) => {
  const map = {
    awaiting_publisher_deposit: "等待发布方保障金",
    awaiting_candidate_deposit: "等待联系方保障金",
    negotiating: "协商中",
    pending_success_confirmation: "待双方确认成交",
    pending_fail_confirmation: "待确认协商失败",
    cooling_off: "冷却期中",
    completed: "已完成",
    failed_refunded: "失败并已退款",
    reported: "举报处理中",
    closed: "已关闭",
  };
  return map[status] || status || "未知";
};

const formatLedgerType = (type) => {
  const map = {
    publisher_deposit_lock: "发布方保障金冻结",
    candidate_deposit_lock: "联系方保障金冻结",
    publisher_deposit_refund: "发布方保障金退回",
    candidate_deposit_refund: "联系方保障金退回",
    candidate_deposit_burn: "联系方信息费扣除",
    platform_info_fee_income: "平台信息费收入",
    report_bounty_reward: "举报奖励",
    platform_penalty_income: "平台罚没收入",
    manual_adjustment: "人工调账",
  };
  return map[type] || type || "流水";
};

const displayUserName = (detail) => detail?.nickname || detail?.phone || "匿名用户";

const counterpartyName = (order) =>
  order.viewer_side === "publisher"
    ? displayUserName(order.candidate_user_detail)
    : displayUserName(order.publisher_user_detail);

const hasReviewedOrder = (order) =>
  reviews.value.some((item) => item.order === order.id && item.reviewer === currentUserId.value);

const canPayPublisherDeposit = (order) =>
  order.viewer_side === "publisher" && order.status === "awaiting_publisher_deposit";

const canPayCandidateDeposit = (order) =>
  order.viewer_side === "candidate" && order.status === "awaiting_candidate_deposit";

const canConfirmSuccess = (order) =>
  ["negotiating", "pending_success_confirmation"].includes(order.status) &&
  order.publisher_deposit_paid_at &&
  order.candidate_deposit_paid_at;

const canConfirmFail = (order) =>
  [
    "awaiting_publisher_deposit",
    "awaiting_candidate_deposit",
    "negotiating",
    "pending_success_confirmation",
    "pending_fail_confirmation",
    "cooling_off",
  ].includes(order.status);

const canReview = (order) => order.status === "completed" && !hasReviewedOrder(order);

const canReport = (order) => {
  if (!order.report_window_open || !order.cooling_off_until) return false;
  const deadline = new Date(order.cooling_off_until).getTime();
  return Number.isFinite(deadline) && deadline > Date.now();
};

const handleIntent = async (intent, action) => {
  const actionMap = {
    select: { fn: selectHireIntent, success: "已进入合作流程" },
    reject: { fn: rejectHireIntent, success: "已拒绝" },
    withdraw: { fn: withdrawHireIntent, success: "已撤回" },
  };
  const current = actionMap[action];
  if (!current) return;

  try {
    await current.fn(intent.id);
    uni.showToast({ title: current.success, icon: "success" });
    await loadAll();
  } catch (error) {
    uni.showToast({ title: error.message || "操作失败", icon: "none" });
  }
};

const handleOrderAction = async (order, action) => {
  const actionMap = {
    payPublisherDeposit: { fn: payPublisherDeposit, success: "已支付发布方保障金" },
    payCandidateDeposit: { fn: payCandidateDeposit, success: "已支付联系方保障金" },
    confirmSuccess: { fn: confirmOrderSuccess, success: "已确认成交" },
    confirmFail: { fn: confirmOrderFail, success: "已提交协商失败" },
  };
  const current = actionMap[action];
  if (!current) return;

  try {
    await current.fn(order.id);
    uni.showToast({ title: current.success, icon: "success" });
    await loadAll();
    await session.refreshMe(true);
  } catch (error) {
    uni.showToast({ title: error.message || "操作失败", icon: "none" });
  }
};

const openReviewDialog = (order) => {
  uni.showActionSheet({
    itemList: ["五星好评", "四星评价", "三星评价"],
    success: async (res) => {
      const scoreMap = [5, 4, 3];
      const score = scoreMap[res.tapIndex] || 5;
      const reviewee =
        order.viewer_side === "publisher" ? order.candidate_user : order.publisher_user;
      try {
        await createReview({
          order: order.id,
          reviewee,
          score,
          tags: score >= 4 ? ["沟通顺畅", "配合及时"] : ["待改进"],
          content:
            score >= 4
              ? "本次合作沟通顺畅，平台订单流程清晰。"
              : "本次合作整体一般，后续还可以继续磨合。",
        });
        uni.showToast({ title: "评价已提交", icon: "success" });
        await loadAll();
        await session.refreshMe(true);
      } catch (error) {
        uni.showToast({ title: error.message || "评价失败", icon: "none" });
      }
    },
  });
};

const openReportDialog = (order) => {
  const reportedUser =
    order.viewer_side === "publisher" ? order.candidate_user : order.publisher_user;
  uni.showActionSheet({
    itemList: ["私下跳单", "恶意违约", "沟通欺诈"],
    success: async (res) => {
      const reasons = ["bypass_trade", "malicious_breach", "communication_fraud"];
      try {
        await reportMatchOrder(order.id, {
          reported_user: reportedUser,
          reason_type: reasons[res.tapIndex] || "bypass_trade",
          evidence_urls: [],
        });
        uni.showToast({ title: "举报已提交", icon: "success" });
        await loadAll();
      } catch (error) {
        uni.showToast({ title: error.message || "举报失败", icon: "none" });
      }
    },
  });
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background: linear-gradient(180deg, #faf5ff 0%, #ffffff 42%);
}

.hero-card,
.card,
.state-box,
.error-box {
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
  box-shadow: 0 10rpx 28rpx rgba(91, 33, 182, 0.08);
}

.freeze-banner {
  margin: 18rpx 0 20rpx;
  padding: 24rpx 28rpx;
  border-radius: 24rpx;
  background: #fff7ed;
  box-shadow: 0 10rpx 28rpx rgba(234, 88, 12, 0.08);
}

.hero-title,
.state-title,
.card-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.hero-subtitle,
.state-subtitle,
.card-subtitle,
.meta-text,
.inline-note,
.error-text,
.contact-label {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.freeze-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #9a3412;
}

.freeze-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #c2410c;
}

.tab-row {
  display: flex;
  gap: 12rpx;
  margin-top: 20rpx;
  margin-bottom: 20rpx;
}

.tab-btn {
  flex: 1;
  padding: 18rpx 16rpx;
  border-radius: 18rpx;
  background: #f5f3ff;
  color: #7c3aed;
  font-size: 24rpx;
}

.tab-btn.active {
  background: #7c3aed;
  color: #ffffff;
}

.list-wrap {
  display: flex;
  flex-direction: column;
  gap: 18rpx;
}

.row-between {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18rpx;
}

.status-chip {
  padding: 10rpx 18rpx;
  border-radius: 9999rpx;
  background: rgba(124, 58, 237, 0.1);
  color: #6d28d9;
  font-size: 22rpx;
}

.status-chip.strong {
  font-weight: 600;
}

.info-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 8rpx;
  margin-top: 16rpx;
}

.contact-box {
  margin-top: 18rpx;
  padding: 20rpx;
  border-radius: 18rpx;
  background: #faf5ff;
}

.contact-phone {
  display: block;
  margin-top: 8rpx;
  font-size: 28rpx;
  font-weight: 600;
  color: #6d28d9;
}

.action-row {
  display: flex;
  gap: 12rpx;
  margin-top: 20rpx;
}

.action-row.wrap {
  flex-wrap: wrap;
}

.primary-btn,
.ghost-btn,
.warn-btn,
.danger-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 18rpx 22rpx;
  border-radius: 16rpx;
  font-size: 24rpx;
}

.small {
  min-width: 220rpx;
}

.primary-btn {
  background: #7c3aed;
  color: #ffffff;
}

.ghost-btn {
  background: #f5f3ff;
  color: #7c3aed;
}

.warn-btn {
  background: #fff7ed;
  color: #c2410c;
}

.danger-btn {
  background: #fff1f2;
  color: #be123c;
}

.amount-text {
  font-size: 30rpx;
  font-weight: 700;
  color: #6d28d9;
}

.error-box {
  margin-top: 20rpx;
}
</style>
