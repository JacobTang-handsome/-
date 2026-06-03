<template>
  <view class="page">
    <view class="panel">
      <image class="hero" :src="heroImage" mode="aspectFit" />
      <text class="step">第 3 步</text>
      <text class="title">绑定微信快捷登录</text>
      <text class="subtitle">
        绑定微信后，下次可以快捷登录，并接收联系意向、订单状态和审核结果等重要通知。
      </text>

      <view class="status-box">
        <text class="status-title">{{ phoneText }}</text>
        <text class="status-text">手机号已验证，请完成微信绑定。</text>
      </view>

      <view class="button-group">
        <button class="primary-btn feedback-button" :disabled="submitting" @click="bindWechat">
          {{ submitting ? "绑定中..." : "授权绑定微信" }}
        </button>
        <button class="secondary-btn feedback-button" :disabled="submitting" @click="goBack">
          返回上一步
        </button>
        <button class="text-btn feedback-button skip-btn" :disabled="submitting" @click="continueWithoutBinding">
          跳过，稍后绑定
        </button>
      </view>
    </view>
  </view>
</template>

<script>
import { linkWeChat } from "@/api/auth";
import { wechatBindBirdSrc } from "@/constants/static-images";
import { useSessionStore } from "@/store/session";
import { clearOnboardingState, getOnboardingState, saveOnboardingState } from "@/utils/onboarding";
import { triggerHaptic } from "@/utils/haptics";
import { requestWeChatLoginCode } from "@/utils/wechat";

const session = useSessionStore();
const TEMP_SKIP_PHONE_VERIFICATION = false;

export default {
  data() {
    return {
      heroImage: wechatBindBirdSrc,
      submitting: false,
      phone: getOnboardingState().phone || "",
    };
  },
  computed: {
    phoneText() {
      const phone = String(session.state.me?.phone || this.phone || "");
      return phone.length === 11 ? `${phone.slice(0, 3)}****${phone.slice(-4)}` : "手机号已验证";
    },
  },
  onShow() {
    const state = getOnboardingState();
    this.phone = state.phone || session.state.me?.phone || "";
    if (!TEMP_SKIP_PHONE_VERIFICATION && (!session.state.isAuthenticated || !session.state.me?.phone)) {
      uni.redirectTo({ url: "/pages/onboarding/phone" });
      return;
    }
    if (session.state.me?.wechat_bound) {
      clearOnboardingState();
      uni.switchTab({ url: "/pages/index/index" });
    }
  },
  methods: {
    getNextStep() {
      return session.state.me?.role === "teacher" ? "teacher-verification" : "employer-profile";
    },
    getNextUrl() {
      return this.getNextStep() === "teacher-verification"
        ? "/pages/onboarding/teacher-verification"
        : "/pages/onboarding/employer-profile";
    },
    continueWithoutBinding() {
      saveOnboardingState({
        currentStep: this.getNextStep(),
        phoneVerified: true,
      });
      uni.redirectTo({ url: this.getNextUrl() });
    },
    async bindWechat() {
      if (this.submitting) return;
      this.submitting = true;
      triggerHaptic("tap");
      try {
        const code = await requestWeChatLoginCode();
        const authResult = await linkWeChat(code);
        await session.loginWithTokens({ access: authResult.access, refresh: authResult.refresh }, authResult.user || null);
        await session.refreshMe(true);
        saveOnboardingState({
          currentStep: this.getNextStep(),
          phoneVerified: true,
        });
        uni.showToast({ title: "绑定成功", icon: "success" });
        uni.redirectTo({ url: this.getNextUrl() });
      } catch (error) {
        uni.showToast({ title: error.message || "微信绑定失败，请重试", icon: "none" });
      } finally {
        this.submitting = false;
      }
    },
    goBack() {
      saveOnboardingState({ currentStep: "phone", phoneVerified: true });
      uni.redirectTo({ url: "/pages/onboarding/phone" });
    },
  },
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 32rpx;
  box-sizing: border-box;
  background: linear-gradient(180deg, var(--brand-surface-soft) 0%, #ffffff 70%, var(--brand-page-end-soft) 100%);
}

.panel {
  margin-top: 56rpx;
  padding: 34rpx 30rpx;
  border-radius: 28rpx;
  background: rgba(255, 255, 255, 0.94);
}

.hero {
  width: 100%;
  height: 330rpx;
}

.step,
.subtitle,
.status-text {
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

.status-box {
  margin-top: 28rpx;
  padding: 22rpx;
  border-radius: 20rpx;
  background: var(--brand-surface-soft);
}

.status-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: var(--brand-primary-deep);
}

.button-group {
  margin-top: 30rpx;
}

.primary-btn,
.secondary-btn {
  width: 100%;
  padding: 24rpx;
  border-radius: 20rpx;
  font-size: 28rpx;
}

.primary-btn {
  background: var(--brand-primary-strong);
  color: #ffffff;
}

.secondary-btn {
  margin-top: 18rpx;
  border: 2rpx solid var(--brand-primary-strong);
  background: #ffffff;
  color: var(--brand-primary-strong);
}

.text-btn {
  color: var(--brand-primary-strong);
  font-size: 25rpx;
  line-height: 1.6;
}

.skip-btn {
  margin-top: 18rpx;
}
</style>
