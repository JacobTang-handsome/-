<template>
  <view class="page">
    <view v-if="loading" class="card loading-card">
      <text class="status-title">加载中...</text>
    </view>

    <template v-else-if="order">
      <view class="status-card">
        <view class="row-between">
          <view class="status-main">
            <text class="status-kicker">{{ order.status_tag }}</text>
            <text class="status-title">{{ order.display_status }}</text>
          </view>
          <button class="guide-btn" @click="openGuide">流程图解</button>
        </view>
        <text class="status-desc">{{ order.status_description }}</text>
        <text v-if="order.payment_remaining_seconds > 0" class="status-countdown">48小时付款期剩余：{{ formatRemainingSeconds(order.payment_remaining_seconds) }}</text>
        <text v-if="order.protection_remaining_seconds > 0" class="status-countdown">72小时联系保障剩余：{{ formatRemainingSeconds(order.protection_remaining_seconds) }}</text>
        <view class="overview-grid">
          <view class="overview-item">
            <text class="overview-label">标题</text>
            <text class="overview-value">{{ order.title || "未命名帖子" }}</text>
          </view>
          <view class="overview-item">
            <text class="overview-label">当前身份</text>
            <text class="overview-value">{{ order.current_user_role === "publisher" ? "信息发布方" : "浏览联系方" }}</text>
          </view>
          <view class="overview-item">
            <text class="overview-label">发布方</text>
            <text class="overview-value">{{ order.publisher_name || "匿名用户" }}</text>
          </view>
          <view class="overview-item">
            <text class="overview-label">浏览联系方</text>
            <text class="overview-value">{{ order.candidate_name || "匿名用户" }}</text>
          </view>
        </view>
        <view class="status-note">
          <text class="overview-label">当前提示</text>
          <text class="status-note-text">{{ order.next_action_text || "当前流程信息已更新，请以下方状态和规则说明为准。" }}</text>
        </view>
      </view>

      <view class="card section-card">
        <text class="section-title">流程进度</text>
        <view v-for="(step, index) in resolvedFlowSteps" :key="step.key" class="step-row">
          <view class="step-rail">
            <view class="step-dot" :class="`is-${step.status}`">{{ index + 1 }}</view>
            <view v-if="index !== resolvedFlowSteps.length - 1" class="step-line" :class="`is-${step.status}`"></view>
          </view>
          <view class="step-content">
            <text class="step-title">{{ step.title }}</text>
            <text class="step-status">{{ stepStatusText(step.status) }}</text>
          </view>
        </view>
      </view>

      <view class="card section-card">
        <text class="section-title">付款说明</text>
        <text class="line first-line">付款顺序：发布方保证金 → 浏览方保证金 → 信息服务费 → 释放联系方式</text>
        <text class="line">发布方防欺诈保证金：¥{{ formatMoney(order.publisher_deposit_amount) }}</text>
        <text class="line">浏览联系方防欺诈保证金：¥{{ formatMoney(order.candidate_deposit_amount) }}</text>
        <text class="line">信息服务费：¥{{ formatMoney(order.info_fee_amount) }}</text>
        <text class="line emphasis-line">当前等待：{{ order.display_status }}</text>
        <text class="hint-text">{{ order.next_action_text }}</text>
      </view>

      <view class="card section-card contact-card">
        <text class="section-title">联系方式</text>
        <template v-if="order.contact_info">
          <text class="line first-line">{{ order.contact_info.publisher_name }}：{{ order.contact_info.publisher_phone }}</text>
          <text class="line">{{ order.contact_info.candidate_name }}：{{ order.contact_info.candidate_phone }}</text>
          <text class="line emphasis-line" v-if="order.protection_remaining_seconds > 0">保障期剩余：{{ formatRemainingSeconds(order.protection_remaining_seconds) }}</text>
          <view class="chip-row">
            <button class="mini-btn" @click="copyText(order.contact_info.viewer_phone_visible)">复制当前可见号码</button>
            <button class="mini-btn ghost" @click="makePhoneCall(order.contact_info.viewer_phone_visible)">拨打电话</button>
          </view>
        </template>
        <template v-else>
          <text class="line first-line">联系方式将在信息服务费支付成功后显示。</text>
          <text class="hint-text">付款完成前，双方联系方式不会释放。</text>
        </template>
      </view>

      <view class="card section-card">
        <text class="section-title">规则说明</text>
        <view v-for="item in ruleItems" :key="item.key" class="rule-item">
          <view class="rule-head" @click="toggleRule(item.key)">
            <text class="rule-title">{{ item.title }}</text>
            <text class="rule-toggle">{{ expandedRule === item.key ? "收起" : "展开" }}</text>
          </view>
          <text v-if="expandedRule === item.key" class="rule-body">{{ item.body }}</text>
        </view>
      </view>
    </template>

    <view v-if="order" class="footer-spacer"></view>

    <view v-if="order" class="footer-bar">
      <button
        v-if="order.can_view_contact"
        class="footer-btn secondary"
        @click="scrollToContact"
      >
        查看联系方式
      </button>
      <button
        v-if="order.can_complain"
        class="footer-btn warn"
        @click="openComplaintSubmit"
      >
        我要投诉
      </button>
      <button
        v-if="showFooterPrimaryAction"
        class="footer-btn primary"
        :class="{ disabled: actionDisabled || submitting }"
        :disabled="actionDisabled || submitting"
        @click="handlePrimaryAction"
      >
        {{ submitting ? "处理中..." : primaryActionText }}
      </button>
    </view>

    <view v-if="agreementDialog.visible" class="agreement-mask">
      <view class="agreement-card">
        <text class="agreement-title">{{ agreementDialog.title }}</text>
        <text class="agreement-version">{{ agreementDialog.version }}</text>
        <scroll-view class="agreement-body" scroll-y @scrolltolower="onAgreementScrollToBottom">
          <text class="agreement-body-text">{{ agreementDialog.body }}</text>
        </scroll-view>
        <label class="agreement-check">
          <switch :checked="agreementDialog.checked" @change="toggleAgreementChecked" color="#7c3aed" />
          <text>我已阅读并同意协议全文</text>
        </label>
        <view class="agreement-actions">
          <button class="mini-btn ghost" @click="cancelAgreementDialog">取消</button>
          <button
            class="mini-btn"
            :class="{ disabled: !agreementDialog.scrolledToBottom || !agreementDialog.checked || agreementDialog.confirming }"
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
import { computed, ref } from "vue";
import { onLoad, onShow } from "@dcloudio/uni-app";

