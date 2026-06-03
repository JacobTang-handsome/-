<template>
  <view class="page">
    <view class="header">
      <text class="step">第 4 步</text>
      <text class="title">成为老师，需要填写基础资料</text>
      <text class="subtitle">完成学生认证后，你的资料会显示“已认证”标识，家长会更愿意联系你</text>
      <text class="delivery-note">验证码邮件可能需要 1-3 分钟送达。若未收到，请检查垃圾邮件或广告邮件。</text>
    </view>

    <view v-if="loading" class="card feedback-card">
      <text class="hint">正在读取认证状态...</text>
    </view>

    <view v-else-if="status.is_verified" class="card feedback-card verified-card">
      <text class="status-title">已完成邮箱认证</text>
      <view class="info-row">
        <text class="info-label">认证学校</text>
        <text class="info-value">{{ status.school_name || "-" }}</text>
      </view>
      <view class="info-row">
        <text class="info-label">认证邮箱</text>
        <text class="info-value">{{ status.school_email || "-" }}</text>
      </view>
      <view class="info-row">
        <text class="info-label">认证时间</text>
        <text class="info-value">{{ verifiedAtText }}</text>
      </view>
      <text class="safety-note">请勿填写手机号、微信号、详细住址等联系方式，确认订单后平台会引导双方安全联系。</text>
      <button class="primary-btn feedback-button" @click="goNext">下一步</button>
      <button class="text-btn feedback-button" @click="goBack">上一步</button>
    </view>

    <view v-else class="card feedback-card">
      <view class="field">
        <text class="label">学校邮箱</text>
        <input
          v-model="email"
          class="input"
          :disabled="sending || verifying"
          placeholder="例如：12345678@link.cuhk.edu.cn"
          placeholder-style="color:#94a3b8;"
          type="text"
          :cursor-spacing="32"
          :adjust-position="true"
        />
      </view>

      <button
        class="primary-btn feedback-button"
        :class="{ 'is-disabled': !canSend || sending }"
        :disabled="!canSend || sending"
        @click="sendCode"
      >
        {{ sendButtonText }}
      </button>

      <view v-if="schoolName" class="matched-school">
        <text>已识别学校：{{ schoolName }}</text>
      </view>

      <view class="field code-field">
        <text class="label">验证码</text>
        <input
          v-model="code"
          class="input"
          :disabled="verifying"
          placeholder="请输入 6 位验证码"
          placeholder-style="color:#94a3b8;"
          maxlength="6"
          type="number"
          :cursor-spacing="32"
          :adjust-position="true"
        />
      </view>

      <button
        class="verify-btn feedback-button"
        :class="{ 'is-disabled': !canVerify || verifying }"
        :disabled="!canVerify || verifying"
        @click="verifyCode"
      >
        {{ verifying ? "认证中..." : "确认认证" }}
      </button>

      <text v-if="message" class="message" :class="{ error: messageType === 'error' }">{{ message }}</text>
      <text v-if="debugCode" class="debug-code">开发验证码：{{ debugCode }}</text>
      <text class="safety-note">请勿填写手机号、微信号、详细住址等联系方式，确认订单后平台会引导双方安全联系。</text>
      <button class="skip-btn feedback-button" :disabled="sending || verifying" @click="skipStep">跳过认证</button>
    </view>
  </view>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from "vue";

import {
  getStudentVerificationStatus,
  sendStudentEmailCode,
  verifyStudentEmailCode,
} from "@/api/student-verification";
import { SUBSCRIBE_TEMPLATE_KEYS } from "@/config/subscribe-message";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";
import { markExtendedOnboardingSeen, saveOnboardingState } from "@/utils/onboarding";
import { requestSceneSubscribeMessage } from "@/utils/subscribe-message";

const session = useSessionStore();
const loading = ref(true);
const sending = ref(false);
const verifying = ref(false);
const countdown = ref(0);
const timer = ref(null);
const email = ref("");
const code = ref("");
const schoolName = ref("");
const message = ref("");
const messageType = ref("");
const debugCode = ref("");
const status = ref({
  is_verified: false,
  school_code: "",
  school_name: "",
  school_email: "",
  student_id: "",
  verified_at: null,
  verification_method: "",
});

const cleanEmail = computed(() => email.value.trim().toLowerCase());
const canSend = computed(() => cleanEmail.value.includes("@") && countdown.value <= 0);
const canVerify = computed(() => cleanEmail.value.includes("@") && /^[0-9]{6}$/.test(code.value));
const sendButtonText = computed(() => {
  if (sending.value) return "发送中...";
  if (countdown.value > 0) return `${countdown.value} 秒后重试`;
  return "发送验证码";
});
const verifiedAtText = computed(() => {
  if (!status.value.verified_at) return "-";
  const date = new Date(status.value.verified_at);
  if (Number.isNaN(date.getTime())) return "-";
  return date.toLocaleString("zh-CN");
});

function setMessage(text, type = "") {
  message.value = text;
  messageType.value = type;
}

