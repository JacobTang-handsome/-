<template>
  <view class="referrals-page">
    <view class="hero feedback-card">
      <text class="eyebrow">邀请有奖</text>
      <text class="title">邀请码与优惠券</text>
      <text class="hero-subtitle">分享小程序码或邀请码，邀请好友一起使用</text>
      <view class="hero-total">
        <text class="hero-total-label">累计发券</text>
        <text class="hero-total-value">{{ summary.total_coupon_count || 0 }}</text>
      </view>
    </view>

    <view class="qr-panel feedback-card">
      <view v-if="loading" class="qr-placeholder feedback-skeleton">
        <view class="qr-skeleton feedback-skeleton-block"></view>
      </view>
      <image
        v-else-if="normalizedQrCodeUrl"
        class="qr-image"
        :src="normalizedQrCodeUrl"
        mode="aspectFit"
        @error="handleQrCodeError"
      />
      <view v-else class="qr-empty">
        <text class="qr-empty-title">小程序码暂不可用</text>
        <text class="qr-empty-text">请确认后端已正确配置微信小程序 AppID 和 Secret。</text>
      </view>

      <view class="code-row">
        <text class="code-label">我的邀请码</text>
        <text class="code-value">{{ summary.invite_code || "--" }}</text>
        <view class="code-actions">
          <button class="action-btn action-btn--primary feedback-button" @click="copyCode">复制邀请码</button>
          <button class="action-btn action-btn--secondary feedback-button" open-type="share">邀请好友</button>
        </view>
      </view>
    </view>

    <view class="rule-card feedback-card">
      <text class="rule-title">邀请规则</text>
      <text class="rule-text">被邀请人注册并绑定邀请码成功后，邀请人获得 1 张信息费八折券，被邀请人获得 1 张信息费五折券。</text>
      <text class="rule-text">被邀请人的首单成交完成后，邀请人再获得 1 张信息费五折券。</text>
      <text class="rule-text">历史最早 100 个真实用户会自动获得 1 张信息费全免券。以上优惠券自领取日起 3 个月内有效，仅可用于信息服务费。</text>
    </view>

    <view class="summary-grid">
      <view class="summary-card feedback-card">
        <text class="summary-value">{{ summary.invited_count || 0 }}</text>
        <text class="summary-label">已邀请</text>
      </view>
      <view class="summary-card feedback-card">
        <text class="summary-value">{{ summary.unused_coupon_count || 0 }}</text>
        <text class="summary-label">未使用券</text>
      </view>
      <view class="summary-card feedback-card">
        <text class="summary-value">{{ summary.used_coupon_count || 0 }}</text>
        <text class="summary-label">已使用券</text>
      </view>
      <view class="summary-card feedback-card">
        <text class="summary-value">{{ summary.expired_coupon_count || 0 }}</text>
        <text class="summary-label">已过期券</text>
      </view>
    </view>

    <view class="list-card feedback-card">
      <view class="section-head">
        <text class="section-title">最近发券</text>
        <button class="section-btn action-btn action-btn--secondary feedback-button" :disabled="loading" @click="loadSummary">
          刷新
        </button>
      </view>

      <view v-if="loading" class="reward-row">
        <view class="line-skeleton wide feedback-skeleton-block"></view>
        <view class="line-skeleton feedback-skeleton-block"></view>
      </view>
      <view v-else-if="recentCoupons.length === 0" class="empty-box">
        <text class="empty-text">暂无发券记录</text>
      </view>
      <view v-else>
        <view v-for="coupon in recentCoupons" :key="coupon.id" class="reward-row">
          <view class="reward-main">
            <text class="reward-title">{{ coupon.title }}</text>
            <text class="reward-meta">{{ couponSummary(coupon) }} · {{ formatTime(coupon.issued_at) }}</text>
          </view>
          <text class="reward-amount">{{ coupon.discount_label }}</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script>
