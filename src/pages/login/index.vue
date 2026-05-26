<template>
  <view class="page">
    <view class="login-card feedback-card feedback-card--static" :class="{ 'is-pending': submitting }">
      <text class="title">{{ bindMode ? "绑定手机号完成登录" : "选择身份并登录" }}</text>
      <text class="subtitle">
        {{
          bindMode
            ? "当前微信账号还没有绑定手机号，完成验证后会和手机号账号合并为同一个正式账号。"
            : "正式版支持微信登录和手机号验证码登录，具体入口会根据后台开关自动显示。"
        }}
      </text>

      <view class="role-section">
        <text class="label">我是</text>
        <view class="role-row">
          <button
            v-for="item in roleOptions"
            :key="item.value"
            class="role-btn feedback-button"
            :class="{ active: role === item.value, 'is-disabled': submitting }"
            :disabled="submitting || bindMode"
            @click="role = item.value"
          >
            <view class="role-visual">
              <image class="role-illustration" :src="item.image" mode="aspectFit" />
            </view>
            <view class="role-copy">
              <text class="role-name">{{ item.label }}</text>
              <text class="role-desc">{{ item.desc }}</text>
            </view>
          </button>
        </view>
      </view>

      <view v-if="loginConfigLoading" class="loading-box">
        <text class="loading-title">正在加载登录方式</text>
        <text class="loading-text">正在同步后台登录开关，请稍候片刻。</text>
      </view>

      <view v-else-if="loginConfigError" class="warning-box">
        <text class="warning-title">登录配置加载失败</text>
        <text class="warning-text">请检查后端是否已启动、API 地址是否可达，以及手机和开发机是否在同一网络。</text>
        <text class="warning-text">当前错误：{{ loginConfigError }}</text>
      </view>

      <view v-else-if="wechatEnabled" class="entry-card">
        <view class="entry-copy">
          <text class="entry-title">微信登录</text>
          <text class="entry-text">
            {{ bindMode ? "微信账号已识别，接下来只需要补一个手机号验证码。" : "已绑定手机号的微信账号可直接登录；未绑定时会进入手机号绑定流程。" }}
          </text>
        </view>
        <button
          v-if="!bindMode"
          class="wechat-btn feedback-button"
          :class="{ 'is-pending': submitting, 'is-disabled': submitting }"
          :disabled="submitting"
          @click="loginWithWeChat"
        >
          {{ submitting ? "登录中..." : "使用微信登录" }}
        </button>
        <button
          v-if="agreementAccepted"
          class="wechat-phone-btn feedback-button"
          open-type="getPhoneNumber"
          :class="{ 'is-pending': submitting, 'is-disabled': submitting }"
          :disabled="submitting"
          @getphonenumber="loginWithWeChatPhone"
        >
          {{ submitting ? "授权中..." : bindMode ? "微信手机号一键绑定" : "微信手机号快捷登录" }}
        </button>
        <button
          v-else
          class="wechat-phone-btn feedback-button"
          :class="{ 'is-disabled': submitting }"
          :disabled="submitting"
          @click="showAgreementRequired"
        >
          {{ bindMode ? "微信手机号一键绑定" : "微信手机号快捷登录" }}
        </button>
        <view v-if="bindMode" class="bind-status">
          <text class="bind-status__text">微信待绑定：{{ wechatPreviewText }}</text>
        </view>
      </view>

      <view v-if="!loginConfigLoading && showPhoneEntry" class="entry-card">
        <view class="entry-copy">
          <text class="entry-title">{{ bindMode ? "手机号绑定" : "手机号验证码登录" }}</text>
          <text class="entry-text">
            {{ bindMode ? "验证码会发到你要绑定的手机号，绑定后可继续用微信或手机号登录同一账号。" : "手机号登录默认由后台控制启用状态，正式接入短信服务后可随时打开。" }}
          </text>
        </view>

        <view class="field">
          <text class="label">手机号</text>
          <input
            v-model="phone"
            type="tel"
            maxlength="11"
            :class="['input-field', { 'input-field--focused': focusedField === 'phone' }]"
            :disabled="submitting"
            placeholder="请输入手机号"
            placeholder-style="color:#94a3b8;"
            :cursor-spacing="32"
            :adjust-position="true"
            @focus="setFocusedField('phone')"
            @blur="clearFocusedField"
          />
        </view>

        <view class="field">
          <text class="label">验证码</text>
          <view class="code-row">
            <input
              v-model="code"
              type="number"
              maxlength="6"
              :class="['input-field', 'code-input', { 'input-field--focused': focusedField === 'code' }]"
              :disabled="submitting"
              placeholder="请输入 6 位验证码"
              placeholder-style="color:#94a3b8;"
              :cursor-spacing="32"
              :adjust-position="true"
              @focus="setFocusedField('code')"
              @blur="clearFocusedField"
            />
            <button
              class="code-btn feedback-button"
              :class="countdown > 0 || submitting ? 'disabled-btn is-disabled' : 'primary-inline-btn'"
              :disabled="countdown > 0 || submitting"
              @click="sendCode"
            >
              {{ countdown > 0 ? `${countdown}s` : "发送验证码" }}
            </button>
          </view>
        </view>

        <text v-if="debugCode" class="debug-hint">当前调试验证码：{{ debugCode }}</text>

        <button
          class="primary-btn feedback-button"
          :class="{ 'is-pending': submitting, 'is-disabled': submitting }"
          :disabled="submitting"
          @click="submitPhoneEntry"
        >
          {{ submitting ? "处理中..." : bindMode ? "完成绑定并登录" : "手机号登录" }}
        </button>
      </view>

      <view class="agreement-row">
        <checkbox-group @change="onAgreementChange">
          <label class="agreement-label">
            <checkbox class="agreement-checkbox" value="accepted" :checked="agreementAccepted" color="#8b5cf6" />
            <text class="agreement-text">我已阅读并同意</text>
          </label>
        </checkbox-group>
        <text class="agreement-link" @click.stop="openAgreement('user')">《用户服务协议》</text>
        <text class="agreement-text">和</text>
        <text class="agreement-link" @click.stop="openAgreement('privacy')">《隐私政策》</text>
      </view>

      <view v-if="!loginConfigLoading && !hasAvailableEntry" class="disabled-box">
        <text class="disabled-title">当前暂未开放登录入口</text>
        <text class="disabled-text">请先到后台开启微信登录或手机号登录开关后再试。</text>
      </view>

      <view class="footer-actions">
        <button class="text-btn feedback-button" :disabled="submitting" @click="navigateToRegister">查看登录说明</button>
        <button
          v-if="guestEnabled"
          class="text-btn muted feedback-button"
          :disabled="submitting"
          @click="goGuestHome"
        >
          先看看游客版
        </button>
      </view>
    </view>
  </view>