import {
  confirmViewerContinue,
  createAgreementConsent,
  getCurrentAgreement,
  getMatchOrderDetail,
  getPaymentOrder,
  payCandidateDeposit,
  payInfoFee,
  payPublisherDeposit,
} from "@/api/transactions";
import { SUBSCRIBE_TEMPLATE_KEYS } from "@/config/subscribe-message";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";
import { formatMoney, formatRemainingSeconds, getOrderActionDisabled, getOrderPrimaryAction } from "@/utils/match-order";
import { runPaymentAction, waitForPaymentConfirmation } from "@/utils/payment";
import { requestSceneSubscribeMessage } from "@/utils/subscribe-message";

const session = useSessionStore();
const orderId = ref(0);
const loading = ref(true);
const submitting = ref(false);
const order = ref(null);
const expandedRule = ref("confirm");
const agreementDialog = ref({
  visible: false,
  title: "",
  version: "",
  body: "",
  checked: false,
  scrolledToBottom: false,
  confirming: false,
  resolve: null,
  reject: null,
});

const ruleItems = [
  {
    key: "confirm",
    title: "为什么要先确认继续？",
    body: "发布方选择你后，你需要先确认是否继续。确认继续后，订单进入48小时付款期。如果你不想继续，可以不确认，双方不会进入付款流程。",
  },
  {
    key: "payment",
    title: "付款顺序是什么？",
    body: "付款顺序如下：1. 发布方支付100元防欺诈保证金；2. 浏览联系方支付100元防欺诈保证金；3. 浏览联系方支付信息服务费；4. 信息服务费支付成功后，系统释放双方联系方式。",
  },
  {
    key: "protection",
    title: "72小时联系保障是什么？",
    body: "联系方式释放后，订单进入72小时联系保障期。平台保障联系方式真实有效、对方基本能联系上、核心信息没有严重虚假。平台不保证一定成交、试课满意、长期合作和后续履约。",
  },
  {
    key: "no_complaint",
    title: "没有投诉会怎样？",
    body: "如果72小时内没有投诉，订单自动完成，双方100元防欺诈保证金原路退回，信息服务费不退。",
  },
  {
    key: "complaint",
    title: "有投诉会怎样？",
    body: "如果72小时内有投诉，订单进入投诉处理，双方保证金和信息服务费先冻结，后台根据投诉结论处理。投诉成立时，守约方保证金退回，违规方保证金可扣；如果属于有效联系未完成，信息服务费可退。",
  },
  {
    key: "timeout",
    title: "超时未付款会怎样？",
    body: "如果48小时内没有完成应付环节，订单自动取消。联系方式未释放前，已支付款项会退款。超时取消不算违规，不直接扣保证金。",
  },
];

