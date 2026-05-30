<template>
  <view class="referrals-page">
    <view class="hero feedback-card">
      <view>
        <text class="eyebrow">邀请有奖</text>
        <text class="title">推荐奖励 {{ commissionPercent }}</text>
      </view>
      <view class="total-box">
        <text class="total-label">累计奖励</text>
        <text class="total-value">¥{{ money(summary.issued_reward_total) }}</text>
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
          <button class="copy-btn feedback-button" @click="copyCode">Copy</button>
          <button class="copy-btn feedback-button" open-type="share">Share</button>
        </view>
      </view>
    </view>

    <view class="rule-card feedback-card">
      <text class="rule-text">邀请好友注册并完成首个有效订单后，你可获得该笔平台信息服务费 {{ commissionPercent }} 的邀请奖励。</text>
      <text class="rule-text">奖励将在订单完成且无退款、投诉后进入可用余额。每位新用户仅可产生一次有效订单奖励。</text>
      <text class="rule-text">推荐奖励属于平台活动奖励，平台有权对异常邀请、虚假交易、刷单、跳单、恶意操作等行为进行冻结、取消或追回奖励。</text>
    </view>

    <view class="summary-grid">
      <view class="summary-card feedback-card">
        <text class="summary-value">{{ summary.invited_count || 0 }}</text>
        <text class="summary-label">已邀请</text>
      </view>
      <view class="summary-card feedback-card">
        <text class="summary-value">{{ commissionPercent }}</text>
        <text class="summary-label">奖励比例</text>
      </view>
      <view class="summary-card feedback-card">
        <text class="summary-value">¥{{ money(summary.frozen_reward) }}</text>
        <text class="summary-label">待结算</text>
      </view>
      <view class="summary-card feedback-card">
        <text class="summary-value">¥{{ money(summary.available_reward) }}</text>
        <text class="summary-label">可用奖励</text>
      </view>
    </view>

    <view class="list-card feedback-card">
      <view class="section-head">
        <text class="section-title">最近奖励</text>
        <button class="refresh-btn feedback-button" :disabled="loading" @click="loadSummary">刷新</button>
      </view>

      <view v-if="loading" class="reward-row">
        <view class="line-skeleton wide feedback-skeleton-block"></view>
        <view class="line-skeleton feedback-skeleton-block"></view>
      </view>
      <view v-else-if="recentRewards.length === 0" class="empty-box">
        <text class="empty-text">暂无推荐奖励</text>
      </view>
      <view v-else>
        <view v-for="reward in recentRewards" :key="reward.id" class="reward-row">
          <view>
            <text class="reward-title">{{ reward.invitee_name || `用户 #${reward.invitee}` }}</text>
            <text class="reward-meta">信息服务费 ¥{{ money(reward.info_fee_amount) }} · {{ formatTime(reward.issued_at || reward.created_at) }}</text>
          </view>
          <text class="reward-amount">+¥{{ money(reward.reward_amount) }}</text>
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
        commission_rate: "0.2000",
        frozen_reward: "0.00",
        available_reward: "0.00",
        invited_count: 0,
        issued_reward_total: "0.00",
        recent_rewards: [],
      },
    };
  },
  computed: {
    recentRewards() {
      return this.summary.recent_rewards || [];
    },
    normalizedQrCodeUrl() {
      return normalizeImageUrl(this.summary.qrcode_url || this.summary.qr_code_url, {
        label: "referrals.qr_code_url",
      });
    },
    commissionPercent() {
      const value = Number(this.summary.commission_rate || 0);
      return Number.isFinite(value) ? `${Math.round(value * 100)}%` : "20%";
    },
  },
  onShow() {
    this.loadSummary();
  },
  onShareAppMessage() {
    return createReferralShareMessage({
      title: "Find a reliable tutor",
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
    money(value) {
      const number = Number(value || 0);
      return Number.isFinite(number) ? number.toFixed(2) : "0.00";
    },
    formatTime(value) {
      if (!value) return "";
      const date = new Date(value);
      if (Number.isNaN(date.getTime())) return "";
      return date.toLocaleDateString("zh-CN");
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
  font-size: 32rpx;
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
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.code-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
  margin-top: 28rpx;
  padding: 20rpx 24rpx;
  border-radius: 18rpx;
  background: var(--brand-surface-soft);
}

.code-actions {
  display: flex;
  gap: 12rpx;
  flex-shrink: 0;
}

.code-label {
  color: #6b7280;
}

.code-value {
  display: block;
  margin-top: 6rpx;
  font-size: 32rpx;
  font-weight: 800;
  color: #2e1065;
}

.copy-btn,
.refresh-btn {
  flex-shrink: 0;
  padding: 14rpx 22rpx;
  border-radius: 16rpx;
  background: var(--brand-gradient);
  color: #ffffff;
  font-size: 24rpx;
  box-shadow: 0 10rpx 22rpx rgba(126, 105, 171, 0.16);
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16rpx;
  margin-top: 24rpx;
}

.summary-card {
  padding: 28rpx 24rpx;
  border-radius: 24rpx;
  background: #ffffff;
}

.summary-value {
  display: block;
  font-size: 34rpx;
  font-weight: 800;
  color: var(--brand-primary-strong);
}

.summary-label {
  margin-top: 8rpx;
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

.reward-row {
  padding: 24rpx 0;
  border-top: 1rpx solid rgba(var(--brand-primary-rgb), 0.12);
}

.section-head + .reward-row,
.section-head + view .reward-row:first-child {
  margin-top: 16rpx;
}

.reward-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #1f2937;
}

.reward-meta {
  margin-top: 8rpx;
  color: #6b7280;
}

.reward-amount {
  flex-shrink: 0;
  font-size: 30rpx;
  font-weight: 800;
  color: #16a34a;
}

.empty-box {
  padding: 40rpx 0 16rpx;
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