</template>

<script>
import { studentRoleBirdSrc, teacherRoleBirdSrc } from "@/constants/static-images";
import { ensurePrivacyConsent } from "@/utils/privacy-consent";
import { phoneLogin, requestPhoneCode, wechatBind, wechatLogin, wechatPhoneLogin } from "../../api/auth";
import { useSessionStore } from "../../store/session";
import { triggerHaptic } from "../../utils/haptics";
import { captureReferralCode, clearPendingReferralCode, getPendingReferralCode } from "../../utils/referral";
import { getPhoneCodeFromEvent, requestWeChatLoginCode } from "../../utils/wechat";

const session = useSessionStore();

export default {
  data() {
    return {
      phone: "",
      code: "",
      role: "teacher",
      focusedField: "",
      countdown: 0,
      submitting: false,
      countdownTimer: null,
      bindToken: "",
      wechatPreviewText: "",
      debugCode: "",
      referralCode: "",
      agreementAccepted: false,
      roleOptions: [
        {
          value: "teacher",
          label: "老师",
          desc: "发布老师信息、完善简历、进入合作流程。",
          image: teacherRoleBirdSrc,
        },
        {
          value: "employer",
          label: "家长/学生",
          desc: "发布找老师需求、发起联系并确认合作。",
          image: studentRoleBirdSrc,
        },
      ],
    };
  },
  computed: {
    platformSettings() {
      return session.state.platformSettings || {};
    },
    loginConfigLoading() {
      return !session.state.initialized || !!session.state.platformSettingsLoading;
    },
    bindMode() {
      return !!this.bindToken;
    },
    loginConfigError() {
      return session.state.platformSettingsError || "";
    },
    phoneLoginEnabled() {
      return !!this.platformSettings.enable_phone_login;
    },
    wechatEnabled() {
      return !!this.platformSettings.enable_wechat_login;
    },
    guestEnabled() {
      return !!this.platformSettings.enable_guest_mode;
    },
    showPhoneEntry() {
      return this.phoneLoginEnabled || this.bindMode;
    },
    hasAvailableEntry() {
      return this.showPhoneEntry || this.wechatEnabled;
    },
  },
  beforeUnmount() {
    this.clearCountdownTimer();
  },
  onLoad(query) {
    console.log('Login page onLoad', query || {});
    this.referralCode = captureReferralCode(query || {}) || getPendingReferralCode();
  },
  onShow() {
    console.log('Login page onShow', {
      referralCode: getPendingReferralCode(),
    });
    this.referralCode = getPendingReferralCode();
    session.refreshPlatformSettings(true).catch((error) => {
      console.error("Login page refreshPlatformSettings failed", error);
    });
  },
  methods: {
    setFocusedField(field) {
      this.focusedField = field;
    },
    clearFocusedField() {
      this.focusedField = "";
    },
    clearCountdownTimer() {
      if (!this.countdownTimer) return;
      clearInterval(this.countdownTimer);
      this.countdownTimer = null;
    },
    startCountdown(seconds = 60) {
      this.countdown = seconds;
      this.clearCountdownTimer();
      this.countdownTimer = setInterval(() => {
        this.countdown -= 1;
        if (this.countdown <= 0) {
          this.clearCountdownTimer();
          this.countdown = 0;
        }
      }, 1000);
    },
    normalizePhone() {
      return String(this.phone || "").replace(/\D/g, "");
    },
    async sendCode() {
      if (!this.ensureAgreementAccepted()) return;

      if (!this.bindMode && !this.phoneLoginEnabled) {
        triggerHaptic("error");
        uni.showToast({ title: "手机号登录暂未开放", icon: "none" });
        return;
      }

      const phone = this.normalizePhone();
      if (phone.length !== 11) {
        triggerHaptic("error");
        uni.showToast({ title: "请输入正确的手机号", icon: "none" });
        return;
      }

      if (!(await ensurePrivacyConsent("phone"))) {
        triggerHaptic("warning");
        return;
      }
      triggerHaptic("tap");
      try {
        const payload = await requestPhoneCode(
          phone,
          this.bindMode ? "bind" : "login",
          this.bindToken,
        );
        this.debugCode = payload?.debug_code || "";
        this.startCountdown(60);
        triggerHaptic("success");
        uni.showToast({ title: "验证码已发送", icon: "success" });
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: error.message || "验证码发送失败", icon: "none" });
      }
    },
    async completeAuth(authResult, successTitle = "登录成功") {
      await session.loginWithTokens(
        {
          access: authResult.access,
          refresh: authResult.refresh,
        },
        authResult.user || null,
      );

      this.bindToken = "";
      this.wechatPreviewText = "";
      this.debugCode = "";
      clearPendingReferralCode();
      this.referralCode = "";
      triggerHaptic("success");
      uni.showToast({ title: successTitle, icon: "success" });
      uni.switchTab({ url: "/pages/index/index" });
    },
    async loginWithWeChat() {
      if (!this.wechatEnabled || this.submitting) return;
      if (!this.ensureAgreementAccepted()) return;

      triggerHaptic("tap");
      this.submitting = true;
      try {
        const code = await requestWeChatLoginCode();
        const authResult = await wechatLogin(code, this.role, this.referralCode);
        if (authResult?.needs_phone_bind) {
          this.bindToken = authResult.bind_token || "";
          this.wechatPreviewText = authResult?.wechat_profile_preview?.identifier_suffix
            ? `微信尾号 ${authResult.wechat_profile_preview.identifier_suffix}`
            : "微信账号待绑定";
          this.debugCode = "";
          triggerHaptic("success");
          uni.showToast({ title: "请绑定手机号完成登录", icon: "none" });
          return;
        }

        await this.completeAuth(authResult);
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: error.message || "微信登录失败", icon: "none" });
      } finally {
        this.submitting = false;
      }
    },
    async loginWithWeChatPhone(event) {
      if (!this.wechatEnabled || this.submitting) return;
      if (!this.ensureAgreementAccepted()) return;

      const phoneCode = getPhoneCodeFromEvent(event);
      if (!phoneCode) {
        triggerHaptic("warning");
        uni.showToast({ title: "未获得手机号授权", icon: "none" });
        return;
      }
      if (!(await ensurePrivacyConsent("phone"))) {
        triggerHaptic("warning");
        return;
      }

      triggerHaptic("tap");
      this.submitting = true;
      try {
        const loginCode = this.bindMode ? "" : await requestWeChatLoginCode();
        const authResult = await wechatPhoneLogin({
          phoneCode,
          loginCode,
          bindToken: this.bindToken,
          role: this.role,
          referralCode: this.referralCode,
        });
        await this.completeAuth(authResult, this.bindMode ? "绑定成功" : "登录成功");
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: error.message || "微信手机号登录失败", icon: "none" });
      } finally {
        this.submitting = false;
      }
    },
    async submitPhoneEntry() {
      if (!this.ensureAgreementAccepted()) return;

      if (!this.bindMode && !this.phoneLoginEnabled) {
        triggerHaptic("error");
        uni.showToast({ title: "手机号登录暂未开放", icon: "none" });
        return;
      }

      const phone = this.normalizePhone();
      if (phone.length !== 11) {
        triggerHaptic("error");
        uni.showToast({ title: "请输入正确的手机号", icon: "none" });
        return;
      }
      if (!this.code || String(this.code).trim().length < 4) {
        triggerHaptic("error");
        uni.showToast({ title: "请输入验证码", icon: "none" });
        return;
      }
      if (!(await ensurePrivacyConsent("phone"))) {
        triggerHaptic("warning");
        return;
      }
      if (this.submitting) return;

      triggerHaptic("tap");
      this.submitting = true;
      try {
        const wasBindMode = this.bindMode;
        const authResult = this.bindMode
          ? await wechatBind(this.bindToken, phone, String(this.code).trim(), this.referralCode)
          : await phoneLogin(phone, String(this.code).trim(), this.role, this.referralCode);

        await this.completeAuth(authResult, wasBindMode ? "绑定成功" : "登录成功");
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: error.message || "登录失败", icon: "none" });
      } finally {
        this.submitting = false;
      }
    },
    navigateToRegister() {
      triggerHaptic("tap");
      uni.navigateTo({ url: `/pages/register/index?role=${this.role}` });
    },
    onAgreementChange(event) {
      this.agreementAccepted = (event.detail.value || []).includes("accepted");
    },
    ensureAgreementAccepted() {
      if (this.agreementAccepted) return true;
      this.showAgreementRequired();
      return false;
    },
    showAgreementRequired() {
      triggerHaptic("warning");
      uni.showToast({ title: "请先阅读并同意协议", icon: "none" });
    },
    openAgreement(type) {
      triggerHaptic("tap");
      const url = type === "privacy"
        ? "/pages/agreement/privacy-policy"
        : "/pages/agreement/user-agreement";
      uni.navigateTo({ url });
    },
    goGuestHome() {
      triggerHaptic("tap");
      uni.switchTab({ url: "/pages/index/index" });
    },
  },
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 32rpx;
  box-sizing: border-box;
  background:
    radial-gradient(circle at top, rgba(var(--brand-primary-rgb), 0.18), transparent 32%),
    linear-gradient(180deg, var(--brand-surface-soft) 0%, #ffffff 68%, var(--brand-page-end-soft) 100%);
}