import { getMyReferralSummary } from "../api/referrals";
import { triggerHaptic } from "../utils/haptics";
import { debugImageUrl, normalizeImageUrl } from "../utils/image-url";
import { createReferralShareMessage } from "../utils/share";

export default {
  data() {
    return {
      loading: false,
      summary: {
        invite_code: "",
        qr_code_url: "",
        qrcode_url: "",
        invited_count: 0,
        total_coupon_count: 0,
        unused_coupon_count: 0,
        used_coupon_count: 0,
        expired_coupon_count: 0,
        recent_coupons: [],
      },
    };
  },
  computed: {
    recentCoupons() {
      return this.summary.recent_coupons || [];
    },
    normalizedQrCodeUrl() {
      return normalizeImageUrl(this.summary.qrcode_url || this.summary.qr_code_url, {
        label: "referrals.qr_code_url",
      });
    },
  },
  onShow() {
    this.loadSummary();
  },
  onShareAppMessage() {
    return createReferralShareMessage({
      title: "填写邀请码，领取信息费优惠券",
      referralCode: this.summary.invite_code,
    });
  },
  methods: {
    async loadSummary() {
      if (this.loading) return;
      this.loading = true;
      try {
        this.summary = await getMyReferralSummary();
      } catch (error) {
        uni.showToast({ title: error.message || "加载失败", icon: "none" });
      } finally {
        this.loading = false;
      }
    },
    formatTime(value) {
      if (!value) return "";
      const date = new Date(value);
      if (Number.isNaN(date.getTime())) return "";
      return date.toLocaleDateString("zh-CN");
    },
    couponSummary(coupon) {
      if (coupon.source_type === "referral_bind_inviter_20off") {
        return `邀请 ${coupon.related_invitee_name || "新用户"} 绑定成功`;
      }
      if (coupon.source_type === "referral_bind_invitee_50off") {
        return "你通过邀请码完成绑定";
      }
      if (coupon.source_type === "referral_first_order_inviter_50off") {
        return `邀请 ${coupon.related_invitee_name || "新用户"} 首单成交`;
      }
      if (coupon.source_type === "system_first_100_free") {
        return "历史前 100 真实用户补发";
      }
      return "优惠券发放";
    },
    handleQrCodeError(event) {
      debugImageUrl("referrals.qr_code_url.error", this.summary.qrcode_url || this.summary.qr_code_url, this.normalizedQrCodeUrl, {
        event,
      });
    },
    copyCode() {
      if (!this.summary.invite_code) return;
      triggerHaptic("tap");
      uni.setClipboardData({
        data: this.summary.invite_code,
        success: () => {
          triggerHaptic("success");
          uni.showToast({ title: "已复制邀请码", icon: "success" });
        },
      });
    },
  },
};
</script>

<style scoped>
.referrals-page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background:
    radial-gradient(circle at 50% 0%, rgba(var(--brand-primary-rgb), 0.18), rgba(var(--brand-primary-rgb), 0) 30%),
    linear-gradient(180deg, #f8f2ff 0%, #fbf8ff 100%);
}

.hero,
.qr-panel,
.rule-card,
.summary-card,
.list-card {
  border-radius: 28rpx;
  background: #ffffff;
  box-shadow: 0 18rpx 42rpx rgba(126, 105, 171, 0.08);
}

