<template>
  <view class="page">
    <view class="hero feedback-card">
      <text class="hero-title">设置与帮助</text>
      <text class="hero-subtitle">账号安全、通知管理、协议规则与客服</text>
    </view>

    <view v-for="group in groups" :key="group.title" class="group-card feedback-card">
      <text class="group-title">{{ group.title }}</text>

      <view v-for="item in group.items" :key="item.key" class="row-wrap">
        <view v-if="item.type === 'switch'" class="setting-row">
          <view class="setting-copy">
            <text class="setting-title">{{ item.title }}</text>
            <text class="setting-desc">{{ item.desc }}</text>
          </view>
          <switch color="#9d81e0" :checked="hapticsEnabled" @change="onHapticsChange" />
        </view>

        <button
          v-else
          class="menu-item feedback-button"
          hover-class="none"
          @click="handleItem(item)"
        >
          <view class="setting-copy">
            <text class="setting-title">{{ item.title }}</text>
            <text class="setting-desc">{{ item.desc }}</text>
          </view>
          <text class="menu-arrow">›</text>
        </button>
      </view>
    </view>

    <view class="about-card feedback-card">
      <text class="about-title">关于云天鸽学习</text>
      <text class="about-text">平台名称：云天鸽学习</text>
      <text class="about-text">覆盖区域：港中深、南科大、深大、深技大以及全深圳大学城周边</text>
      <text class="about-text">版本号：v{{ versionName }}</text>
    </view>

    <FeedbackDialog v-model="feedbackVisible" source-page="settings_help" />
  </view>
</template>

<script setup>
import { computed, ref } from "vue";

import manifest from "@/manifest.json";
import { getStudentVerificationStatus } from "@/api/student-verification";
import FeedbackDialog from "@/components/FeedbackDialog.vue";
import { SUBSCRIBE_TEMPLATE_KEYS } from "@/config/subscribe-message";
import { useSessionStore } from "@/store/session";
import { getEmployerRoleLabel } from "@/utils/employer-identity";
import { triggerHaptic } from "@/utils/haptics";
import { requestSceneSubscribeMessage } from "@/utils/subscribe-message";
import { openCustomerServiceChat } from "@/utils/wechat";

const session = useSessionStore();
const feedbackVisible = ref(false);
const versionName = manifest?.versionName || "1.0.0";

const isAuthenticated = computed(() => !!session.state.isAuthenticated);
const isTeacher = computed(() => session.state.role === "teacher");
const hapticsEnabled = computed(() => session.state.hapticsEnabled);
const me = computed(() => session.state.me || {});
const verificationTitle = computed(() => (isTeacher.value ? "学生认证" : "认证信息"));
const displayName = computed(() => {
  const current = me.value;
  return current.real_name || current.nickname || current.username || "未填写";
});
const identityLabel = computed(() => {
  if (isTeacher.value) return "老师身份";
  return getEmployerRoleLabel(me.value.employer_identity, "家长/学生身份");
});
const maskedPhone = computed(() => {
  const value = String(me.value.phone || "");
  if (value.length < 7) return value || "未绑定";
  return `${value.slice(0, 3)}****${value.slice(-4)}`;
});
const wechatBindingText = computed(() => {
  if (me.value.wechat_openid) return "已绑定当前微信账号";
  if (isAuthenticated.value) return "当前登录态可用";
  return "未登录";
});
const verificationSummary = computed(() => {
  const studentVerification = me.value.student_verification || {};
  const schoolName = me.value.verified_school_name || studentVerification.school_name || "";
  if (me.value.is_student_verified || studentVerification.is_verified) {
    return schoolName ? `已认证 · ${schoolName}` : "已认证";
  }
  return schoolName ? `${schoolName} · 审核中` : "暂未认证";
});