const primaryActionText = computed(() => getOrderPrimaryAction(order.value));
const actionDisabled = computed(() => submitting.value || getOrderActionDisabled(order.value));
const showFooterPrimaryAction = computed(() => Boolean(primaryActionText.value));
const resolvedFlowSteps = computed(() => {
  if (Array.isArray(order.value?.flow_steps) && order.value.flow_steps.length) {
    return order.value.flow_steps;
  }
  return buildFallbackFlowSteps(order.value);
});

const FLOW_STEP_TITLES = [
  "发布方发布帖子",
  "浏览联系方发送联系意向",
  "发布方选择意向人",
  "被选中的浏览联系方确认继续",
  "发布方支付防欺诈保证金",
  "浏览联系方支付防欺诈保证金",
  "浏览联系方支付信息服务费",
  "系统释放双方联系方式",
  "72小时联系保障",
  "自动完成 / 投诉处理",
];

const COMPLAINT_PHASE_STATUSES = new Set([
  "complaint_opened",
  "complaint_under_review",
  "complaint_extended",
  "complaint_resolved_valid",
  "complaint_resolved_invalid",
  "complaint_resolved_both_fault",
  "complaint_resolved_unable_to_determine",
]);

const CANCELLED_PHASE_STATUSES = new Set([
  "cancelled_before_release",
  "expired_before_payment",
  "refunding",
  "refunded",
  "partially_refunded",
  "failed_refunded",
  "closed",
]);

onLoad((query) => {
  orderId.value = Number(query?.orderId || 0);
});

onShow(async () => {
  if (orderId.value) {
    await loadOrder();
  }
});

async function loadOrder() {
  loading.value = true;
  try {
    order.value = await getMatchOrderDetail(orderId.value);
  } catch (error) {
    uni.showToast({ title: error.message || "合作流程加载失败", icon: "none" });
  } finally {
    loading.value = false;
  }
}

function stepStatusText(status) {
  return {
    done: "已完成",
    current: "进行中",
    pending: "待完成",
    cancelled: "已取消",
  }[status] || "待完成";
}

function buildFallbackFlowSteps(currentOrder) {
  if (!currentOrder) return [];

  const currentStep = Number(currentOrder.current_step) || 1;
  const rawStatus = currentOrder.raw_status || currentOrder.status || "";
  const isCancelled = CANCELLED_PHASE_STATUSES.has(rawStatus);
  const isCompleted = rawStatus === "completed";
  const isComplaint = COMPLAINT_PHASE_STATUSES.has(rawStatus);
  const publisherPaid = Boolean(currentOrder.publisher_deposit_paid || currentOrder.publisher_deposit_paid_at);
  const candidatePaid = Boolean(currentOrder.candidate_deposit_paid || currentOrder.candidate_deposit_paid_at);
  const infoFeePaid = Boolean(currentOrder.info_fee_paid || currentOrder.info_fee_paid_at);
  const contactReleased = Boolean(currentOrder.contact_released || currentOrder.contact_unlocked_at);

  return FLOW_STEP_TITLES.map((title, index) => {
    const stepNumber = index + 1;
    let status = "pending";

    if (stepNumber <= 3) {
      status = "done";
    } else if (isCancelled) {
      status = stepNumber >= currentStep ? "cancelled" : "done";
    } else if (isCompleted) {
      status = "done";
    } else if (isComplaint) {
      status = stepNumber === 10 ? "current" : "done";
    } else if (stepNumber === 4) {
      status = currentOrder.viewer_confirmed_at ? "done" : "current";
    } else if (stepNumber === 5) {
      status = publisherPaid ? "done" : currentStep === 5 ? "current" : "pending";
    } else if (stepNumber === 6) {
      status = candidatePaid ? "done" : currentStep === 6 ? "current" : "pending";
    } else if (stepNumber === 7) {
      status = infoFeePaid ? "done" : currentStep === 7 ? "current" : "pending";
    } else if (stepNumber === 8) {
      status = contactReleased ? "done" : currentStep === 8 ? "current" : "pending";
    } else if (stepNumber === 9) {
      status = isCompleted ? "done" : currentStep === 9 ? "current" : "pending";
    }

    return {
      key: `fallback_step_${stepNumber}`,
      title,
      status,
    };
  });
}

