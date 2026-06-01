<template>
  <view class="page">
    <view class="hero-card feedback-card">
      <text class="hero-title">合作进度</text>
      <text class="hero-subtitle">统一处理联系记录、合作流程、评价反馈与异常投诉。</text>
    </view>

    <view v-if="showFreezeBanner" class="freeze-banner feedback-card">
      <text class="freeze-title">账号处于临时限制中</text>
      <text class="freeze-text">
        限制至 {{ freezeUntilText }}。当前不能发起新的联系，但已有合作流程仍可继续处理。
      </text>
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
      <view v-if="activeTab === 'received'" class="list-wrap">
        <view v-if="receivedIntents.length === 0" class="state-box feedback-card">
          <text class="state-title">暂时还没有收到联系</text>
          <text class="state-subtitle">信息被浏览并提交后，这里会显示联系记录。</text>
        </view>

        <view v-for="intent in receivedIntents" :key="intent.id" class="card feedback-card">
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

          <view v-else-if="intent.status === 'frozen'" class="inline-note">
            当前信息已有进行中的合作流程，这位用户正在等待处理。
          </view>
        </view>
      </view>

      <view v-else-if="activeTab === 'sent'" class="list-wrap">
        <view v-if="sentIntents.length === 0" class="state-box feedback-card">
          <text class="state-title">你还没有发起联系</text>
          <text class="state-subtitle">可以从首页或搜索页点击“发起联系”。</text>
        </view>

        <view v-for="intent in sentIntents" :key="intent.id" class="card feedback-card">
          <view class="row-between">
            <view>
              <text class="card-title">{{ intent.post_detail?.subject || "未命名帖子" }}</text>
              <text class="card-subtitle">发布方：{{ displayUserName(intent.publisher_user_detail) }}</text>
            </view>
            <text class="status-chip">{{ formatIntentStatus(intent.status) }}</text>
          </view>
          <text class="meta-text">提交时间：{{ formatDateTime(intent.created_at) }}</text>

          <view v-if="['pending', 'frozen'].includes(intent.status)" class="action-row">
            <button
              class="ghost-btn small feedback-button"
              :class="{ 'is-pending': pendingIntentIds.includes(intent.id), 'is-disabled': pendingIntentIds.includes(intent.id) }"
              :disabled="pendingIntentIds.includes(intent.id)"
              @click="handleIntent(intent, 'withdraw')"
            >
              {{ pendingIntentIds.includes(intent.id) ? "处理中..." : "撤回" }}
            </button>
          </view>
        </view>
      </view>

      <view v-else-if="activeTab === 'orders'" class="list-wrap">
        <view v-if="orders.length === 0" class="state-box feedback-card">
          <text class="state-title">你还没有合作记录</text>
          <text class="state-subtitle">双方确认联系后，系统会自动创建合作流程。</text>
        </view>

        <view v-for="order in orders" :key="order.id" class="card feedback-card">
          <view class="row-between">
            <view>
              <text class="card-title">{{ order.post_detail?.subject || "未命名帖子" }}</text>
              <text class="card-subtitle">{{ order.viewer_side === "publisher" ? "你是信息发布方" : "你是浏览联系方" }}</text>
            </view>
            <text class="status-chip strong">{{ formatOrderStatus(order.status) }}</text>
          </view>

          <view class="info-grid">
            <text class="meta-text">对方：{{ counterpartyName(order) }}</text>
            <text class="meta-text">发布方防欺诈保证金：¥{{ formatMoney(order.publisher_deposit_amount) }}</text>
            <text class="meta-text">联系方防欺诈保证金：¥{{ formatMoney(order.candidate_deposit_amount) }}</text>
            <text v-if="getPaymentCountdownText(order)" class="meta-text">{{ getPaymentCountdownText(order) }}</text>
            <text v-if="getProtectionCountdownText(order)" class="meta-text">{{ getProtectionCountdownText(order) }}</text>
            <text class="meta-text">
              冷静期截止：{{ order.cooling_off_until ? formatDateTime(order.cooling_off_until) : "暂无" }}
            </text>
          </view>

          <view v-if="order.contact_phone_visible" class="contact-box">
              <text class="contact-label">已解锁联系方式</text>
            <text class="contact-phone">{{ order.contact_phone_visible }}</text>
          </view>

          <view class="action-row wrap">
            <button
              v-if="canPayPublisherDeposit(order)"
              class="primary-btn small feedback-button"
              :class="{ 'is-pending': pendingOrderIds.includes(order.id), 'is-disabled': pendingOrderIds.includes(order.id) }"
              :disabled="pendingOrderIds.includes(order.id)"
              @click="handleOrderAction(order, 'payPublisherDeposit')"
            >
              {{ pendingOrderIds.includes(order.id) ? "处理中..." : "支付发布方防欺诈保证金" }}
            </button>
            <button
              v-if="canPayCandidateDeposit(order)"
              class="primary-btn small feedback-button"
              :class="{ 'is-pending': pendingOrderIds.includes(order.id), 'is-disabled': pendingOrderIds.includes(order.id) }"
              :disabled="pendingOrderIds.includes(order.id)"
              @click="handleOrderAction(order, 'payCandidateDeposit')"
            >
              {{ pendingOrderIds.includes(order.id) ? "处理中..." : "支付联系方防欺诈保证金" }}
            </button>
            <button
              v-if="canPayInfoFee(order)"
              class="primary-btn small feedback-button"
              :class="{ 'is-pending': pendingOrderIds.includes(order.id), 'is-disabled': pendingOrderIds.includes(order.id) }"
              :disabled="pendingOrderIds.includes(order.id)"
              @click="handleOrderAction(order, 'payInfoFee')"
            >
              {{ pendingOrderIds.includes(order.id) ? "处理中..." : "支付信息服务费 29.9 元" }}
            </button>
            <button
              v-if="canConfirmSuccess(order)"
              class="ghost-btn small feedback-button"
              :class="{ 'is-pending': pendingOrderIds.includes(order.id), 'is-disabled': pendingOrderIds.includes(order.id) }"
              :disabled="pendingOrderIds.includes(order.id)"
              @click="handleOrderAction(order, 'confirmSuccess')"
            >
              {{ pendingOrderIds.includes(order.id) ? "处理中..." : "确认已建立有效联系" }}
            </button>
            <button
              v-if="canConfirmFail(order)"
              class="warn-btn small feedback-button"
              :class="{ 'is-pending': pendingOrderIds.includes(order.id), 'is-disabled': pendingOrderIds.includes(order.id) }"
              :disabled="pendingOrderIds.includes(order.id)"
              @click="handleOrderAction(order, 'confirmFail')"
            >
              {{ pendingOrderIds.includes(order.id) ? "处理中..." : "取消并发起退款" }}
            </button>
            <button v-if="canReview(order)" class="ghost-btn small feedback-button" @click="openReviewDialog(order)">写评价</button>
            <text v-else-if="order.status === 'completed'" class="review-done-text">{{ reviewStatusText(order) }}</text>
            <button v-if="canSubmitResultFeedback(order)" class="ghost-btn small feedback-button" @click="openResultFeedbackDialog(order)">结果反馈</button>
            <button v-if="canSubmitTagReview(order)" class="ghost-btn small feedback-button" @click="openTagReviewDialog(order)">标签评价</button>
            <button v-if="canReport(order)" class="danger-btn small feedback-button" @click="openReportDialog(order)">违规举报</button>
            <button v-if="canOpenComplaint(order)" class="danger-btn small feedback-button" @click="openComplaintSubmit(order)">提交投诉</button>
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

    <view v-if="agreementDialog.visible" class="agreement-mask">
      <view class="agreement-card">
        <text class="agreement-title">{{ agreementDialog.title }}</text>
        <text class="agreement-version">{{ agreementDialog.version }}</text>
        <scroll-view
          class="agreement-body"
          scroll-y
          @scrolltolower="onAgreementScrollToBottom"
        >
          <text class="agreement-body-text">{{ agreementDialog.body }}</text>
        </scroll-view>
        <label class="agreement-check">
          <switch :checked="agreementDialog.checked" @change="toggleAgreementChecked" color="#2563eb" />
          <text>我已阅读并同意协议全文</text>
        </label>
        <view class="agreement-actions">
          <button class="ghost-btn small feedback-button" @click="cancelAgreementDialog">取消</button>
          <button
            class="primary-btn small feedback-button"
            :class="{ 'is-disabled': !agreementDialog.scrolledToBottom || !agreementDialog.checked || agreementDialog.confirming }"
            :disabled="!agreementDialog.scrolledToBottom || !agreementDialog.checked || agreementDialog.confirming"
            @click="confirmAgreementDialog"
          >
            {{ agreementDialog.confirming ? "提交中..." : "同意并继续" }}
          </button>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, onUnmounted, ref } from "vue";