const groups = computed(() => [
  {
    title: "账号与认证",
    items: [
      { key: "profile", title: "个人资料", desc: `${displayName.value} · 查看和完善基础资料` },
      { key: "identity", title: "身份信息", desc: identityLabel.value },
      { key: "phone", title: "手机号绑定", desc: maskedPhone.value },
      { key: "wechat", title: "微信绑定", desc: wechatBindingText.value },
      { key: "verification", title: verificationTitle.value, desc: verificationSummary.value },
    ],
  },
  {
    title: "通知管理",
    items: [
      { key: "subscribe", title: "微信订阅消息", desc: "开启订单、支付、审核、退款提醒" },
      { key: "haptics", type: "switch", title: "微信振动反馈", desc: "仅在微信小程序的明确交互中触发，可随时关闭" },
    ],
  },
  {
    title: "安全与隐私",
    items: [
      { key: "contact_protection", title: "联系方式保护说明", desc: "了解联系方式释放和保护规则" },
      { key: "privacy_settings", title: "隐私设置", desc: "管理资料展示范围" },
      { key: "blacklist", title: "黑名单", desc: "管理已拉黑用户" },
      { key: "report", title: "举报与投诉", desc: "查看举报记录或提交问题" },
      { key: "cancel_account", title: "注销账号", desc: "申请注销当前账号" },
    ],
  },
  {
    title: "协议与规则",
    items: [
      { key: "user_agreement", title: "用户协议", desc: "查看平台用户服务协议" },
      { key: "privacy_policy", title: "隐私政策", desc: "查看平台隐私政策" },
      { key: "deposit_agreement", title: "防欺诈保证金协议", desc: "查看保证金支付和退回规则" },
      { key: "service_fee_agreement", title: "信息服务费协议", desc: "查看信息服务费说明" },
      { key: "complaint_agreement", title: "投诉与举报规则", desc: "查看投诉、证据与处理规则" },
      { key: "platform_rules", title: "平台规则说明", desc: "查看联系方式保护和站内流程说明" },
    ],
  },
  {
    title: "帮助与客服",
    items: [
      { key: "faq", title: "常见问题", desc: "保证金、信息费、退款、联系方式释放" },
      { key: "customer_service", title: "联系客服", desc: "遇到问题可联系平台处理" },
      { key: "feedback", title: "意见反馈", desc: "提交问题、异常或改进建议" },
    ],
  },
]);

function ensureAuthed(message = "请先登录") {
  if (!isAuthenticated.value) {
    uni.showToast({ title: message, icon: "none" });
    return false;
  }
  return true;
}

function showBuildingToast() {
  triggerHaptic("tap");
  uni.showToast({ title: "功能建设中", icon: "none" });
}

function openFeedback() {
  if (!ensureAuthed("请先登录后再提交反馈")) return;
  triggerHaptic("tap");
  feedbackVisible.value = true;
}

function openAgreement(type) {
  uni.navigateTo({ url: `/pages/agreement/index?type=${encodeURIComponent(type)}` });
}

function openProfile() {
  if (!ensureAuthed()) return;
  triggerHaptic("tap");
  if (isTeacher.value) {
    uni.navigateTo({ url: "/packageProfile/resume" });
    return;
  }
  uni.switchTab({ url: "/pages/profile/index" });
}

function openVerification() {
  if (!ensureAuthed()) return;
  triggerHaptic("tap");
  if (isTeacher.value) {
    uni.navigateTo({ url: "/packageProfile/student-verification" });
    return;
  }
  showBuildingToast();
}

async function requestSubscribeNotifications() {
  if (!ensureAuthed("请先登录后再开启通知")) return;
  triggerHaptic("tap");
  const templateKeys = [
    SUBSCRIBE_TEMPLATE_KEYS.ORDER_STATUS,
    SUBSCRIBE_TEMPLATE_KEYS.PAYMENT_RESULT,
    SUBSCRIBE_TEMPLATE_KEYS.REFUND_RESULT,
  ];
  if (isTeacher.value) {
    templateKeys.push(SUBSCRIBE_TEMPLATE_KEYS.APPLICATION_RESULT, SUBSCRIBE_TEMPLATE_KEYS.AUDIT_PASSED);
  }

  try {
    const result = await requestSceneSubscribeMessage({
      scene: "settings_help_notifications",
      templateKeys,
    });
    const accepted = Object.values(result?.result || {}).some((value) => value === "accept");
    uni.showToast({
      title: accepted ? "已发起订阅授权" : "请在微信授权提醒中确认",
      icon: "none",
    });
  } catch (error) {
    uni.showToast({ title: "通知授权暂不可用", icon: "none" });
  }
}

