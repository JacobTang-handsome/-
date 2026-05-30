<template>
  <view class="invite-landing">
    <view class="panel feedback-card">
      <text class="title">正在进入邀请</text>
      <text class="subtitle">请稍候</text>
    </view>
  </view>
</template>

<script>
import { bindReferral } from "@/api/referrals";
import { useSessionStore } from "@/store/session";
import { captureReferralCode, getPendingReferralCode } from "@/utils/referral";

const session = useSessionStore();

export default {
  data() {
    return {
      handled: false,
    };
  },
  async onLoad(options) {
    captureReferralCode(options || {});
    await this.handleReferral();
  },
  async onShow() {
    if (!this.handled) {
      await this.handleReferral();
    }
  },
  methods: {
    async handleReferral() {
      if (this.handled) return;
      this.handled = true;
      const inviteCode = getPendingReferralCode();

      await session.initSession().catch(() => {});
      if (!session.state.isAuthenticated) {
        uni.redirectTo({ url: "/pages/onboarding/identity" });
        return;
      }

      if (inviteCode) {
        try {
          await bindReferral(inviteCode, "qr_landing");
        } catch (error) {
          console.warn("Bind referral from landing failed", error);
        }
      }
      uni.switchTab({ url: "/pages/index/index" });
    },
  },
};
</script>

<style scoped>
.invite-landing {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 32rpx;
  box-sizing: border-box;
  background: var(--brand-page-end-soft);
}

.panel {
  width: 100%;
  padding: 40rpx 32rpx;
  border-radius: 24rpx;
  background: #ffffff;
  text-align: center;
}

.title,
.subtitle {
  display: block;
}

.title {
  font-size: 34rpx;
  font-weight: 800;
  color: #1f2937;
}

.subtitle {
  margin-top: 12rpx;
  font-size: 26rpx;
  color: #6b7280;
}
</style>
