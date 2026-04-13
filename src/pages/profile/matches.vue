<template>
  <view class="orders-page">
    <view class="hero-card">
      <text class="hero-title">订单中心</text>
      <text class="hero-subtitle">{{ heroSubtitle }}</text>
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
      <text class="state-title">正在加载订单数据...</text>
    </view>

    <view v-else-if="activeTab === 'received'" class="list-wrap">
      <view v-if="receivedIntents.length === 0" class="state-box">
        <text class="state-title">{{ receivedEmptyTitle }}</text>
        <text class="state-subtitle">{{ receivedEmptySubtitle }}</text>
      </view>

      <view v-for="intent in receivedIntents" :key="intent.id" class="card">
        <view class="row-between">
          <view>
            <text class="card-title">{{ intent.post_detail?.subject || "未命名帖子" }}</text>
            <text class="card-subtitle">{{ receivedApplicantLabel(intent) }}</text>
          </view>
          <text class="status-chip">{{ formatIntentStatus(intent.status) }}</text>
        </view>
        <text class="meta-text">帖子方向：{{ intent.post_detail?.post_type_display || intent.post_detail?.post_type || "未知" }}</text>
        <text class="meta-text">申请时间：{{ formatDateTime(intent.created_at) }}</text>

        <view v-if="intent.status === 'pending'" class="action-row">
          <button class="primary-btn small" @click="handleIntent(intent, 'accept')">接受</button>
          <button class="ghost-btn small" @click="handleIntent(intent, 'reject')">拒绝</button>
        </view>
      </view>
    </view>

    <view v-else-if="activeTab === 'sent'" class="list-wrap">
      <view v-if="sentIntents.length === 0" class="state-box">
        <text class="state-title">{{ sentEmptyTitle }}</text>
        <text class="state-subtitle">{{ sentEmptySubtitle }}</text>
      </view>

      <view v-for="intent in sentIntents" :key="intent.id" class="card">
        <view class="row-between">
          <view>
            <text class="card-title">{{ intent.post_detail?.subject || "未命名帖子" }}</text>
            <text class="card-subtitle">{{ sentOwnerLabel(intent) }}</text>
          </view>
          <text class="status-chip">{{ formatIntentStatus(intent.status) }}</text>
        </view>
        <text class="meta-text">提交时间：{{ formatDateTime(intent.created_at) }}</text>

        <view v-if="intent.status === 'pending'" class="action-row">
          <button class="ghost-btn small" @click="handleIntent(intent, 'withdraw')">撤回</button>
        </view>
      </view>
    </view>

    <view v-else-if="activeTab === 'orders'" class="list-wrap">
      <view v-if="orders.length === 0" class="state-box">
        <text class="state-title">你还没有订单</text>
        <text class="state-subtitle">申请被接受后，系统会自动生成订单。</text>
      </view>

      <view v-for="order in orders" :key="order.id" class="card">
        <view class="row-between">
          <view>
            <text class="card-title">{{ order.post_detail?.subject || "未命名帖子" }}</text>
            <text class="card-subtitle">当前状态：{{ formatOrderStatus(order.status) }}</text>
          </view>
          <text class="score-chip">曝光 {{ formatExposure(order) }}</text>
        </view>

        <view class="info-grid">
          <text class="meta-text">老师：{{ order.teacher_user_detail?.nickname || order.teacher_user_detail?.phone || "未知" }}</text>
          <text class="meta-text">雇主方：{{ order.parent_user_detail?.nickname || order.parent_user_detail?.phone || "未知" }}</text>
          <text class="meta-text">押金：￥{{ formatMoney(order.teacher_deposit_amount) }}</text>
          <text class="meta-text">信息费：￥{{ formatMoney(order.parent_info_fee_amount) }}</text>
        </view>

        <view v-if="order.contact_phone_visible" class="contact-box">
          <text class="contact-label">已解锁联系方式</text>
          <text class="contact-phone">{{ order.contact_phone_visible }}</text>
        </view>

        <view class="action-row wrap">
          <button
            v-if="canPayDeposit(order)"
            class="primary-btn small"
            @click="handleOrderAction(order, 'deposit')"
          >
            支付押金
          </button>
          <button
            v-if="canDeclareDeal(order)"
            class="ghost-btn small"
            @click="handleOrderAction(order, 'deal')"
          >
            声明成交
          </button>
          <button
            v-if="canPayInfoFee(order)"
            class="primary-btn small"
            @click="handleOrderAction(order, 'payInfoFee')"
          >
            支付信息费
          </button>
          <button
            v-if="canDeclareNoDeal(order)"
            class="warn-btn small"
            @click="handleOrderAction(order, 'noDeal')"
          >
            声明未成交
          </button>
          <button
            v-if="canRequestRefund(order)"
            class="ghost-btn small"
            @click="handleOrderAction(order, 'refund')"
          >
            申请退回押金
          </button>
          <button
            v-if="canReview(order)"
            class="primary-btn small"
            @click="openReviewDialog(order)"
          >
            写评价
          </button>
          <button
            v-if="canReport(order)"
            class="danger-btn small"
            @click="openReportDialog(order)"
          >
            举报跳单
          </button>
        </view>
      </view>
    </view>

    <view v-else class="list-wrap">
      <view v-if="walletLedgers.length === 0" class="state-box">
        <text class="state-title">你还没有资金流水</text>
        <text class="state-subtitle">押金、信息费、赏金等记录会显示在这里。</text>
      </view>

      <view v-for="ledger in walletLedgers" :key="ledger.id" class="card">
        <view class="row-between">
          <text class="card-title">{{ formatLedgerType(ledger.entry_type) }}</text>
          <text class="amount-text">￥{{ formatMoney(ledger.amount) }}</text>
        </view>
        <text class="meta-text">{{ ledger.description || "暂无说明" }}</text>
        <text class="meta-text">时间：{{ formatDateTime(ledger.created_at) }}</text>
      </view>
    </view>

    <view v-if="loadError" class="error-box">
      <text class="error-text">{{ loadError }}</text>
    </view>
  </view>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";