.hero {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 36rpx 32rpx;
  background: linear-gradient(135deg, #8b5cf6 0%, #9f7aea 48%, #c4b5fd 100%);
  color: #ffffff;
}

.eyebrow {
  font-size: 24rpx;
  color: rgba(255, 255, 255, 0.82);
}

.title {
  margin-top: 10rpx;
  font-size: 42rpx;
  font-weight: 800;
}

.hero-subtitle {
  margin-top: 12rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: rgba(255, 255, 255, 0.84);
}

.hero-total {
  margin-top: 24rpx;
  min-width: 240rpx;
  padding: 18rpx 28rpx;
  border-radius: 24rpx;
  background: rgba(255, 255, 255, 0.16);
}

.hero-total-label {
  display: block;
  font-size: 22rpx;
  color: rgba(255, 255, 255, 0.8);
}

.hero-total-value {
  display: block;
  margin-top: 8rpx;
  font-size: 36rpx;
  font-weight: 800;
}

.qr-panel,
.rule-card,
.list-card {
  margin-top: 24rpx;
  padding: 32rpx 28rpx;
}

.qr-image,
.qr-placeholder,
.qr-empty {
  width: 380rpx;
  height: 380rpx;
  margin: 0 auto;
  border-radius: 28rpx;
  background: #f7f2ff;
}

.qr-image {
  display: block;
}

.qr-placeholder,
.qr-empty {
  display: flex;
  align-items: center;
  justify-content: center;
}

.qr-skeleton {
  width: 260rpx;
  height: 260rpx;
  border-radius: 24rpx;
}

.qr-empty {
  flex-direction: column;
  padding: 32rpx;
  box-sizing: border-box;
  text-align: center;
}

.qr-empty-title {
  font-size: 30rpx;
  font-weight: 700;
  color: #2e1065;
}

.qr-empty-text,
.rule-text,
.empty-text {
  display: block;
  margin-top: 12rpx;
  font-size: 25rpx;
  line-height: 1.8;
  color: #6b7280;
}

.code-row {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-top: 28rpx;
  padding: 24rpx 28rpx 8rpx;
  text-align: center;
}

.code-label {
  font-size: 24rpx;
  color: #8b5cf6;
}

.code-value {
  display: block;
  margin-top: 12rpx;
  font-size: 40rpx;
  font-weight: 800;
  letter-spacing: 4rpx;
  color: #2e1065;
}

.code-actions {
  display: flex;
  width: 100%;
  gap: 18rpx;
  margin-top: 24rpx;
}

.action-btn {
  flex: 1;
  height: 88rpx;
  line-height: 88rpx;
  padding: 0 26rpx;
  border-radius: 24rpx;
  border: 0;
  font-size: 30rpx;
  font-weight: 600;
}

.action-btn::after {
  border: none;
}

.action-btn--primary {
  background: linear-gradient(135deg, #9c7cf7 0%, #8b5cf6 100%);
  color: #ffffff;
  box-shadow: 0 16rpx 30rpx rgba(139, 92, 246, 0.22);
}

.action-btn--secondary {
  background: #f1eafe;
  color: #8b5cf6;
}

.rule-card {
  text-align: center;
}

.rule-title {
  display: block;
  font-size: 30rpx;
  font-weight: 800;
  color: #2e1065;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18rpx;
  margin-top: 24rpx;
}

.summary-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 30rpx 24rpx;
}

.summary-value {
  display: block;
  font-size: 38rpx;
  font-weight: 800;
  color: #111827;
}

.summary-label {
  margin-top: 10rpx;
  font-size: 24rpx;
  color: #6b7280;
}

.section-head,
.reward-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18rpx;
}

.section-title {
  font-size: 30rpx;
  font-weight: 800;
  color: #2e1065;
}

.section-btn {
  flex: 0 0 auto;
  width: 144rpx;
}

.reward-row {
  padding: 24rpx 0;
  border-top: 1rpx solid rgba(139, 92, 246, 0.12);
}

.reward-main {
  min-width: 0;
}

.reward-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #1f2937;
}

.reward-meta {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  color: #6b7280;
}

.reward-amount {
  flex-shrink: 0;
  font-size: 28rpx;
  font-weight: 800;
  color: #8b5cf6;
}

.empty-box {
  padding: 52rpx 0 12rpx;
  text-align: center;
}

.line-skeleton {
  width: 180rpx;
  height: 28rpx;
  border-radius: 18rpx;
}

.line-skeleton.wide {
  width: 320rpx;
}
</style>
