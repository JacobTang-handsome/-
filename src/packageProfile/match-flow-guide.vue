<template>
  <view class="page">
    <view class="hero-card">
      <text class="title">联系方式释放流程说明</text>
      <text class="subtitle">3步付款 · 72小时联系保障 · 超时自动取消</text>
    </view>

    <view class="mode-row">
      <button
        class="mode-btn"
        :class="{ active: activeMode === 'text' }"
        @click="activeMode = 'text'"
      >
        文字版
      </button>
      <button
        class="mode-btn"
        :class="{ active: activeMode === 'image' }"
        @click="activeMode = 'image'"
      >
        示意图版
      </button>
    </view>

    <template v-if="activeMode === 'text'">
      <view class="card">
        <text class="section-title">1. 先发生什么？</text>
        <text class="body">发布帖子 → 发送联系意向 → 发布方选择 → 浏览联系方确认继续 → 进入48小时付款期</text>
      </view>

      <view class="card">
        <text class="section-title">2. 48小时内按顺序付款</text>
        <text class="body">发布方保证金 → 浏览方保证金 → 信息服务费 → 释放联系方式</text>
      </view>

      <view class="card">
        <text class="section-title">3. 72小时联系保障</text>
        <text class="body">平台保障：联系方式真实有效、对方基本能联系上、核心信息没有严重虚假。</text>
        <text class="body">平台不保证：一定成交、试课满意、长期合作、后续履约。</text>
      </view>

      <view class="card">
        <text class="section-title">4. 72小时后</text>
        <text class="body">无投诉：订单完成，保证金退回，信息服务费不退。</text>
        <text class="body">有投诉：进入投诉处理，资金冻结，后台按结论处理。</text>
      </view>

      <view class="card">
        <text class="section-title">5. 超时没付款</text>
        <text class="body">48小时内未完成应付环节，订单自动取消。未释放联系方式前已付款项退款，不直接扣保证金。</text>
      </view>

      <view class="footer-note">先确认意向，再按顺序付款；付完信息服务费才会释放联系方式。释放后有72小时联系保障，超时未付款则自动取消。</view>
    </template>

    <view v-else class="image-card">
      <image class="guide-image" :src="guideImageSrc" mode="widthFix" />
    </view>
  </view>
</template>

<script setup>
import { ref } from "vue";

const activeMode = ref("text");
const guideImageSrc = "/packageProfile/static/match-flow-guide-visual.png";
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background:
    radial-gradient(circle at top, rgba(var(--brand-primary-rgb), 0.12), transparent 34%),
    linear-gradient(180deg, var(--brand-surface) 0%, #ffffff 42%);
}

.hero-card,
.card,
.image-card {
  margin-bottom: 20rpx;
  padding: 28rpx;
  border-radius: 28rpx;
  background: linear-gradient(180deg, #ffffff 0%, #fcfaff 100%);
  box-shadow: 0 18rpx 42rpx rgba(126, 105, 171, 0.12);
}

.hero-card {
  text-align: center;
}

.mode-row {
  display: flex;
  gap: 16rpx;
  margin-bottom: 20rpx;
}

.mode-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 76rpx;
  border-radius: 22rpx;
  background: #f6f1ff;
  color: #9c83df;
  border: 1rpx solid #eee5ff;
  font-size: 24rpx;
  font-weight: 600;
  text-align: center;
}

.mode-btn.active {
  background: linear-gradient(135deg, #b69af6 0%, #a88cf0 100%);
  color: #ffffff;
  border-color: #b69af6;
  box-shadow: 0 10rpx 22rpx rgba(182, 154, 246, 0.18);
}

.title,
.section-title {
  display: block;
  color: #2e1065;
  font-size: 30rpx;
  font-weight: 700;
}

.subtitle,
.body,
.footer-note {
  display: block;
  color: #7c6f98;
  font-size: 24rpx;
  line-height: 1.7;
}

.subtitle,
.body {
  margin-top: 10rpx;
}

.title,
.subtitle {
  text-align: center;
}

.footer-note {
  margin-top: 12rpx;
  padding: 0 8rpx 28rpx;
  color: #7f43f5;
  font-weight: 600;
}

.image-card {
  padding: 18rpx;
}

.guide-image {
  display: block;
  width: 100%;
  border-radius: 20rpx;
}
</style>