import { onShow } from "@dcloudio/uni-app";

import {
  confirmOrderFail,
  confirmOrderSuccess,
  createAgreementConsent,
  createReview,
  getCurrentAgreement,
  listHireIntents,
  listMatchOrders,
  listReviews,
  listWalletLedgers,
  getPaymentOrder,
  payCandidateDeposit,
  payInfoFee,
  payPublisherDeposit,
  rejectHireIntent,
  reportMatchOrder,
  selectHireIntent,
  submitOrderResultFeedback,
  submitOrderTagReview,
  withdrawHireIntent,
} from "@/api/transactions";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";
import { runPaymentAction, waitForPaymentConfirmation } from "@/utils/payment";

const session = useSessionStore();
const loading = ref(true);
const loadError = ref("");
const activeTab = ref("received");
const switchingTab = ref("");
const receivedIntents = ref([]);
const sentIntents = ref([]);
const orders = ref([]);
const reviews = ref([]);
const walletLedgers = ref([]);
const pendingIntentIds = ref([]);
const pendingOrderIds = ref([]);
const agreementDialog = ref({
  visible: false,
  title: "",
  version: "",
  body: "",
  orderId: null,
  agreementType: "",
  scene: "",
  scrolledToBottom: false,
  checked: false,
  confirming: false,
  resolve: null,
  reject: null,
});
const nowTs = ref(Date.now());
let countdownTimer = null;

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
  { label: "发起的联系", value: "sent" },
  { label: "合作流程", value: "orders" },
  { label: "资金流水", value: "wallet" },
];