import {
  acceptHireIntent,
  createReport,
  createReview,
  declareDeal,
  declareNoDeal,
  listHireIntents,
  listMatchOrders,
  listReviews,
  listWalletLedgers,
  payDeposit,
  payInfoFee,
  rejectHireIntent,
  requestRefund,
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
const isTeacher = computed(() => role.value === "teacher");
const currentUserId = computed(() => session.state.me?.id);

const tabs = computed(() => [
  { label: isTeacher.value ? "收到的邀请" : "收到的应聘", value: "received" },
  { label: isTeacher.value ? "我发出的应聘" : "我发出的招聘", value: "sent" },
  { label: "订单", value: "orders" },
  { label: "资金流水", value: "wallet" },
]);

const heroSubtitle = computed(() =>
  isTeacher.value
    ? "统一处理应聘、押金、订单确认、评价和举报。"
    : "统一处理招聘、订单进度、信息费、评价和举报。",
);

const receivedEmptyTitle = computed(() =>
  isTeacher.value ? "你还没有收到邀请" : "你还没有收到应聘",
);

const receivedEmptySubtitle = computed(() =>
  isTeacher.value
    ? "雇主方对你感兴趣后，会在这里出现邀请。"
    : "老师点击“我要应聘”后，会在这里显示应聘记录。",
);

const sentEmptyTitle = computed(() =>
  isTeacher.value ? "你还没有发出应聘" : "你还没有发出招聘",
);

const sentEmptySubtitle = computed(() =>
  isTeacher.value
    ? "可以从首页或搜索页点击“我要应聘”。"
    : "可以从首页或搜索页点击“我要招聘”。",
);

onMounted(async () => {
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
    loadError.value = "订单数据加载失败，请确认后端服务和登录状态正常。";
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
    accepted: "已接受",
    rejected: "已拒绝",
    withdrawn: "已撤回",
  };
  return map[status] || status || "未知";
};

const formatOrderStatus = (status) => {
  const map = {
    awaiting_teacher_deposit: "待老师支付押金",
    contact_unlocked: "已解锁联系方式",
    negotiating: "协商中",
    deal_confirm_pending: "待确认成交",
    completed: "已完成",
    not_deal_declared: "已声明未成交",
    deposit_refunded: "押金已退回",
    deposit_reserved: "押金继续保留",
    reported: "举报处理中",
    closed: "已关闭",
  };
  return map[status] || status || "未知";
};

const formatLedgerType = (type) => {
  const map = {
    teacher_deposit_lock: "老师押金冻结",
    teacher_deposit_refund: "老师押金退回",
    teacher_deposit_burn: "老师押金扣除",
    parent_info_fee_pay: "雇主方支付信息费",
    platform_fee_income: "平台信息费收入",
    bounty_reward: "举报赏金",
    manual_adjustment: "人工调账",
  };
  return map[type] || type || "流水";
};

const formatExposure = (order) => {
  const teacherScore = Number(order.teacher_user_detail?.exposure_score || 0);
  const employerScore = Number(order.parent_user_detail?.exposure_score || 0);
  const score = Math.max(teacherScore, employerScore);
  return Number.isFinite(score) ? score.toFixed(2) : "0.00";
};

const displayUserName = (detail) => detail?.nickname || detail?.phone || "匿名用户";

const receivedApplicantLabel = (intent) =>
  isTeacher.value
    ? `邀请方：${displayUserName(intent.applicant_user_detail)}`
    : `应聘人：${displayUserName(intent.applicant_user_detail)}`;

const sentOwnerLabel = (intent) =>
  isTeacher.value
    ? `发布方：${displayUserName(intent.post_owner_user_detail)}`
    : `对方用户：${displayUserName(intent.post_owner_user_detail)}`;

const isTeacherSide = (order) => currentUserId.value === order.teacher_user;
const isEmployerSide = (order) => currentUserId.value === order.parent_user;

const hasReviewedOrder = (order) =>
  reviews.value.some((item) => item.order === order.id && item.reviewer === currentUserId.value);

const canPayDeposit = (order) => isTeacherSide(order) && order.status === "awaiting_teacher_deposit";
const canDeclareDeal = (order) => ["contact_unlocked", "negotiating", "deal_confirm_pending"].includes(order.status);
const canPayInfoFee = (order) => isEmployerSide(order) && order.status === "deal_confirm_pending";
const canDeclareNoDeal = (order) =>
  ["awaiting_teacher_deposit", "contact_unlocked", "negotiating", "deal_confirm_pending"].includes(order.status);
const canRequestRefund = (order) => isTeacherSide(order) && order.status === "deposit_reserved";
const canReview = (order) => order.status === "completed" && !hasReviewedOrder(order);
const canReport = (order) =>
  ["not_deal_declared", "deposit_reserved", "deposit_refunded", "reported"].includes(order.status);

const handleIntent = async (intent, action) => {
  const actionMap = {
    accept: { fn: acceptHireIntent, success: "已接受" },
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
    uni.showToast({ title: "操作失败", icon: "none" });
  }
};

const handleOrderAction = async (order, action) => {
  const actionMap = {
    deposit: { fn: payDeposit, success: "押金支付成功" },
    deal: { fn: declareDeal, success: "已声明成交" },
    payInfoFee: { fn: payInfoFee, success: "信息费支付成功" },
    noDeal: { fn: declareNoDeal, success: "已声明未成交" },
    refund: { fn: requestRefund, success: "已提交退押金申请" },
  };
  const current = actionMap[action];
  if (!current) return;

  try {
    await current.fn(order.id);
    uni.showToast({ title: current.success, icon: "success" });
    await loadAll();
  } catch (error) {
    uni.showToast({ title: "操作失败", icon: "none" });
  }
};

const openReviewDialog = (order) => {
  const revieweeId = isTeacherSide(order) ? order.parent_user : order.teacher_user;
  uni.showModal({
    title: "提交评价",
    editable: true,
    placeholderText: "请输入你的已验证评价",
    success: async (res) => {
      if (!res.confirm) return;
      try {
        await createReview({
          order: order.id,
          reviewee: revieweeId,
          score: 5,
          tags: ["已验证", "合作顺畅"],
          content: res.content || "本次合作体验良好",
        });
        uni.showToast({ title: "评价已提交", icon: "success" });
        await loadAll();
      } catch (error) {
        uni.showToast({ title: "评价提交失败", icon: "none" });
      }
    },
  });
};

const openReportDialog = (order) => {
  const reportedUser = isTeacherSide(order) ? order.parent_user : order.teacher_user;
  uni.showModal({
    title: "举报跳单",
    editable: true,
    placeholderText: "请输入证据链接或情况说明",
    success: async (res) => {
      if (!res.confirm) return;
      try {
        await createReport({
          order: order.id,
          reported_user: reportedUser,
          reason_type: "bypass_trade",
          evidence_urls: res.content ? [res.content] : [],
        });
        uni.showToast({ title: "举报已提交", icon: "success" });
        await loadAll();
      } catch (error) {
        uni.showToast({ title: "举报提交失败", icon: "none" });
      }
    },
  });
};
</script>

<style scoped>
.orders-page {
  min-height: 100vh;
  padding: 24rpx;
  background: #ffffff;
  box-sizing: border-box;
}

.hero-card {
  padding: 28rpx;
  border-radius: 28rpx;
  background: linear-gradient(135deg, #8b5cf6, #5b21b6);
  color: #ffffff;
}

.hero-title {
  display: block;
  font-size: 34rpx;
  font-weight: 700;
}

.hero-subtitle {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: rgba(255, 255, 255, 0.88);
}

.tab-row {
  display: flex;
  gap: 12rpx;
  margin-top: 24rpx;
  overflow-x: auto;
}

.tab-btn {
  flex: 1;
  min-width: 180rpx;
  padding: 18rpx 16rpx;
  border-radius: 18rpx;
  background: #f5f3ff;
  color: #6d28d9;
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
  margin-top: 24rpx;
}

.state-box,
.card,
.error-box {
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
  box-shadow: 0 10rpx 28rpx rgba(91, 33, 182, 0.08);
}

.state-title,
.card-title {
  display: block;
  font-size: 30rpx;
  font-weight: 600;
  color: #2e1065;
}

.state-subtitle,
.card-subtitle,
.meta-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: #6b7280;
}

.row-between {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16rpx;
}

.status-chip,
.score-chip {
  padding: 8rpx 16rpx;
  border-radius: 9999rpx;
  background: #ede9fe;
  color: #6d28d9;
  font-size: 22rpx;
}

.info-grid {
  margin-top: 12rpx;
}

.contact-box {
  margin-top: 18rpx;
  padding: 20rpx;
  border-radius: 20rpx;
  background: #faf5ff;
}

.contact-label {
  display: block;
  font-size: 22rpx;
  color: #7c3aed;
}

.contact-phone {
  display: block;
  margin-top: 8rpx;
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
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
  padding: 18rpx 20rpx;
  border-radius: 18rpx;
  font-size: 24rpx;
}

.small {
  min-width: 180rpx;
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
  color: #7c3aed;
}

.error-box {
  margin-top: 24rpx;
  background: #fff7ed;
}

.error-text {
  color: #9a3412;
  font-size: 24rpx;
  line-height: 1.6;
}
</style>
