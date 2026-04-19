<template>
  <view class="page">
    <view class="card feedback-card">
      <text class="title">注册说明</text>
      <text class="subtitle">当前版本使用微信登录模拟链路，首次登录时会根据你选择的身份创建账号。</text>

      <view class="role-box">
        <text class="role-title">当前准备以以下身份登录</text>
        <view class="role-preview">
          <text class="role-name">{{ roleLabel }}</text>
          <text class="role-tip">{{ roleTip }}</text>
        </view>
      </view>

      <view class="step-box">
        <text class="step-title">首次进入后的要求</text>
        <text class="step-item">1. 登录时选择身份，身份默认不可自行切换。</text>
        <text class="step-item">2. 老师和家长/学生都必须先完善资料，才能发布帖子。</text>
        <text class="step-item">3. 未登录只能看游客页，不能查看帖子、搜索、收藏或下单。</text>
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
        ? "需要完成基础资料、老师简历和学历认证后才能发布。"
        : "需要完成基础资料和需求资料后才能发布。";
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
  background: #faf5ff;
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
  color: #6d28d9;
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
  background: #7c3aed;
  color: #ffffff;
}
</style>