onShow(async () => {
  startCountdownTicker();
  await loadAll();
});

onUnmounted(() => {
  stopCountdownTicker();
});

const switchTab = async (value) => {
  if (switchingTab.value || activeTab.value === value) return;
  triggerHaptic("tap");
  switchingTab.value = value;
  activeTab.value = value;
  setTimeout(() => {
    switchingTab.value = "";
  }, 180);
};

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

const startCountdownTicker = () => {
  stopCountdownTicker();
  nowTs.value = Date.now();
  countdownTimer = setInterval(() => {
    nowTs.value = Date.now();
  }, 1000);
};

const stopCountdownTicker = () => {
  if (!countdownTimer) return;
  clearInterval(countdownTimer);
  countdownTimer = null;
};

const formatRemain = (targetAt) => {
  if (!targetAt) return "";
  const ts = new Date(targetAt).getTime();
  if (!Number.isFinite(ts)) return "";
  const diff = ts - nowTs.value;
  if (diff <= 0) return "00:00:00";
  const total = Math.floor(diff / 1000);
  const h = String(Math.floor(total / 3600)).padStart(2, "0");
  const m = String(Math.floor((total % 3600) / 60)).padStart(2, "0");
  const s = String(total % 60).padStart(2, "0");
  return `${h}:${m}:${s}`;
};

const getPaymentCountdownText = (order) => {
  if (!["awaiting_publisher_deposit", "awaiting_candidate_deposit", "deposits_paid", "info_fee_pending"].includes(order.status)) {
    return "";
  }
  if (!order.payment_deadline_at) return "";
  const remain = formatRemain(order.payment_deadline_at);
  return remain ? `付款剩余时间：${remain}` : "";
};

const getProtectionCountdownText = (order) => {
  if (!["contact_released", "protection_active"].includes(order.status)) return "";
  if (!order.protection_deadline_at) return "";
  const remain = formatRemain(order.protection_deadline_at);
  return remain ? `72小时有效联系保障剩余：${remain}` : "";
};

