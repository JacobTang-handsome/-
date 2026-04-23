<template>
  <view class="page">
    <view class="card feedback-card">
      <text class="title">登录说明</text>
      <text class="subtitle">
        正式版支持微信登录和手机号验证码登录。是否开放手机号入口、游客模式和案例模式，都由后台统一控制。
      </text>

      <view class="role-box">
        <text class="role-title">当前准备以以下身份继续</text>
        <view class="role-preview">
          <text class="role-name">{{ roleLabel }}</text>
          <text class="role-tip">{{ roleTip }}</text>
        </view>
      </view>

      <view class="step-box">
        <text class="step-title">正式版登录路径</text>
        <text class="step-item">1. 微信已绑定手机号时，可直接完成登录。</text>
        <text class="step-item">2. 微信未绑定手机号时，需要先完成手机号验证码绑定。</text>
        <text class="step-item">3. 手机号验证码登录是否显示，由后台开关统一控制。</text>
        <text class="step-item">4. 资料完整度、发帖权限和案例模式也都由后台开关与资料状态共同决定。</text>
      </view>

      <button class="primary-btn feedback-button" @click="goLogin">返回登录并继续</button>
    </view>
  </view>
</template>

<script>
import { triggerHaptic } from "../../utils/haptics";

export default {
  data() {
    return {
      role: "teacher",
    };
  },
  computed: {
    roleLabel() {
      return this.role === "teacher" ? "老师" : "家长/学生";
    },
    roleTip() {
      return this.role === "teacher"
        ? "老师需要完善基础资料、简历和认证状态后，再按后台规则发布帖子。"
        : "家长/学生需要完善基础资料与需求说明后，再按后台规则发布帖子。";
    },
  },
  onLoad(query) {
    this.role = query?.role || "teacher";
  },
  methods: {
    goLogin() {
      triggerHaptic("tap");
      uni.navigateBack({ delta: 1 });
    },
  },
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 32rpx;
  box-sizing: border-box;
  background: #ffffff;
}

.card {
  margin-top: 80rpx;
  padding: 36rpx 32rpx;
  border-radius: 28rpx;
  background: #ffffff;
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

.role-box,
.step-box {
  margin-top: 28rpx;
  padding: 24rpx;
  border-radius: 22rpx;
  background: var(--brand-surface-soft);
}

.role-title,
.step-title {
  display: block;
  font-size: 26rpx;
  font-weight: 700;
  color: #4c1d95;
}

.role-preview {
  margin-top: 16rpx;
}

.role-name {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: var(--brand-primary-deep);
}

.role-tip,
.step-item {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.primary-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  margin-top: 28rpx;
  padding: 24rpx;
  border-radius: 20rpx;
  font-size: 28rpx;
  background: var(--brand-primary-strong);
  color: #ffffff;
}
</style>