async function openCustomerService() {
  triggerHaptic("tap");
  try {
    await openCustomerServiceChat();
  } catch (error) {
    uni.showToast({ title: "当前环境暂不支持客服会话，请先提交反馈", icon: "none" });
  }
}

function onHapticsChange(event) {
  const enabled = !!event?.detail?.value;
  session.setHapticsEnabled(enabled);
  if (enabled) {
    triggerHaptic("success");
  }
  uni.showToast({
    title: enabled ? "已开启振动反馈" : "已关闭振动反馈",
    icon: "none",
  });
}

function confirmCancelAccount() {
  if (!ensureAuthed()) return;
  triggerHaptic("tap");
  uni.showModal({
    title: "注销账号",
    content: "注销申请需要人工核验，当前暂不支持自助处理。是否继续查看处理方式？",
    confirmText: "继续",
    success: ({ confirm }) => {
      if (!confirm) return;
      uni.showToast({ title: "请联系客服处理", icon: "none" });
    },
  });
}

function showInfoModal({ title, lines, confirmText, onConfirm, showCancel = true }) {
  uni.showModal({
    title,
    content: lines.filter(Boolean).join("\n"),
    confirmText: confirmText || "我知道了",
    showCancel,
    success: ({ confirm }) => {
      if (confirm && typeof onConfirm === "function") {
        onConfirm();
      }
    },
  });
}

function showProfileInfo() {
  if (!ensureAuthed()) return;
  triggerHaptic("tap");
  showInfoModal({
    title: "个人资料",
    lines: [
      `姓名：${displayName.value}`,
      `身份：${identityLabel.value}`,
      `手机号：${maskedPhone.value}`,
      `学校：${me.value.verified_school_name || me.value.school_name || "未填写"}`,
    ],
    confirmText: "去查看",
    onConfirm: openProfile,
  });
}

function showIdentityInfo() {
  if (!ensureAuthed()) return;
  triggerHaptic("tap");
  showInfoModal({
    title: "身份信息",
    lines: [
      `当前身份：${identityLabel.value}`,
      "一个手机号仅绑定一种身份，选择后不可随意切换。",
      "如需特殊处理，请联系客服。",
    ],
    showCancel: false,
  });
}

function showPhoneInfo() {
  if (!ensureAuthed()) return;
  triggerHaptic("tap");
  showInfoModal({
    title: "手机号绑定",
    lines: [
      `当前绑定手机号：${maskedPhone.value}`,
      "当前暂不支持自助更换绑定手机号。",
      "如需处理，请联系客服。",
    ],
    showCancel: false,
  });
}

function showWechatInfo() {
  if (!ensureAuthed()) return;
  triggerHaptic("tap");
  const bindingStatus = me.value.wechat_openid ? "已绑定" : "当前登录态可用";
  showInfoModal({
    title: "微信绑定",
    lines: [
      `绑定状态：${bindingStatus}`,
      "当前账号支持微信快捷登录。",
      "如需调整绑定关系，请联系客服处理。",
    ],
    showCancel: false,
  });
}