const formatIntentStatus = (status) => {
  const map = {
    pending: "待处理",
    selected: "已选中",
    rejected: "已拒绝",
    withdrawn: "已撤回",
    frozen: "联系处理中",
    closed_due_to_other_success: "因其他合作成功已关闭",
  };
  return map[status] || status || "未知";
};

const formatOrderStatus = (status) => {
  const map = {
    viewer_confirm_pending: "等待联系方确认",
    payment_pending: "等待支付",
    awaiting_publisher_deposit: "等待发布方防欺诈保证金",
    publisher_deposit_paid: "发布方防欺诈保证金已付",
    awaiting_candidate_deposit: "等待联系方防欺诈保证金",
    viewer_deposit_paid: "联系方防欺诈保证金已付",
    deposits_paid: "双方防欺诈保证金已支付",
    info_fee_pending: "等待支付信息服务费",
    info_fee_paid: "信息服务费已支付",
    contact_released: "联系方式已释放",
    protection_active: "72小时保障期中",
    pending_success_confirmation: "待双方确认成功",
    pending_fail_confirmation: "待确认协商失败",
    cooling_off: "冷静期中",
    completed: "已完成",
    failed_refunded: "已退款",
    cancelled_before_release: "释放前取消",
    expired_before_payment: "付款超时取消",
    reported: "举报处理中",
    closed: "已关闭",
  };
  return map[status] || status || "未知";
};

