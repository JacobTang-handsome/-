<template>
  <view class="referrals-page">
    <view class="hero feedback-card">
      <view>
        <text class="eyebrow">邀请有奖</text>
        <text class="title">邀请码与优惠券</text>
      </view>
      <view class="total-box">
        <text class="total-label">累计发券</text>
        <text class="total-value">{{ summary.total_coupon_count || 0 }}</text>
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
        <text class="qr-empty-text">请确认后端已配置微信小程序 AppID 和 Secret。</text>
      </view>

      <view class="code-row">
        <view>
          <text class="code-label">邀请码</text>
          <text class="code-value">{{ summary.invite_code || "--" }}</text>
        </view>
        <view class="code-actions">
          <button class="copy-btn feedback-button" @click="copyCode">复制</button>
          <button class="copy-btn feedback-button" open-type="share">分享</button>
        </view>
      </view>
    </view>

    <view class="rule-card feedback-card">
      <text class="rule-text">被邀请人注册并绑定邀请码成功后，邀请人获得1张信息费八折券，被邀请人获得1张信息费五折券。</text>
      <text class="rule-text">被邀请人的首单成交完成后，邀请人再获得1张信息费五折券。</text>
      <text class="rule-text">历史最早100个真实用户会自动获得1张信息费全免券。以上优惠券自领取日起3个月内有效，仅可用于信息服务费。</text>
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
        <button class="refresh-btn feedback-button" :disabled="loading" @click="loadSummary">刷新</button>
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
          <view>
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
        return `你通过邀请码完成绑定`;
      }
      if (coupon.source_type === "referral_first_order_inviter_50off") {
        return `邀请 ${coupon.related_invitee_name || "新用户"} 首单成交`;
      }
      if (coupon.source_type === "system_first_100_free") {
        return "历史前100真实用户补发";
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
    radial-gradient(circle at 90% 2%, rgba(var(--brand-primary-rgb), 0.18), rgba(var(--brand-primary-rgb), 0) 24%),
    linear-gradient(180deg, #f5efff 0%, var(--brand-page-end-soft) 32%, var(--brand-page-end-soft) 100%);
}

.hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24rpx;
  padding: 32rpx;
  border-radius: 28rpx;
  background: var(--brand-gradient);
  color: #ffffff;
  box-shadow: 0 16rpx 38rpx rgba(126, 105, 171, 0.2);
}

.eyebrow,
.total-label,
.code-label,
.summary-label,
.reward-meta {
  display: block;
  font-size: 22rpx;
  color: rgba(255, 255, 255, 0.78);
}

.title {
  display: block;
  margin-top: 8rpx;
  font-size: 40rpx;
  font-weight: 800;
}

.total-box {
  flex-shrink: 0;
  text-align: right;
}

.total-value {
  display: block;
  margin-top: 8rpx;
  font-size: 36rpx;
  font-weight: 800;
}

.qr-panel,
.rule-card,
.list-card {
  margin-top: 24rpx;
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
}

.qr-image,
.qr-placeholder,
.qr-empty {
  width: 360rpx;
  height: 360rpx;
  margin: 0 auto;
  border-radius: 24rpx;
  background: var(--brand-surface-soft);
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
  border-radius: 20rpx;
}

.qr-empty {
  flex-direction: column;
  padding: 28rpx;
  box-sizing: border-box;
  text-align: center;
}

.qr-empty-title {
  font-size: 28rpx;
  font-weight: 700;
  color: #2e1065;
}

.qr-empty-text,
.rule-text,
.empty-text {
  display: block;
  margin-top: 12rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.code-row,
.section-head,
.reward-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
}

.code-row {
  margin-top: 24rpx;
}

.code-value,
.summary-value,
.reward-title,
.section-title {
  color: #111827;
}

.code-value {
  display: block;
  margin-top: 8rpx;
  font-size: 34rpx;
  font-weight: 800;
}

.code-actions {
  display: flex;
  gap: 16rpx;
}

.copy-btn,
.refresh-btn {
  height: 68rpx;
  padding: 0 24rpx;
  border-radius: 999rpx;
  border: none;
  background: #ede9fe;
  color: #6d28d9;
  font-size: 24rpx;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18rpx;
  margin-top: 24rpx;
}

.summary-card {
  padding: 26rpx;
  border-radius: 22rpx;
  background: #ffffff;
}

.summary-value {
  display: block;
  font-size: 34rpx;
  font-weight: 800;
}

.summary-label {
  margin-top: 10rpx;
  color: #6b7280;
}

.list-card {
  margin-bottom: 32rpx;
}

.section-title {
  font-size: 30rpx;
  font-weight: 700;
}

.reward-row {
  padding: 22rpx 0;
  border-top: 1rpx solid rgba(148, 163, 184, 0.18);
}

.reward-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
}

.reward-meta {
  margin-top: 10rpx;
  color: #6b7280;
}

.reward-amount {
  flex-shrink: 0;
  color: #6d28d9;
  font-size: 28rpx;
  font-weight: 800;
}
</style>