.login-card {
  margin-top: 80rpx;
  padding: 36rpx 32rpx;
  border-radius: 28rpx;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(10rpx);
}

.title {
  display: block;
  font-size: 42rpx;
  font-weight: 700;
  color: #2e1065;
}

.subtitle {
  display: block;
  margin-top: 12rpx;
  font-size: 26rpx;
  line-height: 1.6;
  color: #6b7280;
}

.role-section,
.entry-card {
  margin-top: 28rpx;
}

.entry-card {
  padding: 24rpx;
  border-radius: 24rpx;
  background: var(--brand-surface-soft);
  border: 2rpx solid var(--brand-surface-strong);
}

.entry-copy {
  margin-bottom: 18rpx;
}

.entry-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #3b0764;
}

.entry-text {
  display: block;
  margin-top: 10rpx;
  font-size: 23rpx;
  line-height: 1.7;
  color: #6b7280;
}

.label {
  display: block;
  margin-bottom: 10rpx;
  font-size: 24rpx;
  color: var(--brand-primary-deep);
}

.role-row {
  display: flex;
  gap: 16rpx;
  align-items: stretch;
}

.role-btn {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 16rpx;
  padding: 20rpx;
  border-radius: 22rpx;
  text-align: left;
  background: var(--brand-surface-soft);
  border: 2rpx solid var(--brand-surface-strong);
}

