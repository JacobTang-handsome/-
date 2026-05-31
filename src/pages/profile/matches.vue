<template>
  <view class="page">
    <view class="hero-card feedback-card">
      <text class="hero-title">鍚堜綔杩涘害</text>
      <text class="hero-subtitle">缁熶竴澶勭悊鑱旂郴璁板綍銆佸悎浣滄祦绋嬨€佽瘎浠峰弽棣堜笌寮傚父鐢宠瘔銆?/text>
    </view>

    <view v-if="showFreezeBanner" class="freeze-banner feedback-card">
      <text class="freeze-title">鑰佸笀璐﹀彿鍐荤粨涓?/text>
      <text class="freeze-text">
        鍐荤粨鑷?{{ freezeUntilText }}銆傚綋鍓嶄笉鑳藉彂璧锋柊鐨勮仈绯伙紝浣嗗凡鏈夊悎浣滄祦绋嬩粛鍙户缁鐞嗐€?      </text>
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
          <text class="state-title">鏆傛椂杩樻病鏈夋敹鍒拌仈绯?/text>
          <text class="state-subtitle">淇℃伅琚祻瑙堝苟鎻愪氦鍚庯紝杩欓噷浼氭樉绀鸿仈绯昏褰曘€?/text>
        </view>

        <view v-for="intent in receivedIntents" :key="intent.id" class="card feedback-card">
          <view class="row-between">
            <view>
              <text class="card-title">{{ intent.post_detail?.subject || "鏈懡鍚嶅笘瀛? }}</text>
              <text class="card-subtitle">鑱旂郴鏂癸細{{ displayUserName(intent.candidate_user_detail) }}</text>
            </view>
            <text class="status-chip">{{ formatIntentStatus(intent.status) }}</text>
          </view>
          <text class="meta-text">鎻愪氦鏃堕棿锛歿{ formatDateTime(intent.created_at) }}</text>
          <text class="meta-text">褰撳墠鏂瑰悜锛歿{ intent.post_detail?.post_type_display || "甯栧瓙" }}</text>

          <view v-if="intent.status === 'pending'" class="action-row">
            <button
              class="primary-btn small feedback-button"
              :class="{ 'is-pending': pendingIntentIds.includes(intent.id), 'is-disabled': pendingIntentIds.includes(intent.id) }"
              :disabled="pendingIntentIds.includes(intent.id)"
              @click="handleIntent(intent, 'select')"
            >
              {{ pendingIntentIds.includes(intent.id) ? "澶勭悊涓?.." : "纭骞惰繘鍏ュ悎浣? }}
            </button>
            <button
              class="ghost-btn small feedback-button"
              :class="{ 'is-disabled': pendingIntentIds.includes(intent.id) }"
              :disabled="pendingIntentIds.includes(intent.id)"
              @click="handleIntent(intent, 'reject')"
            >
              鎷掔粷
            </button>
          </view>

          <view v-else-if="intent.status === 'frozen'" class="inline-note">
            褰撳墠淇℃伅宸叉湁杩涜涓殑鍚堜綔娴佺▼锛岃繖浣嶇敤鎴锋鍦ㄧ瓑寰呭鐞嗐€?          </view>
        </view>
      </view>

      <view v-else-if="activeTab === 'sent'" class="list-wrap">
        <view v-if="sentIntents.length === 0" class="state-box feedback-card">
          <text class="state-title">浣犺繕娌℃湁鍙戣捣鑱旂郴</text>
          <text class="state-subtitle">鍙互浠庨椤垫垨鎼滅储椤电偣鍑烩€滃彂璧疯仈绯烩€濄€?/text>
        </view>

        <view v-for="intent in sentIntents" :key="intent.id" class="card feedback-card">
          <view class="row-between">
            <view>
              <text class="card-title">{{ intent.post_detail?.subject || "鏈懡鍚嶅笘瀛? }}</text>
              <text class="card-subtitle">鍙戝竷鑰咃細{{ displayUserName(intent.publisher_user_detail) }}</text>
            </view>
            <text class="status-chip">{{ formatIntentStatus(intent.status) }}</text>
          </view>
          <text class="meta-text">鎻愪氦鏃堕棿锛歿{ formatDateTime(intent.created_at) }}</text>

          <view v-if="['pending', 'frozen'].includes(intent.status)" class="action-row">
            <button
              class="ghost-btn small feedback-button"
              :class="{ 'is-pending': pendingIntentIds.includes(intent.id), 'is-disabled': pendingIntentIds.includes(intent.id) }"
              :disabled="pendingIntentIds.includes(intent.id)"
              @click="handleIntent(intent, 'withdraw')"
            >
              {{ pendingIntentIds.includes(intent.id) ? "澶勭悊涓?.." : "鎾ゅ洖" }}
            </button>
          </view>
        </view>
      </view>

      <view v-else-if="activeTab === 'orders'" class="list-wrap">
        <view v-if="orders.length === 0" class="state-box feedback-card">
          <text class="state-title">浣犺繕娌℃湁鍚堜綔璁板綍</text>
          <text class="state-subtitle">鍙屾柟纭鑱旂郴鍚庯紝绯荤粺浼氳嚜鍔ㄥ垱寤哄悎浣滄祦绋嬨€?/text>
        </view>

        <view v-for="order in orders" :key="order.id" class="card feedback-card">
          <view class="row-between">
            <view>
              <text class="card-title">{{ order.post_detail?.subject || "鏈懡鍚嶅笘瀛? }}</text>
              <text class="card-subtitle">{{ order.viewer_side === "publisher" ? "浣犳槸淇℃伅鍙戝竷鏂? : "浣犳槸鑱旂郴鏂? }}</text>
            </view>
            <text class="status-chip strong">{{ formatOrderStatus(order.status) }}</text>
          </view>

          <view class="info-grid">
            <text class="meta-text">瀵规柟锛歿{ counterpartyName(order) }}</text>
            <text class="meta-text">鍙戝竷鏂逛繚璇侀噾锛毬{ formatMoney(order.publisher_deposit_amount) }}</text>
            <text class="meta-text">鑱旂郴鏂逛繚璇侀噾锛毬{ formatMoney(order.candidate_deposit_amount) }}</text>
            <text v-if="getPaymentCountdownText(order)" class="meta-text">{{ getPaymentCountdownText(order) }}</text>
            <text v-if="getProtectionCountdownText(order)" class="meta-text">{{ getProtectionCountdownText(order) }}</text>
            <text class="meta-text">
              鍐烽潤鎴锛歿{ order.cooling_off_until ? formatDateTime(order.cooling_off_until) : "鏆傛棤" }}
            </text>
          </view>

          <view v-if="order.contact_phone_visible" class="contact-box">
            <text class="contact-label">宸茶В閿佽仈绯绘柟寮?/text>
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
              {{ pendingOrderIds.includes(order.id) ? "澶勭悊涓?.." : "鏀粯鍙戝竷鏂逛繚璇侀噾" }}
            </button>
            <button
              v-if="canPayCandidateDeposit(order)"
              class="primary-btn small feedback-button"
              :class="{ 'is-pending': pendingOrderIds.includes(order.id), 'is-disabled': pendingOrderIds.includes(order.id) }"
              :disabled="pendingOrderIds.includes(order.id)"
              @click="handleOrderAction(order, 'payCandidateDeposit')"
            >
              {{ pendingOrderIds.includes(order.id) ? "澶勭悊涓?.." : "鏀粯鑱旂郴鏂逛繚璇侀噾" }}
            </button>
            <button
              v-if="canPayInfoFee(order)"
              class="primary-btn small feedback-button"
              :class="{ 'is-pending': pendingOrderIds.includes(order.id), 'is-disabled': pendingOrderIds.includes(order.id) }"
              :disabled="pendingOrderIds.includes(order.id)"
              @click="handleOrderAction(order, 'payInfoFee')"
            >
              {{ pendingOrderIds.includes(order.id) ? "澶勭悊涓?.." : "鏀粯淇℃伅鏈嶅姟璐?29.9 鍏? }}
            </button>
            <button
              v-if="canConfirmSuccess(order)"
              class="ghost-btn small feedback-button"
              :class="{ 'is-pending': pendingOrderIds.includes(order.id), 'is-disabled': pendingOrderIds.includes(order.id) }"
              :disabled="pendingOrderIds.includes(order.id)"
              @click="handleOrderAction(order, 'confirmSuccess')"
            >
              {{ pendingOrderIds.includes(order.id) ? "澶勭悊涓?.." : "纭鎴愪氦" }}
            </button>
            <button
              v-if="canConfirmFail(order)"
              class="warn-btn small feedback-button"
              :class="{ 'is-pending': pendingOrderIds.includes(order.id), 'is-disabled': pendingOrderIds.includes(order.id) }"
              :disabled="pendingOrderIds.includes(order.id)"
              @click="handleOrderAction(order, 'confirmFail')"
            >
              {{ pendingOrderIds.includes(order.id) ? "澶勭悊涓?.." : "鍗忓晢澶辫触" }}
            </button>
            <button v-if="canReview(order)" class="ghost-btn small feedback-button" @click="openReviewDialog(order)">鍐欒瘎浠?/button>
            <text v-else-if="order.status === 'completed'" class="review-done-text">{{ reviewStatusText(order) }}</text>
            <button v-if="canReport(order)" class="danger-btn small feedback-button" @click="openReportDialog(order)">璺冲崟涓炬姤</button>
          </view>
        </view>
      </view>

      <view v-else class="list-wrap">
        <view v-if="walletLedgers.length === 0" class="state-box feedback-card">
          <text class="state-title">浣犺繕娌℃湁璧勯噾娴佹按</text>
          <text class="state-subtitle">淇濊瘉閲戙€侀€€娆俱€佷俊鎭垂鍜屽弽棣堝鍔遍兘浼氭樉绀哄湪杩欓噷銆?/text>
        </view>

        <view v-for="ledger in walletLedgers" :key="ledger.id" class="card feedback-card">
          <view class="row-between">
            <text class="card-title">{{ formatLedgerType(ledger.entry_type) }}</text>
            <text class="amount-text">楼{{ formatMoney(ledger.amount) }}</text>
          </view>
          <text class="meta-text">{{ ledger.description || "鏆傛棤璇存槑" }}</text>
          <text class="meta-text">鏃堕棿锛歿{ formatDateTime(ledger.created_at) }}</text>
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
            :class="{ 'is-disabled': !agreementDialog.scrolledToBottom || !agreementDialog.checked }"
            :disabled="!agreementDialog.scrolledToBottom || !agreementDialog.checked"
            @click="confirmAgreementDialog"
          >
            同意并继续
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
  if (!session.state.freezeUntil) return "鏈煡";
  const date = new Date(session.state.freezeUntil);
  if (Number.isNaN(date.getTime())) return "鏈煡";
  return date.toLocaleString("zh-CN");
});