const formatLedgerType = (type) => {
  const map = {
    publisher_deposit_lock: "发布方防欺诈保证金冻结",
    candidate_deposit_lock: "联系方防欺诈保证金冻结",
    publisher_deposit_refund: "发布方防欺诈保证金退回",
    candidate_deposit_refund: "联系方防欺诈保证金退回",
    candidate_deposit_burn: "信息服务费扣除",
    platform_info_fee_income: "平台信息服务费收入",
    report_bounty_reward: "举报奖励",
    platform_penalty_income: "平台违规扣款收入",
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

const hasReceivedOrderReview = (order) =>
  reviews.value.some((item) => item.order === order.id && item.reviewee === currentUserId.value);

const reviewStatusText = (order) => {
  const mine = hasReviewedOrder(order);
  const received = hasReceivedOrderReview(order);
  if (mine && received) return "双方评价已完成";
  if (mine) return "我的评价已提交";
  if (received) return "对方已评价";
  return "订单完成后可评价";
};

const canPayPublisherDeposit = (order) =>
  order.viewer_side === "publisher" && order.status === "awaiting_publisher_deposit";

const canPayCandidateDeposit = (order) =>
  order.viewer_side === "candidate" && order.status === "awaiting_candidate_deposit";

const canPayInfoFee = (order) =>
  order.viewer_side === "candidate" && ["deposits_paid", "info_fee_pending"].includes(order.status);

const canConfirmSuccess = (order) =>
  ["pending_success_confirmation"].includes(order.status) &&
  order.publisher_deposit_paid_at &&
  order.candidate_deposit_paid_at &&
  order.info_fee_paid_at;

const canConfirmFail = (order) =>
  [
    "awaiting_publisher_deposit",
    "awaiting_candidate_deposit",
    "deposits_paid",
    "info_fee_pending",
  ].includes(order.status);

const canReview = (order) => order.status === "completed" && !hasReviewedOrder(order);
const canSubmitResultFeedback = (order) =>
  ["contact_released", "protection_active", "completed", "complaint_opened", "complaint_under_review", "complaint_extended"].includes(order.status);
const canSubmitTagReview = (order) => order.status === "completed";

const canReport = (order) => {
  if (!order.report_window_open || !order.cooling_off_until) return false;
  const deadline = new Date(order.cooling_off_until).getTime();
  return Number.isFinite(deadline) && deadline > Date.now();
};

const canOpenComplaint = (order) =>
  ["contact_released", "protection_active", "complaint_opened", "complaint_under_review", "complaint_extended"].includes(order.status);

const setPendingIntent = (id, active) => {
  if (active) {
    if (!pendingIntentIds.value.includes(id)) {
      pendingIntentIds.value = [...pendingIntentIds.value, id];
    }
    return;
  }
  pendingIntentIds.value = pendingIntentIds.value.filter((item) => item !== id);
};

const setPendingOrder = (id, active) => {
  if (active) {
    if (!pendingOrderIds.value.includes(id)) {
      pendingOrderIds.value = [...pendingOrderIds.value, id];
    }
    return;
  }
  pendingOrderIds.value = pendingOrderIds.value.filter((item) => item !== id);
};

const SERVICE_FEE_NOTICE =
  "信息服务费用于提供信息撮合、联系方式释放与沟通支持服务。支付信息服务费并成功释放联系方式后，视为平台已完成核心信息服务，一般不支持无理由退款。\n\n如平台提供的信息存在明显错误、虚假、重复，或平台未实际提供约定的信息服务，用户可在规定时限内申请核查，经平台确认后进行退款、换单或补偿。";

const confirmServiceFeeNotice = () =>
  new Promise((resolve) => {
    uni.showModal({
      title: "信息服务费说明",
      content: SERVICE_FEE_NOTICE,
      confirmText: "确认支付",
      cancelText: "再想想",
      success: (res) => resolve(!!res.confirm),
      fail: () => resolve(false),
    });
  });

const formatAgreementBody = (agreement) => {
  const raw = agreement?.content || agreement?.body || agreement?.text || "";
  const compact = String(raw).replace(/\r\n/g, "\n").trim();
  return compact || "请阅读并同意协议全文后继续支付。";
};

const openAgreementConsentDialog = ({ order, agreementType, scene, title, version, body }) =>
  new Promise((resolve, reject) => {
    agreementDialog.value = {
      visible: true,
      title,
      version,
      body,
      orderId: order.id,
      agreementType,
      scene,
      scrolledToBottom: false,
      checked: false,
      confirming: false,
      resolve,
      reject,
    };
  });

const closeAgreementDialog = () => {
  agreementDialog.value.visible = false;
  agreementDialog.value.confirming = false;
};

const onAgreementScrollToBottom = () => {
  agreementDialog.value.scrolledToBottom = true;
};

const toggleAgreementChecked = (event) => {
  const next = typeof event?.detail?.value === "boolean" ? event.detail.value : !agreementDialog.value.checked;
  agreementDialog.value.checked = next;
};

const cancelAgreementDialog = () => {
  const reject = agreementDialog.value.reject;
  closeAgreementDialog();
  if (reject) reject(new Error("你已取消本次支付"));
};

const confirmAgreementDialog = async () => {
  if (!agreementDialog.value.scrolledToBottom || !agreementDialog.value.checked) return;
  if (agreementDialog.value.confirming) return;
  agreementDialog.value.confirming = true;
  const resolve = agreementDialog.value.resolve;
  closeAgreementDialog();
  if (resolve) resolve(true);
};

const ensureAgreementConsent = async (order, agreementType, scene) => {
  const agreement = await getCurrentAgreement(agreementType);
  const title = agreement?.title || "协议确认";
  const version = agreement?.version || agreement?.agreement_version || "v1";
  const body = formatAgreementBody(agreement);
  await openAgreementConsentDialog({ order, agreementType, scene, title, version, body });

  const now = new Date().toISOString();
  await createAgreementConsent({
    order: order.id,
    agreement_type: agreementType,
    agreement_version: version,
    agreed_at: now,
    must_scroll_to_bottom: true,
    scrolled_to_bottom_at: now,
    checked_agreement_at: now,
    scene,
  });
};

const handleIntent = async (intent, action) => {
  if (pendingIntentIds.value.includes(intent.id)) return;
  const actionMap = {
    select: { fn: selectHireIntent, success: "已进入合作流程" },
    reject: { fn: rejectHireIntent, success: "已拒绝" },
    withdraw: { fn: withdrawHireIntent, success: "已撤回" },
  };
  const current = actionMap[action];
  if (!current) return;

  triggerHaptic("tap");
  setPendingIntent(intent.id, true);
  try {
    await current.fn(intent.id);
    triggerHaptic("success");
    uni.showToast({ title: current.success, icon: "success" });
    await loadAll();
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error.message || "操作失败", icon: "none" });
  } finally {
    setPendingIntent(intent.id, false);
  }
};