function toggleRule(key) {
  expandedRule.value = expandedRule.value === key ? "" : key;
}

function openGuide() {
  uni.navigateTo({
    url: `/packageProfile/match-flow-guide?orderId=${orderId.value}`,
  });
}

function scrollToContact() {
  uni.pageScrollTo({
    selector: ".contact-card",
    duration: 200,
  });
}

function copyText(value) {
  if (!value) return;
  uni.setClipboardData({ data: value });
}

function makePhoneCall(value) {
  if (!value) return;
  uni.makePhoneCall({ phoneNumber: value });
}

function openComplaintSubmit() {
  uni.navigateTo({
    url: `/packageProfile/complaint-submit?orderId=${orderId.value}`,
  });
}

async function handlePrimaryAction() {
  if (!order.value || actionDisabled.value) return;
  const action = order.value.next_action;
  if (action === "wait_other") return;
  if (action === "view_contact") {
    scrollToContact();
    return;
  }
  if (action === "view_complaint" && order.value.latest_complaint_id) {
    uni.navigateTo({
      url: `/packageProfile/complaint-detail?complaintId=${order.value.latest_complaint_id}`,
    });
    return;
  }
  if (action === "view_wallet" || action === "back_to_list") {
    uni.navigateBack();
    return;
  }

  const actionMap = {
    confirm_continue: { fn: confirmViewerContinue, success: "已进入48小时付款期" },
    pay_publisher_deposit: { fn: payPublisherDeposit, success: "已支付发布方防欺诈保证金" },
    pay_candidate_deposit: { fn: payCandidateDeposit, success: "已支付浏览联系方防欺诈保证金" },
    pay_info_fee: { fn: payInfoFee, success: "已支付信息服务费" },
  };
  const current = actionMap[action];
  if (!current) return;

  submitting.value = true;
  triggerHaptic("tap");
  try {
    if (action === "pay_publisher_deposit" || action === "pay_candidate_deposit") {
      await ensureAgreementConsent("anti_fraud_deposit_agreement", "deposit_payment");
    }
    if (action === "pay_info_fee") {
      const accepted = await confirmOfflineSafetyNotice();
      if (!accepted) {
        submitting.value = false;
        return;
      }
      await ensureAgreementConsent("info_fee_agreement", "viewer_info_fee_payment");
    }

    const result = action.startsWith("pay")
      ? await runPaymentAction(() => current.fn(orderId.value))
      : await current.fn(orderId.value);
    if (action.startsWith("pay")) {
      await waitForPaymentConfirmation(result?.payment_order_id, getPaymentOrder);
      await requestSceneSubscribeMessage({
        scene: `payment_after_${action}`,
        templateKeys: [SUBSCRIBE_TEMPLATE_KEYS.ORDER_STATUS],
      });
    }
    triggerHaptic("success");
    uni.showToast({ title: current.success, icon: "success" });
    await loadOrder();
    await session.refreshMe(true);
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error.message || "操作失败", icon: "none" });
  } finally {
    submitting.value = false;
  }
}

function confirmOfflineSafetyNotice() {
  return new Promise((resolve) => {
    uni.showModal({
      title: "线下安全提示",
      content: order.value?.safety_notice_text || "线下联系请勿提前转账，不点击陌生链接，不泄露验证码。",
      confirmText: "我已知晓",
      cancelText: "取消",
      success: (res) => resolve(!!res.confirm),
      fail: () => resolve(false),
    });
  });
}