const tabs = [
  { label: "鏀跺埌鐨勮仈绯?, value: "received" },
  { label: "鍙戣捣鐨勮仈绯?, value: "sent" },
  { label: "鍚堜綔娴佺▼", value: "orders" },
  { label: "璧勯噾娴佹按", value: "wallet" },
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
    loadError.value = "鍚堜綔鏁版嵁鍔犺浇澶辫触锛岃纭鍚庣鏈嶅姟鍜岀櫥褰曠姸鎬佹甯搞€?;
  } finally {
    loading.value = false;
  }
};

const normalizeRows = (payload) => (Array.isArray(payload) ? payload : payload?.results || []);

const formatDateTime = (value) => {
  if (!value) return "鏈煡";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "鏈煡";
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
    pending: "寰呭鐞?,
    selected: "宸查€変腑",
    rejected: "宸叉嫆缁?,
    withdrawn: "宸叉挙鍥?,
    frozen: "鑱旂郴澶勭悊涓?,
    closed_due_to_other_success: "鍥犱粬浜烘垚浜ゅ凡鍏抽棴",
  };
  return map[status] || status || "鏈煡";
};

const formatOrderStatus = (status) => {
  const map = {
    viewer_confirm_pending: "绛夊緟鑱旂郴鏂圭‘璁?,
    payment_pending: "绛夊緟浠樻",
    awaiting_publisher_deposit: "绛夊緟鍙戝竷鏂逛繚璇侀噾",
    publisher_deposit_paid: "鍙戝竷鏂逛繚璇侀噾宸蹭粯",
    awaiting_candidate_deposit: "绛夊緟鑱旂郴鏂逛繚璇侀噾",
    viewer_deposit_paid: "鑱旂郴鏂逛繚璇侀噾宸蹭粯",
    deposits_paid: "鍙屾柟淇濊瘉閲戝凡浠?,
    info_fee_pending: "绛夊緟淇℃伅鏈嶅姟璐?,
    info_fee_paid: "淇℃伅鏈嶅姟璐瑰凡浠?,
    contact_released: "鑱旂郴鏂瑰紡宸查噴鏀?,
    protection_active: "淇濋殰鏈熶腑",
    pending_success_confirmation: "寰呭弻鏂圭‘璁ゆ垚浜?,
    pending_fail_confirmation: "寰呯‘璁ゅ崗鍟嗗け璐?,
    cooling_off: "鍐烽潤鏈熶腑",
    completed: "宸插畬鎴?,
    failed_refunded: "澶辫触骞跺凡閫€娆?,
    cancelled_before_release: "宸插彇娑堬紙鏈噴鏀捐仈绯绘柟寮忥級",
    expired_before_payment: "浠樻瓒呮椂鍙栨秷",
    reported: "涓炬姤澶勭悊涓?,
    closed: "宸插叧闂?,
  };
  return map[status] || status || "鏈煡";
};