const handleOrderAction = async (order, action) => {
  if (pendingOrderIds.value.includes(order.id)) return;
  const actionMap = {
    payPublisherDeposit: { fn: payPublisherDeposit, success: "已支付发布方防欺诈保证金" },
    payCandidateDeposit: { fn: payCandidateDeposit, success: "已支付联系方防欺诈保证金" },
    payInfoFee: { fn: payInfoFee, success: "已支付信息服务费" },
    confirmSuccess: { fn: confirmOrderSuccess, success: "已确认有效联系" },
    confirmFail: { fn: confirmOrderFail, success: "已取消并发起退款" },
  };
  const current = actionMap[action];
  if (!current) return;

  triggerHaptic("tap");
  if (action === "confirmSuccess") {
    const accepted = await confirmServiceFeeNotice();
    if (!accepted) return;
  }

  setPendingOrder(order.id, true);
  try {
    if (action === "payPublisherDeposit" || action === "payCandidateDeposit") {
      await ensureAgreementConsent(order, "anti_fraud_deposit_agreement", "deposit_payment");
    }
    if (action === "payInfoFee") {
      const acceptedSafety = await confirmOfflineSafetyNotice(order);
      if (!acceptedSafety) return;
      await ensureAgreementConsent(order, "info_fee_agreement", "viewer_info_fee_payment");
    }
    const paymentPayload = await runPaymentAction(() => current.fn(order.id));
    triggerHaptic("success");
    uni.showToast({ title: action.startsWith("pay") ? "支付处理中" : current.success, icon: "success" });
    if (action.startsWith("pay")) {
      await waitForPaymentConfirmation(paymentPayload?.payment_order_id, getPaymentOrder);
    }
    await loadAll();
    await session.refreshMe(true);
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error.message || "操作失败", icon: "none" });
  } finally {
    setPendingOrder(order.id, false);
  }
};

const confirmOfflineSafetyNotice = (order) =>
  new Promise((resolve) => {
    uni.showModal({
      title: "线下安全提示",
      content: order?.safety_notice_text || "线下联系请勿提前转账，不点击陌生链接，不泄露验证码。",
      confirmText: "我已知晓",
      cancelText: "取消",
      success: (res) => resolve(!!res.confirm),
      fail: () => resolve(false),
    });
  });

const openReviewDialog = (order) => {
  triggerHaptic("tap");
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
          content: score >= 4 ? "本次合作沟通顺畅。" : "本次合作体验一般。",
        });
        triggerHaptic("success");
        uni.showToast({ title: "评价已提交", icon: "success" });
        await loadAll();
        await session.refreshMe(true);
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: error.message || "评价失败", icon: "none" });
      }
    },
  });
};

const openResultFeedbackDialog = (order) => {
  triggerHaptic("tap");
  uni.showActionSheet({
    itemList: ["已联系", "未合作", "已合作"],
    success: async (res) => {
      const values = ["contacted", "not_cooperate", "cooperated"];
      try {
        await submitOrderResultFeedback(order.id, { result_feedback: values[res.tapIndex] || "contacted" });
        triggerHaptic("success");
        uni.showToast({ title: "结果反馈已提交", icon: "success" });
        await loadAll();
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: error.message || "结果反馈失败", icon: "none" });
      }
    },
  });
};

const openTagReviewDialog = (order) => {
  triggerHaptic("tap");
  uni.showActionSheet({
    itemList: ["沟通顺畅", "回应及时", "信息真实", "沟通困难", "信息不符", "体验一般"],
    success: async (res) => {
      const tags = ["沟通顺畅", "回应及时", "信息真实", "沟通困难", "信息不符", "体验一般"];
      try {
        await submitOrderTagReview(order.id, { tags: [tags[res.tapIndex]] });
        triggerHaptic("success");
        uni.showToast({ title: "标签评价已提交", icon: "success" });
        await loadAll();
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: error.message || "标签评价失败", icon: "none" });
      }
    },
  });
};

