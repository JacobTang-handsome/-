<template>
  <view class="page flex flex-col items-center justify-center min-h-screen bg-slate-100 px-4 py-8">
    <view class="mb-8 text-center">
      <text class="block text-2xl font-bold text-slate-900">创建账号</text>
      <text class="mt-2 block text-sm text-slate-500">加入家教平台，找到合适的老师</text>
    </view>

    <view class="w-full max-w-md rounded-2xl bg-white p-6 shadow-card">
      <text class="mb-6 block text-center text-lg font-semibold text-slate-800">注册</text>

      <view class="flex flex-col gap-4">
        <view>
          <text class="mb-2 block text-sm font-medium text-slate-600">手机号</text>
          <input
            type="tel"
            class="input-field"
            placeholder="请输入手机号"
            v-model="phone"
          />
        </view>

        <view>
          <text class="mb-2 block text-sm font-medium text-slate-600">验证码</text>
          <view class="flex items-stretch gap-2">
            <input
              type="text"
              class="input-field flex-1 min-w-0"
              placeholder="请输入验证码"
              v-model="code"
            />
            <button
              class="shrink-0 rounded-xl px-3 py-2 text-sm font-medium text-white"
              :class="countdown > 0 ? 'bg-slate-300' : 'bg-brand-600'"
              @click="sendCode"
              :disabled="countdown > 0"
            >
              {{ countdown > 0 ? `${countdown}s` : '获取验证码' }}
            </button>
          </view>
        </view>

        <view>
          <text class="mb-2 block text-sm font-medium text-slate-600">设置密码</text>
          <input
            type="password"
            class="input-field"
            placeholder="请设置密码"
            v-model="password"
          />
        </view>

        <view>
          <text class="mb-2 block text-sm font-medium text-slate-600">确认密码</text>
          <input
            type="password"
            class="input-field"
            placeholder="请再次输入密码"
            v-model="confirmPassword"
          />
        </view>

        <button
          class="mt-2 w-full rounded-xl bg-brand-600 py-3 text-center text-base font-semibold text-white"
          @click="register"
        >
          注册
        </button>

        <view class="flex justify-center pt-1 text-sm text-slate-600">
          <text>已有账号？</text>
          <button class="ml-1 font-medium text-brand-600" @click="navigateToLogin">立即登录</button>
        </view>
      </view>
    </view>
  </view>
</template>

<script>
export default {
  data() {
    return {
      phone: '',
      code: '',
      password: '',
      confirmPassword: '',
      countdown: 0,
    };
  },
  methods: {
    sendCode() {
      if (!this.phone) {
        uni.showToast({ title: '请输入手机号', icon: 'none' });
        return;
      }
      uni.showToast({ title: '验证码已发送', icon: 'success' });
      this.countdown = 60;
      const timer = setInterval(() => {
        this.countdown--;
        if (this.countdown <= 0) {
          clearInterval(timer);
        }
      }, 1000);
    },
    register() {
      if (!this.phone || !this.code || !this.password || !this.confirmPassword) {
        uni.showToast({ title: '请填写所有信息', icon: 'none' });
        return;
      }
      if (this.password !== this.confirmPassword) {
        uni.showToast({ title: '两次密码输入不一致', icon: 'none' });
        return;
      }
      uni.showToast({ title: '注册成功', icon: 'success' });
      uni.navigateTo({ url: '/pages/login/index' });
    },
    navigateToLogin() {
      uni.navigateTo({ url: '/pages/login/index' });
    },
  },
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  box-sizing: border-box;
}

.input-field {
  width: 100%;
  box-sizing: border-box;
  padding: 24rpx 28rpx;
  border-radius: 24rpx;
  border: 2rpx solid #e2e8f0;
  background-color: #f8fafc;
  font-size: 28rpx;
  color: #0f172a;
}
</style>