async function showVerificationInfo() {
  if (!ensureAuthed()) return;
  triggerHaptic("tap");

  let status = me.value.student_verification || {};
  try {
    const remoteStatus = await getStudentVerificationStatus();
    if (remoteStatus && typeof remoteStatus === "object") {
      status = remoteStatus;
    }
  } catch (error) {
    // Fall back to cached session info when the status API is unavailable.
  }

  const verified = !!(status.is_verified || me.value.is_student_verified);
  const schoolName = status.school_name || me.value.verified_school_name || me.value.school_name || "未填写";
  const schoolEmail = status.school_email || "未填写";
  const reviewedAt = status.verified_at || status.updated_at || "";

  showInfoModal({
    title: verificationTitle.value,
    lines: [
      `认证状态：${verified ? "已认证" : "暂未认证"}`,
      `学校信息：${schoolName}`,
      `认证邮箱：${schoolEmail}`,
      reviewedAt ? `最近更新：${String(reviewedAt).replace("T", " ").slice(0, 16)}` : "",
    ],
    confirmText: isTeacher.value ? "去查看" : "我知道了",
    onConfirm: isTeacher.value ? openVerification : undefined,
    showCancel: !!isTeacher.value,
  });
}

function handleItem(item) {
  switch (item.key) {
    case "profile":
      showProfileInfo();
      return;
    case "identity":
      showIdentityInfo();
      return;
    case "phone":
      showPhoneInfo();
      return;
    case "wechat":
      showWechatInfo();
      return;
    case "privacy_settings":
    case "blacklist":
      showBuildingToast();
      return;
    case "verification":
      showVerificationInfo();
      return;
    case "subscribe":
      requestSubscribeNotifications();
      return;
    case "contact_protection":
      triggerHaptic("tap");
      openAgreement("platform_rules");
      return;
    case "report":
      openFeedback();
      return;
    case "cancel_account":
      confirmCancelAccount();
      return;
    case "user_agreement":
      triggerHaptic("tap");
      uni.navigateTo({ url: "/pages/agreement/user-agreement" });
      return;
    case "privacy_policy":
      triggerHaptic("tap");
      uni.navigateTo({ url: "/pages/agreement/privacy-policy" });
      return;
    case "deposit_agreement":
      triggerHaptic("tap");
      openAgreement("deposit");
      return;
    case "service_fee_agreement":
      triggerHaptic("tap");
      openAgreement("service_fee");
      return;
    case "complaint_agreement":
      triggerHaptic("tap");
      openAgreement("complaint");
      return;
    case "platform_rules":
      triggerHaptic("tap");
      openAgreement("platform_rules");
      return;
    case "faq":
      triggerHaptic("tap");
      uni.navigateTo({ url: "/packageProfile/help-faq" });
      return;
    case "customer_service":
      openCustomerService();
      return;
    case "feedback":
      openFeedback();
      return;
    default:
      showBuildingToast();
  }
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background:
    radial-gradient(circle at 88% 0, rgba(var(--brand-primary-rgb), 0.08), rgba(var(--brand-primary-rgb), 0) 24%),
    linear-gradient(180deg, #faf8fe 0%, #f6f4fa 34%, #f6f4fa 100%);
}

.hero,
.group-card,
.about-card {
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
}

.group-card,
.about-card {
  margin-top: 24rpx;
}

.hero-title,
.group-title,
.about-title,
.setting-title {
  display: block;
  color: #2e1065;
}

.hero-title {
  font-size: 36rpx;
  font-weight: 700;
}

.hero-subtitle,
.setting-desc,
.about-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: #6b7280;
}

.group-title,
.about-title {
  margin-bottom: 8rpx;
  font-size: 30rpx;
  font-weight: 700;
}

.row-wrap + .row-wrap {
  border-top: 1rpx solid #f0eaf8;
}

.menu-item,
.setting-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18rpx;
  width: 100%;
  min-height: 118rpx;
  padding: 22rpx 0;
  background: transparent;
  text-align: left;
}

.menu-item::after {
  border: none;
}

.setting-copy {
  flex: 1;
  min-width: 0;
}

.setting-title {
  font-size: 28rpx;
  font-weight: 600;
  line-height: 1.4;
}

.menu-arrow {
  flex-shrink: 0;
  color: #b39ddb;
  font-size: 34rpx;
  line-height: 1;
}

.about-text + .about-text {
  margin-top: 8rpx;
}

.about-card .about-text:nth-of-type(2) {
  display: none;
}
</style>
