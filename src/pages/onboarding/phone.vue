<template>
  <view class="page">
    <view class="panel">
      <text class="step">第 2 步</text>
      <text class="title">手机号验证码登录</text>
      <text class="subtitle">请使用你本人常用手机号登录。该手机号将与你选择的身份绑定。</text>

      <view v-if="phoneVerified" class="verified-box">
        <text class="verified-title">手机号已验证</text>
        <text class="verified-text">{{ phoneText }}</text>
      </view>

      <view class="field">
        <text class="label">手机号</text>
        <input
          v-model="phone"
          type="tel"
          maxlength="11"
          class="input"
          :disabled="submitting || phoneVerified"
          placeholder="请输入手机号"
          placeholder-style="color:#94a3b8;"
        />
      </view>

      <view class="field">
        <text class="label">验证码</text>
        <view class="code-row">
          <input
            v-model="code"
            type="number"
            maxlength="6"
            class="input code-input"
            :disabled="submitting || phoneVerified"
            placeholder="请输入验证码"
            placeholder-style="color:#94a3b8;"
          />
          <button
            class="code-btn feedback-button"
            :disabled="submitting || phoneVerified || countdown > 0"
            @click="sendCode"
          >
            {{ countdown > 0 ? `${countdown}s` : "获取验证码" }}
          </button>
        </view>
      </view>

      <text v-if="debugCode" class="debug-code">当前调试验证码：{{ debugCode }}</text>

      <view class="agreement-row">
        <checkbox-group @change="onAgreementChange">
          <label class="agreement-label">
            <checkbox value="accepted" :checked="agreementAccepted" color="#8b5cf6" />
            <text>我已阅读并同意</text>
          </label>
        </checkbox-group>
        <text class="agreement-link" @click.stop="openAgreement('user')">《用户服务协议》</text>
        <text>和</text>
        <text class="agreement-link" @click.stop="openAgreement('privacy')">《隐私政策》</text>
      </view>

      <button class="primary-btn feedback-button" :disabled="submitting" @click="submit">
        {{ submitting ? "处理中..." : "下一步" }}
      </button>
      <button class="secondary-btn feedback-button" :disabled="submitting" @click="goBack">
        上一步
      </button>
    </view>
  </view>
</template>

<script>
import { phoneLogin, requestPhoneCode } from "@/api/auth";
import { bindReferral } from "@/api/referrals";
import { useSessionStore } from "@/store/session";
import { ensurePrivacyConsent } from "@/utils/privacy-consent";
import { captureReferralCode, clearPendingReferralCode, getPendingReferralCode } from "@/utils/referral";
import { triggerHaptic } from "@/utils/haptics";
import {
  buildRealName,
  getOnboardingState,
  saveOnboardingState,
} from "@/utils/onboarding";

const session = useSessionStore();
const TEMP_SKIP_PHONE_VERIFICATION = false;