const formatLedgerType = (type) => {
  const map = {
    publisher_deposit_lock: "鍙戝竷鏂逛繚璇侀噾鍐荤粨",
    candidate_deposit_lock: "鑱旂郴鏂逛繚璇侀噾鍐荤粨",
    publisher_deposit_refund: "鍙戝竷鏂逛繚璇侀噾閫€鍥?,
    candidate_deposit_refund: "鑱旂郴鏂逛繚璇侀噾閫€鍥?,
    candidate_deposit_burn: "鑱旂郴鏂逛俊鎭垂鎵ｉ櫎",
    platform_info_fee_income: "骞冲彴淇℃伅璐规敹鍏?,
    report_bounty_reward: "涓炬姤濂栧姳",
    platform_penalty_income: "骞冲彴缃氭病鏀跺叆",
    manual_adjustment: "浜哄伐璋冭处",
  };
  return map[type] || type || "娴佹按";
};

const displayUserName = (detail) => detail?.nickname || detail?.phone || "鍖垮悕鐢ㄦ埛";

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
  if (mine && received) return "鍙屾柟璇勪环宸叉敹褰?;
  if (mine) return "鎴戠殑璇勪环宸叉敹褰?;
  if (received) return "瀵规柟宸茶瘎浠?;
  return "浜ゆ槗鎴愬姛鍚庡彲璇勪环";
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