.role-btn.active {
  background: var(--brand-primary-strong);
  border-color: var(--brand-primary-strong);
  box-shadow: 0 14rpx 30rpx rgba(var(--brand-primary-rgb), 0.22);
}

.role-visual {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 248rpx;
  padding: 4rpx;
  border-radius: 18rpx;
  background: linear-gradient(180deg, #ffffff 0%, var(--brand-surface) 100%);
}

.role-btn.active .role-visual {
  background: rgba(255, 255, 255, 0.16);
}

.role-illustration {
  width: 100%;
  height: 224rpx;
}

.role-name {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #3b0764;
}

.role-btn.active .role-name,
.role-btn.active .role-desc {
  color: #ffffff;
}

.role-desc {
  display: block;
  margin-top: 10rpx;
  font-size: 22rpx;
  line-height: 1.5;
  color: #6b7280;
}

.field {
  margin-top: 20rpx;
}

.input-field {
  display: block;
  width: 100%;
  min-height: 88rpx;
  box-sizing: border-box;
  padding: 24rpx 26rpx;
  border: 2rpx solid var(--brand-surface-strong);
  border-radius: 20rpx;
  background: #ffffff;
  font-size: 28rpx;
  line-height: 40rpx;
  text-align: left;
  color: #1f2937;
}

.input-field--focused {
  border-color: var(--brand-primary-strong);
  background: #fdfbff;
  box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12);
}