const openReportDialog = (order) => {
  triggerHaptic("tap");
  const reportedUser =
    order.viewer_side === "publisher" ? order.candidate_user : order.publisher_user;
  uni.showActionSheet({
    itemList: ["私下绕单", "恶意违约", "沟通欺诈"],
    success: async (res) => {
      const reasons = ["bypass_trade", "malicious_breach", "communication_fraud"];
      try {
        await reportMatchOrder(order.id, {
          reported_user: reportedUser,
          reason_type: reasons[res.tapIndex] || "bypass_trade",
          evidence_urls: [],
        });
        triggerHaptic("success");
        uni.showToast({ title: "举报已提交", icon: "success" });
        await loadAll();
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: error.message || "举报失败", icon: "none" });
      }
    },
  });
};

const openComplaintSubmit = (order) => {
  uni.navigateTo({
    url: `/packageProfile/complaint-submit?orderId=${order.id}`,
  });
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background: linear-gradient(180deg, var(--brand-surface-soft) 0%, #ffffff 42%, var(--brand-page-end-soft) 100%);
}

.hero-card,
.card,
.state-box,
.error-box {
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
}

.freeze-banner {
  margin: 18rpx 0 20rpx;
  padding: 24rpx 28rpx;
  border-radius: 24rpx;
  background: #fff7ed;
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
  background: var(--brand-surface);
  color: var(--brand-primary-strong);
  font-size: 24rpx;
}

.tab-btn.active {
  background: var(--brand-primary-strong);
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
  background: rgba(var(--brand-primary-rgb), 0.12);
  color: var(--brand-primary-deep);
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
  background: var(--brand-surface-soft);
}

.contact-phone {
  display: block;
  margin-top: 8rpx;
  font-size: 28rpx;
  font-weight: 600;
  color: var(--brand-primary-deep);
}

.action-row {
  display: flex;
  gap: 12rpx;
  margin-top: 20rpx;
}

.agreement-mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 90;
  padding: 24rpx;
}

.agreement-card {
  width: 100%;
  max-width: 680rpx;
  background: #ffffff;
  border-radius: 20rpx;
  padding: 24rpx;
  box-sizing: border-box;
}

.agreement-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #111827;
}

.agreement-version {
  display: block;
  margin-top: 8rpx;
  color: #6b7280;
  font-size: 22rpx;
}

.agreement-body {
  margin-top: 16rpx;
  height: 520rpx;
  border: 1px solid #e5e7eb;
  border-radius: 12rpx;
  padding: 16rpx;
  box-sizing: border-box;
}

.agreement-body-text {
  white-space: pre-wrap;
  font-size: 24rpx;
  color: #374151;
  line-height: 1.65;
}

.agreement-check {
  margin-top: 16rpx;
  display: flex;
  align-items: center;
  gap: 8rpx;
  color: #374151;
  font-size: 24rpx;
}

.agreement-actions {
  margin-top: 16rpx;
  display: flex;
  gap: 12rpx;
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
  background: var(--brand-primary-strong);
  color: #ffffff;
}

.ghost-btn {
  background: var(--brand-surface);
  color: var(--brand-primary-strong);
}

.warn-btn {
  background: #fff7ed;
  color: #c2410c;
}

.danger-btn {
  background: #fff1f2;
  color: #be123c;
}

.review-done-text {
  display: flex;
  align-items: center;
  min-height: 68rpx;
  padding: 0 18rpx;
  border-radius: 16rpx;
  background: rgba(var(--brand-primary-rgb), 0.08);
  color: var(--brand-primary-deep);
  font-size: 24rpx;
}

.amount-text {
  font-size: 30rpx;
  font-weight: 700;
  color: var(--brand-primary-deep);
}

.error-box {
  margin-top: 20rpx;
}

.skeleton-line { border-radius: 18rpx; }
.title-line { width: 48%; height: 40rpx; }
.subtitle-line { width: 30%; height: 28rpx; margin-top: 16rpx; }
.content-line { margin-top: 18rpx; height: 30rpx; }
.content-line.short { width: 72%; }
</style>