const canReport = (order) => {
  if (!order.report_window_open || !order.cooling_off_until) return false;
  const deadline = new Date(order.cooling_off_until).getTime();
  return Number.isFinite(deadline) && deadline > Date.now();
};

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
  "骞冲彴鏀跺彇鐨勪俊鎭湇鍔¤垂锛岀敤浜庢彁渚涘鏁欎俊鎭挳鍚堛€佸弻鏂硅仈绯绘柟寮忎氦鎹€侀渶姹傚尮閰嶄笌娌熼€氭敮鎸佹湇鍔°€傜敤鎴锋敮浠樹俊鎭湇鍔¤垂骞惰幏寰楃浉搴旀挳鍚堜俊鎭悗锛岃涓哄钩鍙板凡瀹屾垚鏍稿績淇℃伅鏈嶅姟锛屽師鍒欎笂涓嶆敮鎸佹棤鐞嗙敱閫€娆俱€俓n\n濡傚洜骞冲彴鎻愪緵鐨勪俊鎭槑鏄鹃敊璇€佽櫄鍋囥€侀噸澶嶏紝鎴栧钩鍙版湭鑳藉疄闄呮彁渚涚害瀹氱殑淇℃伅鎾悎鏈嶅姟锛岀敤鎴峰彲鍦ㄨ瀹氭椂闂村唴鐢宠鏍告煡锛岀粡骞冲彴纭鍚庝簣浠ラ€€娆俱€佹崲鍗曟垨琛ュ伩銆?;

