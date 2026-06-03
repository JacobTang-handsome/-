<template>
  <view class="coupons-page">
    <view class="hero feedback-card">
      <text class="hero-title">我的优惠券</text>
      <text class="hero-subtitle">仅用于支付信息服务费</text>
    </view>

    <view class="tabs">
      <button
        v-for="item in tabs"
        :key="item.key"
        class="tab-btn feedback-button"
        :class="{ 'tab-btn--active': activeTab === item.key }"
        @click="activeTab = item.key"
      >
        {{ item.label }}
      </button>
    </view>

    <view v-if="loading" class="list-card feedback-card">
      <text class="empty-text">加载中...</text>
    </view>
    <view v-else-if="currentCoupons.length === 0" class="list-card feedback-card">
      <text class="empty-text">暂无优惠券</text>
    </view>
    <view v-else class="coupon-list">
      <view v-for="coupon in currentCoupons" :key="coupon.id" class="coupon-card feedback-card">
        <view class="coupon-head">
          <view class="coupon-main">
            <text class="coupon-title">{{ coupon.title }}</text>
            <text class="coupon-subtitle">仅信息服务费可用</text>
          </view>
          <text class="coupon-badge">{{ coupon.discount_label }}</text>
        </view>
        <text class="coupon-line">有效期至：{{ formatTime(coupon.expires_at) }}</text>
        <text class="coupon-line">状态：{{ statusText(coupon.status) }}</text>
      </view>
    </view>
  </view>
</template>

<script>
import { getMyCoupons } from "./api/coupons";

export default {
  data() {
    return {
      loading: false,
      activeTab: "unused",
      coupons: {
        unused: [],
        used: [],
        expired: [],
      },
      tabs: [
        { key: "unused", label: "可用" },
        { key: "used", label: "已使用" },
        { key: "expired", label: "已过期" },
      ],
    };
  },
  computed: {
    currentCoupons() {
      return this.coupons[this.activeTab] || [];
    },
  },
  onShow() {
    this.loadCoupons();
  },
  methods: {
    async loadCoupons() {
      if (this.loading) return;
      this.loading = true;
      try {
        this.coupons = await getMyCoupons();
      } catch (error) {
        uni.showToast({ title: error.message || "加载失败", icon: "none" });
      } finally {
        this.loading = false;
      }
    },
    statusText(status) {
      return {
        unused: "可用",
        locked: "已锁定",
        used: "已使用",
        expired: "已过期",
        revoked: "已作废",
      }[status] || "未知";
    },
    formatTime(value) {
      if (!value) return "--";
      const date = new Date(value);
      if (Number.isNaN(date.getTime())) return "--";
      return date.toLocaleDateString("zh-CN");
    },
  },
};
</script>

<style scoped>
.coupons-page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background:
    radial-gradient(circle at 50% 0%, rgba(var(--brand-primary-rgb), 0.1), rgba(var(--brand-primary-rgb), 0) 28%),
    linear-gradient(180deg, #fcf9ff 0%, #f9f5ff 100%);
}

.hero,
.list-card,
.coupon-card {
  background: #ffffff;
  border-radius: 28rpx;
  box-shadow: 0 16rpx 36rpx rgba(126, 105, 171, 0.06);
}

.hero {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 34rpx 28rpx;
}

.hero-title {
  display: block;
  font-size: 42rpx;
  font-weight: 800;
  color: #2e1065;
}

.hero-subtitle {
  display: block;
  margin-top: 12rpx;
  font-size: 25rpx;
  color: #7c7297;
}

.tabs {
  display: flex;
  gap: 16rpx;
  margin: 24rpx 0;
}

.tab-btn {
  flex: 1;
  height: 88rpx;
  line-height: 88rpx;
  border-radius: 24rpx;
  border: 0;
  background: #f6f1ff;
  color: #9c83df;
  font-size: 30rpx;
  font-weight: 600;
}

.tab-btn::after {
  border: none;
}

.tab-btn--active {
  background: linear-gradient(135deg, #b69af6 0%, #a88cf0 100%);
  color: #ffffff;
  box-shadow: 0 14rpx 28rpx rgba(168, 140, 240, 0.18);
}

.list-card,
.coupon-card {
  padding: 28rpx;
  border: 1rpx solid rgba(168, 140, 240, 0.08);
}

.coupon-list {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.coupon-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16rpx;
}

.coupon-main {
  min-width: 0;
}

.coupon-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #111827;
}

.coupon-subtitle,
.coupon-line,
.empty-text {
  display: block;
  margin-top: 12rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #7c7297;
}

.coupon-badge {
  flex-shrink: 0;
  min-width: 130rpx;
  padding: 14rpx 18rpx;
  border-radius: 20rpx;
  background: #f6f1ff;
  color: #9c83df;
  font-size: 24rpx;
  font-weight: 700;
  text-align: center;
}

.empty-text {
  text-align: center;
  padding: 32rpx 0;
}

.list-card {
  min-height: 180rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