function formatAgreementBody(agreement) {
  const raw = agreement?.content || agreement?.body || agreement?.text || "";
  return String(raw).replace(/\r\n/g, "\n").trim() || "请阅读并同意协议全文后继续支付。";
}

function openAgreementConsentDialog({ title, version, body }) {
  return new Promise((resolve, reject) => {
    agreementDialog.value = {
      visible: true,
      title,
      version,
      body,
      checked: false,
      scrolledToBottom: false,
      confirming: false,
      resolve,
      reject,
    };
  });
}

function onAgreementScrollToBottom() {
  agreementDialog.value.scrolledToBottom = true;
}

function toggleAgreementChecked(event) {
  agreementDialog.value.checked = typeof event?.detail?.value === "boolean" ? event.detail.value : !agreementDialog.value.checked;
}

function closeAgreementDialog() {
  agreementDialog.value.visible = false;
  agreementDialog.value.confirming = false;
}

function cancelAgreementDialog() {
  const reject = agreementDialog.value.reject;
  closeAgreementDialog();
  if (reject) reject(new Error("你已取消本次支付"));
}

function confirmAgreementDialog() {
  if (!agreementDialog.value.scrolledToBottom || !agreementDialog.value.checked || agreementDialog.value.confirming) return;
  agreementDialog.value.confirming = true;
  const resolve = agreementDialog.value.resolve;
  closeAgreementDialog();
  if (resolve) resolve(true);
}

async function ensureAgreementConsent(agreementType, scene) {
  const agreement = await getCurrentAgreement(agreementType);
  const version = agreement?.version || agreement?.agreement_version || "v1";
  await openAgreementConsentDialog({
    title: agreement?.title || "协议确认",
    version,
    body: formatAgreementBody(agreement),
  });
  const now = new Date().toISOString();
  await createAgreementConsent({
    order: orderId.value,
    agreement_type: agreementType,
    agreement_version: version,
    agreed_at: now,
    must_scroll_to_bottom: true,
    scrolled_to_bottom_at: now,
    checked_agreement_at: now,
    scene,
  });
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 20rpx 20rpx 0;
  box-sizing: border-box;
  background:
    radial-gradient(circle at top, rgba(var(--brand-primary-rgb), 0.12), transparent 34%),
    linear-gradient(180deg, var(--brand-surface) 0%, #ffffff 42%);
}

.card,
.status-card,
.agreement-card {
  margin-bottom: 16rpx;
  padding: 28rpx;
  border-radius: 28rpx;
  background: #ffffff;
  border: 1rpx solid #efe7ff;
  box-shadow: 0 12rpx 30rpx rgba(126, 105, 171, 0.08);
}

.status-card {
  background: #ffffff;
}

.row-between {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16rpx;
}

.status-kicker,
.section-title {
  display: block;
  color: #8b5cf6;
  font-size: 32rpx;
  font-weight: 700;
}

.rule-title {
  display: block;
  color: #8b5cf6;
  font-size: 25rpx;
  font-weight: 700;
}

.status-title {
  display: block;
  margin-top: 8rpx;
  color: #2e1065;
  font-size: 34rpx;
  font-weight: 700;
}

.status-desc,
.status-countdown,
.line,
.hint-text,
.step-status,
.rule-toggle,
.rule-body,
.agreement-version,
.agreement-body-text {
  display: block;
  color: #7c6f98;
  font-size: 24rpx;
  line-height: 1.7;
}

.section-card {
  padding: 30rpx 28rpx 32rpx;
}

.section-title {
  margin-bottom: 16rpx;
}

.status-desc,
.status-countdown {
  margin-top: 12rpx;
}

.overview-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18rpx 22rpx;
  margin-top: 24rpx;
}

.overview-item {
  min-width: 0;
}

.overview-label {
  display: block;
  color: #9a6df0;
  font-size: 22rpx;
  font-weight: 600;
}

.overview-value {
  display: block;
  margin-top: 8rpx;
  color: #2e1065;
  font-size: 26rpx;
  font-weight: 600;
  line-height: 1.5;
}