.code-row {
  display: flex;
  gap: 16rpx;
}

.code-input {
  flex: 1;
  min-width: 0;
}

.wechat-btn,
.wechat-phone-btn,
.primary-btn,
.primary-inline-btn,
.disabled-btn {
  display: flex;
  align-items: center;
  justify-content: center;
}

.wechat-btn,
.wechat-phone-btn,
.primary-btn {
  padding: 24rpx;
  border-radius: 20rpx;
  font-size: 28rpx;
  background: var(--brand-primary-strong);
  color: #ffffff;
}

.wechat-phone-btn {
  margin-top: 16rpx;
  background: #10b981;
}

.primary-btn {
  margin-top: 24rpx;
}

.primary-inline-btn,
.disabled-btn {
  min-width: 190rpx;
  padding: 0 20rpx;
  border-radius: 20rpx;
  font-size: 24rpx;
}

.primary-inline-btn {
  background: var(--brand-primary-strong);
  color: #ffffff;
}

.disabled-btn {
  background: rgba(var(--brand-primary-rgb), 0.62);
  color: #ffffff;
}

.bind-status {
  padding: 18rpx 20rpx;
  border-radius: 18rpx;
  background: #ffffff;
}

.bind-status__text {
  font-size: 24rpx;
  color: var(--brand-primary-deep);
}

.debug-hint {
  display: block;
  margin-top: 14rpx;
  font-size: 22rpx;
  color: #b45309;
}

.disabled-box {
  margin-top: 28rpx;
  padding: 24rpx;
  border-radius: 24rpx;
  background: #fff7ed;
}

.warning-box {
  margin-top: 28rpx;
  padding: 24rpx;
  border-radius: 24rpx;
  background: #fef2f2;
  border: 2rpx solid #fecaca;
}

.loading-box {
  margin-top: 28rpx;
  padding: 24rpx;
  border-radius: 24rpx;
  background: var(--brand-surface);
}

.loading-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: var(--brand-primary-deep);
}

.loading-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.disabled-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #9a3412;
}

.warning-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #b91c1c;
}

.disabled-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #9a3412;
}

.warning-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #991b1b;
}

.footer-actions {
  display: flex;
  justify-content: space-between;
  margin-top: 24rpx;
}

.agreement-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6rpx;
  margin-top: 24rpx;
  padding: 18rpx 20rpx;
  border-radius: 18rpx;
  background: rgba(255, 255, 255, 0.76);
  border: 2rpx solid var(--brand-surface-strong);
}

.agreement-label {
  display: flex;
  align-items: center;
}

.agreement-checkbox {
  transform: scale(0.78);
  margin-right: 2rpx;
}

.agreement-text,
.agreement-link {
  font-size: 23rpx;
  line-height: 1.7;
}

.agreement-text {
  color: #6b7280;
}

.agreement-link {
  color: var(--brand-primary-strong);
  font-weight: 700;
}

.text-btn {
  color: var(--brand-primary-strong);
  font-size: 24rpx;
}

.text-btn.muted {
  color: #6b7280;
}
</style>