export default {
  data() {
    const state = getOnboardingState();
    return {
      phone: state.phone || "",
      code: "",
      debugCode: "",
      countdown: 0,
      countdownTimer: null,
      submitting: false,
      phoneVerified: !!state.phoneVerified,
      agreementAccepted: false,
      referralCode: "",
    };
  },
  computed: {
    phoneText() {
      const text = String(this.phone || "");
      return text.length === 11 ? `${text.slice(0, 3)}****${text.slice(-4)}` : text;
    },
  },
  onLoad(query) {
    this.referralCode = captureReferralCode(query || {}) || getPendingReferralCode();
  },
  onShow() {
    const state = getOnboardingState();
    this.phone = state.phone || this.phone;
    this.phoneVerified = !!state.phoneVerified || (!!session.state.me?.phone && !!session.state.isAuthenticated);
  },
  beforeUnmount() {
    this.clearTimer();
  },
  methods: {
    normalizePhone() {
      return String(this.phone || "").replace(/\D/g, "");
    },
    ensureAgreement() {
      if (this.agreementAccepted) return true;
      uni.showToast({ title: "请先阅读并同意协议", icon: "none" });
      return false;
    },
    clearTimer() {
      if (this.countdownTimer) clearInterval(this.countdownTimer);
      this.countdownTimer = null;
    },
    startCountdown() {
      this.countdown = 60;
      this.clearTimer();
      this.countdownTimer = setInterval(() => {
        this.countdown -= 1;
        if (this.countdown <= 0) {
          this.countdown = 0;
          this.clearTimer();
        }
      }, 1000);
    },
    async sendCode() {
      if (!this.ensureAgreement()) return;
      const phone = this.normalizePhone();
      if (phone.length !== 11) {
        uni.showToast({ title: "请输入正确的手机号", icon: "none" });
        return;
      }
      if (!(await ensurePrivacyConsent("phone"))) return;
      this.submitting = true;
      try {
        const payload = await requestPhoneCode(phone, "login");
        this.debugCode = payload?.debug_code || "";
        this.phone = phone;
        saveOnboardingState({ phone, currentStep: "phone" });
        this.startCountdown();
        uni.showToast({ title: "验证码已发送", icon: "success" });
      } catch (error) {
        uni.showToast({ title: error.message || "验证码发送失败", icon: "none" });
      } finally {
        this.submitting = false;
      }
    },
    async submit() {
      if (TEMP_SKIP_PHONE_VERIFICATION && !this.phoneVerified) {
        saveOnboardingState({
          phone: this.normalizePhone(),
          phoneVerified: true,
          currentStep: "wechat",
        });
        uni.navigateTo({ url: "/pages/onboarding/wechat" });
        return;
      }
      if (this.phoneVerified) {
        uni.navigateTo({ url: "/pages/onboarding/wechat" });
        return;
      }
      if (!this.ensureAgreement()) return;
      const state = getOnboardingState();
      const phone = this.normalizePhone();
      if (!state.selectedRole || !state.selectedIdentity) {
        uni.showToast({ title: "请先选择身份", icon: "none" });
        uni.navigateBack();
        return;
      }
      if (phone.length !== 11) {
        uni.showToast({ title: "请输入正确的手机号", icon: "none" });
        return;
      }
      if (!String(this.code || "").trim()) {
        uni.showToast({ title: "请输入验证码", icon: "none" });
        return;
      }
      if (!(await ensurePrivacyConsent("phone"))) return;
      this.submitting = true;
      triggerHaptic("tap");
      try {
        const authResult = await phoneLogin(
          phone,
          String(this.code).trim(),
          state.selectedRole,
          this.referralCode,
          {
            real_name: buildRealName(state),
            employer_identity: state.employerIdentity,
          },
        );
        await session.loginWithTokens({ access: authResult.access, refresh: authResult.refresh }, authResult.user || null);
        const pendingReferralCode = getPendingReferralCode() || this.referralCode;
        if (pendingReferralCode) {
          try {
            await bindReferral(pendingReferralCode, "login_success");
            clearPendingReferralCode();
          } catch (error) {
            console.warn("Bind referral after onboarding login failed", error);
          }
        }
        saveOnboardingState({ phone, phoneVerified: true, currentStep: "wechat" });
        uni.navigateTo({ url: "/pages/onboarding/wechat" });
      } catch (error) {
        uni.showToast({ title: error.message || "登录失败", icon: "none" });
      } finally {
        this.submitting = false;
      }
    },
    onAgreementChange(event) {
      this.agreementAccepted = (event.detail.value || []).includes("accepted");
    },
    openAgreement(type) {
      uni.navigateTo({
        url: type === "privacy" ? "/pages/agreement/privacy-policy" : "/pages/agreement/user-agreement",
      });
    },
    goBack() {
      saveOnboardingState({ phone: this.normalizePhone(), currentStep: "identity" });
      uni.redirectTo({ url: "/pages/onboarding/identity" });
    },
  },
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 32rpx;
  box-sizing: border-box;
  background: linear-gradient(180deg, var(--brand-surface-soft) 0%, #ffffff 72%, var(--brand-page-end-soft) 100%);
}

.panel {
  margin-top: 80rpx;
  padding: 34rpx 30rpx;
  border-radius: 28rpx;
  background: rgba(255, 255, 255, 0.94);
}

.step,
.subtitle,
.label,
.debug-code,
.verified-text,
.agreement-row {
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.title {
  display: block;
  margin-top: 8rpx;
  font-size: 40rpx;
  font-weight: 700;
  color: #2e1065;
}

.subtitle {
  display: block;
  margin-top: 12rpx;
}

.verified-box,
.field {
  margin-top: 26rpx;
}

.verified-box {
  padding: 20rpx;
  border-radius: 20rpx;
  background: #ecfdf5;
}

.verified-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #047857;
}

.label {
  display: block;
  margin-bottom: 10rpx;
  color: var(--brand-primary-deep);
}

.input {
  width: 100%;
  min-height: 88rpx;
  padding: 22rpx 24rpx;
  box-sizing: border-box;
  border: 2rpx solid var(--brand-surface-strong);
  border-radius: 20rpx;
  background: #ffffff;
  font-size: 28rpx;
  color: #1f2937;
}

.code-row {
  display: flex;
  gap: 16rpx;
}

.code-input {
  flex: 1;
  min-width: 0;
}

.code-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 190rpx;
  min-height: 88rpx;
  padding: 0 20rpx;
  box-sizing: border-box;
  border-radius: 20rpx;
  background: var(--brand-primary-strong);
  color: #ffffff;
  font-size: 24rpx;
  line-height: 1;
  text-align: center;
}

.debug-code {
  display: block;
  margin-top: 12rpx;
  color: #b45309;
}

.agreement-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6rpx;
  margin-top: 24rpx;
}

.agreement-label {
  display: flex;
  align-items: center;
}

.agreement-link {
  color: var(--brand-primary-strong);
  font-weight: 700;
}

.primary-btn {
  margin-top: 28rpx;
  padding: 24rpx;
  border-radius: 20rpx;
  background: var(--brand-primary-strong);
  color: #ffffff;
  font-size: 28rpx;
}

.secondary-btn {
  margin-top: 20rpx;
  padding: 24rpx;
  border-radius: 20rpx;
  border: 2rpx solid var(--brand-primary-strong);
  background: #ffffff;
  color: var(--brand-primary-strong);
  font-size: 28rpx;
}
</style>