.status-note {
  margin-top: 24rpx;
  padding-top: 20rpx;
  border-top: 1rpx solid #f0e8ff;
}

.status-note-text {
  display: block;
  margin-top: 8rpx;
  color: #7c6f98;
  font-size: 24rpx;
  line-height: 1.7;
}

.guide-btn,
.mini-btn,
.footer-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 999rpx;
  font-size: 24rpx;
  font-weight: 600;
  text-align: center;
  line-height: 1;
}

.guide-btn,
.mini-btn {
  padding: 0 24rpx;
  height: 64rpx;
  background: #f4edff;
  color: #9f76f0;
  border: 1rpx solid #eadfff;
  box-shadow: none;
}

.mini-btn.ghost {
  background: #ffffff;
  border: 1rpx solid #eadfff;
  color: #9f76f0;
}

.line,
.hint-text {
  margin-top: 14rpx;
}

.first-line {
  margin-top: 2rpx;
}

.emphasis-line {
  color: #4c1d95;
  font-weight: 600;
}

.step-row {
  display: flex;
  gap: 16rpx;
  padding-top: 10rpx;
}

.step-rail {
  width: 56rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.step-dot {
  width: 40rpx;
  height: 40rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22rpx;
  font-weight: 700;
}

.step-dot.is-done {
  background: #dcfce7;
  color: #15803d;
}

.step-dot.is-current {
  background: rgba(159, 122, 234, 0.14);
  color: #7c3aed;
}

.step-dot.is-cancelled {
  background: #f3f4f6;
  color: #9ca3af;
}

.step-dot.is-pending {
  background: #f3f4f6;
  color: #6b7280;
}

.step-line {
  width: 4rpx;
  flex: 1;
  min-height: 44rpx;
  margin: 8rpx 0;
  background: #e5e7eb;
}

.step-line.is-done,
.step-line.is-current {
  background: #d6b8ff;
}

.step-content {
  flex: 1;
  padding-bottom: 26rpx;
}

.step-title {
  display: block;
  color: #2e1065;
  font-size: 28rpx;
  font-weight: 600;
}

.chip-row {
  display: flex;
  gap: 16rpx;
  margin-top: 22rpx;
}

.rule-item + .rule-item {
  margin-top: 18rpx;
}

.rule-head {
  display: flex;
  justify-content: space-between;
  gap: 16rpx;
  align-items: flex-start;
}

.rule-body {
  margin-top: 12rpx;
}

.footer-spacer {
  height: 170rpx;
}

.footer-bar {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  gap: 12rpx;
  padding: 20rpx 24rpx calc(20rpx + env(safe-area-inset-bottom));
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 -10rpx 28rpx rgba(126, 105, 171, 0.08);
}

.footer-btn {
  flex: 1;
  height: 84rpx;
}

.footer-btn.primary {
  background: #9f76f0;
  color: #ffffff;
  border: 1rpx solid #9f76f0;
  box-shadow: 0 10rpx 22rpx rgba(159, 118, 240, 0.18);
}

.footer-btn.secondary {
  background: #f4edff;
  color: #9f76f0;
  border: 1rpx solid #eadfff;
}

.footer-btn.warn {
  background: #f4edff;
  color: #9f76f0;
  border: 1rpx solid #eadfff;
}

.footer-btn.disabled {
  background: #e5e7eb;
  color: #9ca3af;
}

.agreement-mask {
  position: fixed;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 32rpx;
  background: rgba(46, 16, 101, 0.28);
}

.agreement-card {
  width: 100%;
  max-height: 78vh;
}

.agreement-title {
  display: block;
  color: #2e1065;
  font-size: 32rpx;
  font-weight: 700;
}

.agreement-body {
  height: 520rpx;
  margin: 20rpx 0;
  padding: 18rpx;
  border-radius: 20rpx;
  background: #faf7ff;
  border: 1rpx solid rgba(159, 122, 234, 0.12);
}

.agreement-check {
  display: flex;
  align-items: center;
  gap: 12rpx;
  color: #5b4a78;
  font-size: 24rpx;
}

.agreement-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12rpx;
  margin-top: 20rpx;
}
</style>