const confirmServiceFeeNotice = () =>
  new Promise((resolve) => {
    uni.showModal({
      title: "淇℃伅鏈嶅姟璐瑰０鏄?,
      content: SERVICE_FEE_NOTICE,
      confirmText: "纭鎴愪氦",
      cancelText: "鍐嶆兂鎯?,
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
      resolve,
      reject,
    };
  });

const closeAgreementDialog = () => {
  agreementDialog.value.visible = false;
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
    select: { fn: selectHireIntent, success: "宸茶繘鍏ュ悎浣滄祦绋? },
    reject: { fn: rejectHireIntent, success: "宸叉嫆缁? },
    withdraw: { fn: withdrawHireIntent, success: "宸叉挙鍥? },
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
    uni.showToast({ title: error.message || "鎿嶄綔澶辫触", icon: "none" });
  } finally {
    setPendingIntent(intent.id, false);
  }
};

const handleOrderAction = async (order, action) => {
  if (pendingOrderIds.value.includes(order.id)) return;
  const actionMap = {
    payPublisherDeposit: { fn: payPublisherDeposit, success: "宸叉敮浠樺彂甯冩柟淇濊瘉閲? },
    payCandidateDeposit: { fn: payCandidateDeposit, success: "宸叉敮浠樿仈绯绘柟淇濊瘉閲? },
    payInfoFee: { fn: payInfoFee, success: "宸叉敮浠樹俊鎭湇鍔¤垂" },
    confirmSuccess: { fn: confirmOrderSuccess, success: "宸茬‘璁ゆ垚浜? },
    confirmFail: { fn: confirmOrderFail, success: "宸叉彁浜ゅ崗鍟嗗け璐? },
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
      await ensureAgreementConsent(order, "info_fee_agreement", "viewer_info_fee_payment");
    }
    const paymentPayload = await runPaymentAction(() => current.fn(order.id));
    triggerHaptic("success");
    uni.showToast({ title: action.startsWith("pay") ? "鏀粯澶勭悊涓? : current.success, icon: "success" });
    if (action.startsWith("pay")) {
      await waitForPaymentConfirmation(paymentPayload?.payment_order_id, getPaymentOrder);
    }
    await loadAll();
    await session.refreshMe(true);
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error.message || "鎿嶄綔澶辫触", icon: "none" });
  } finally {
    setPendingOrder(order.id, false);
  }
};

const openReviewDialog = (order) => {
  triggerHaptic("tap");
  uni.showActionSheet({
    itemList: ["浜旀槦濂借瘎", "鍥涙槦璇勪环", "涓夋槦璇勪环"],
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
          tags: score >= 4 ? ["娌熼€氶『鐣?, "閰嶅悎鍙婃椂"] : ["寰呮敼杩?],
          content:
            score >= 4
              ? "鏈鍚堜綔娌熼€氶『鐣咃紝骞冲彴璁㈠崟娴佺▼娓呮櫚銆?
              : "鏈鍚堜綔鏁翠綋涓€鑸紝鍚庣画杩樺彲浠ョ户缁（鍚堛€?,
        });
        triggerHaptic("success");
        uni.showToast({ title: "璇勪环宸叉彁浜?, icon: "success" });
        await loadAll();
        await session.refreshMe(true);
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: error.message || "璇勪环澶辫触", icon: "none" });
      }
    },
  });
};

const openReportDialog = (order) => {
  triggerHaptic("tap");
  const reportedUser =
    order.viewer_side === "publisher" ? order.candidate_user : order.publisher_user;
  uni.showActionSheet({
    itemList: ["绉佷笅璺冲崟", "鎭舵剰杩濈害", "娌熼€氭璇?],
    success: async (res) => {
      const reasons = ["bypass_trade", "malicious_breach", "communication_fraud"];
      try {
        await reportMatchOrder(order.id, {
          reported_user: reportedUser,
          reason_type: reasons[res.tapIndex] || "bypass_trade",
          evidence_urls: [],
        });
        triggerHaptic("success");
        uni.showToast({ title: "涓炬姤宸叉彁浜?, icon: "success" });
        await loadAll();
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: error.message || "涓炬姤澶辫触", icon: "none" });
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

