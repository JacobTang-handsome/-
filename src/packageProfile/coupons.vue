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
          <view>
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
import { getMyCoupons } from "../api/coupons";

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
  background: linear-gradient(180deg, #f7f1ff 0%, #fbf7ff 100%);
}

.hero,
.list-card,
.coupon-card {
  background: #ffffff;
  border-radius: 24rpx;
  padding: 28rpx;
}

.hero-title {
  display: block;
  font-size: 38rpx;
  font-weight: 800;
  color: #2e1065;
}

.hero-subtitle {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  color: #6b7280;
}

.tabs {
  display: flex;
  gap: 16rpx;
  margin: 24rpx 0;
}

.tab-btn {
  flex: 1;
  height: 72rpx;
  border-radius: 999rpx;
  border: 0;
  background: rgba(124, 58, 237, 0.08);
  color: #6b21a8;
  font-size: 26rpx;
}

.tab-btn--active {
  background: #7c3aed;
  color: #ffffff;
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
  margin-top: 10rpx;
  font-size: 24rpx;
  color: #6b7280;
}

.coupon-badge {
  flex-shrink: 0;
  padding: 10rpx 18rpx;
  border-radius: 999rpx;
  background: #ede9fe;
  color: #6d28d9;
  font-size: 24rpx;
  font-weight: 700;
}
</style>
