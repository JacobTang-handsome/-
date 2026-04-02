<template>
  <view class="container flex flex-col items-center justify-center min-h-screen bg-gray-50 p-4">
    <view class="login-card bg-white rounded-lg shadow-md p-6 w-full max-w-md">
      <text class="text-2xl font-bold text-center text-gray-800 mb-6">登录</text>
      
      <form class="space-y-4">
        <view class="form-group">
          <text class="block text-sm font-medium text-gray-700 mb-1">手机号</text>
          <input 
            type="tel" 
            class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            placeholder="请输入手机号"
            v-model="phone"
          />
        </view>
        
        <view class="form-group">
          <text class="block text-sm font-medium text-gray-700 mb-1">验证码</text>
          <view class="flex space-x-2">
            <input 
              type="text" 
              class="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              placeholder="请输入验证码"
              v-model="code"
            />
            <button 
              class="px-4 py-2 bg-blue-500 text-white rounded-lg font-medium"
              @click.prevent="sendCode"
              :disabled="countdown > 0"
            >
              {{ countdown > 0 ? `${countdown}秒后重发` : '获取验证码' }}
            </button>
          </view>
        </view>
        
        <button 
          class="w-full py-3 bg-blue-500 text-white rounded-lg font-medium text-center"
          @click.prevent="login"
        >
          登录
        </button>
        
        <view class="flex justify-between text-sm text-gray-600">
          <button @click.prevent="navigateToRegister">注册新账号</button>
          <button @click.prevent="forgotPassword">忘记密码</button>
        </view>
        
        <view class="mt-6">
          <text class="block text-center text-sm text-gray-600 mb-4">其他登录方式</text>
          <div class="flex justify-center space-x-6">
            <button class="text-gray-600">
              <text class="text-2xl">🍎</text>
            </button>
            <button class="text-gray-600">
              <text class="text-2xl">🤖</text>
            </button>
            <button class="text-gray-600">
              <text class="text-2xl">💬</text>
            </button>
          </div>
        </view>
      </form>
    </view>
  </view>
</template>

<script>
export default {
  data() {
    return {
      phone: '',
      code: '',
      countdown: 0
    };
  },
  methods: {
    sendCode() {
      if (!this.phone) {
        uni.showToast({ title: '请输入手机号', icon: 'none' });
        return;
      }
      
      // 模拟发送验证码
      uni.showToast({ title: '验证码已发送', icon: 'success' });
      
      // 开始倒计时
      this.countdown = 60;
      const timer = setInterval(() => {
        this.countdown--;
        if (this.countdown <= 0) {
          clearInterval(timer);
        }
      }, 1000);
    },
    login() {
      if (!this.phone || !this.code) {
        uni.showToast({ title: '请填写手机号和验证码', icon: 'none' });
        return;
      }
      
      // 模拟登录
      uni.showToast({ title: '登录成功', icon: 'success' });
      uni.switchTab({ url: '/pages/index/index' });
    },
    navigateToRegister() {
      uni.navigateTo({ url: '/pages/register/index' });
    },
    forgotPassword() {
      uni.showToast({ title: '找回密码功能开发中', icon: 'none' });
    }
  }
};
</script>

<style scoped>
.container {
  min-height: 100vh;
}
</style>