function startCountdown(seconds = 60) {
  countdown.value = seconds;
  if (timer.value) clearInterval(timer.value);
  timer.value = setInterval(() => {
    countdown.value -= 1;
    if (countdown.value <= 0 && timer.value) {
      clearInterval(timer.value);
      timer.value = null;
    }
  }, 1000);
}

async function loadStatus() {
  loading.value = true;
  saveOnboardingState({ currentStep: "teacher-verification" });
  markExtendedOnboardingSeen(session.state.me);
  try {
    status.value = await getStudentVerificationStatus();
  } catch (error) {
    setMessage(error.message || "认证状态读取失败", "error");
  } finally {
    loading.value = false;
  }
}

function goNext() {
  saveOnboardingState({ currentStep: "teacher-profile" });
  uni.redirectTo({ url: "/pages/onboarding/teacher-profile" });
}

function goBack() {
  saveOnboardingState({ currentStep: "wechat" });
  uni.redirectTo({ url: "/pages/onboarding/wechat" });
}

function skipStep() {
  goNext();
}

async function sendCode() {
  if (!canSend.value || sending.value) return;
  sending.value = true;
  schoolName.value = "";
  debugCode.value = "";
  setMessage("");
  try {
    const result = await sendStudentEmailCode(cleanEmail.value);
    schoolName.value = result.school_name || "";
    debugCode.value = result.debug_code || "";
    setMessage(result.message || "验证码已发送");
    startCountdown(60);
    triggerHaptic("success");
  } catch (error) {
    triggerHaptic("error");
    setMessage(error.message || "验证码发送失败", "error");
  } finally {
    sending.value = false;
  }
}

async function verifyCode() {
  if (!canVerify.value || verifying.value) return;
  verifying.value = true;
  setMessage("");
  try {
    const result = await verifyStudentEmailCode({
      email: cleanEmail.value,
      code: code.value,
    });
    status.value = {
      is_verified: true,
      school_code: result.school_code,
      school_name: result.school_name,
      school_email: result.school_email,
      student_id: result.student_id,
      verified_at: new Date().toISOString(),
      verification_method: "school_email",
    };
    await session.refreshMe(true);
    await requestSceneSubscribeMessage({
      scene: "student_verification_submit",
      templateKeys: [
        SUBSCRIBE_TEMPLATE_KEYS.APPLICATION_RESULT,
        SUBSCRIBE_TEMPLATE_KEYS.AUDIT_PASSED,
      ],
    });
    triggerHaptic("success");
    uni.showToast({ title: "认证成功", icon: "success" });
  } catch (error) {
    triggerHaptic("error");
    setMessage(error.message || "认证失败", "error");
  } finally {
    verifying.value = false;
  }
}

onMounted(loadStatus);

onUnmounted(() => {
  if (timer.value) clearInterval(timer.value);
});
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background: #f7f3ff;
}

.header {
  margin-bottom: 24rpx;
}

.step,
.subtitle,
.hint {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: #6b7280;
}

.title {
  display: block;
  font-size: 36rpx;
  font-weight: 700;
  color: #2e1065;
}

.delivery-note {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  line-height: 1.5;
  color: #f97316;
}

.card {
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
}

.field {
  margin-bottom: 20rpx;
}

.code-field {
  margin-top: 24rpx;
}

.label,
.info-label {
  display: block;
  margin-bottom: 10rpx;
  font-size: 24rpx;
  color: var(--brand-primary-deep);
}

.input,
.info-value {
  display: block;
  width: 100%;
  min-height: 88rpx;
  box-sizing: border-box;
  padding: 22rpx 24rpx;
  border: 2rpx solid var(--brand-surface-strong);
  border-radius: 18rpx;
  background: #ffffff;
  font-size: 28rpx;
  line-height: 40rpx;
  color: #1f2937;
}

.primary-btn,
.verify-btn,
.skip-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  padding: 22rpx 24rpx;
  border-radius: 18rpx;
  font-size: 28rpx;
}

.primary-btn,
.verify-btn {
  color: #ffffff;
  background: var(--brand-primary-strong);
}

.verify-btn {
  margin-top: 12rpx;
}

.skip-btn,
.text-btn {
  margin-top: 18rpx;
  background: transparent;
  color: var(--brand-primary-strong);
}

.is-disabled {
  opacity: 0.55;
}

.matched-school {
  margin-top: 16rpx;
  padding: 16rpx 18rpx;
  border-radius: 16rpx;
  background: #f4efff;
  color: var(--brand-primary-deep);
  font-size: 24rpx;
}

.message,
.debug-code,
.safety-note {
  display: block;
  margin-top: 16rpx;
  font-size: 24rpx;
  line-height: 1.6;
}

.message {
  color: #4b5563;
}

.message.error,
.safety-note {
  color: #dc2626;
}

.debug-code {
  color: #7c3aed;
}

.verified-card {
  border: 2rpx solid rgba(var(--brand-primary-rgb), 0.18);
}

.status-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.info-row {
  margin-top: 18rpx;
}

.info-value {
  min-height: auto;
  padding: 0;
  border: 0;
}
</style>
