<template>
  <view class="container flex flex-col items-center justify-center min-h-screen bg-gray-50 p-4">
    <view class="register-card bg-white rounded-lg shadow-md p-6 w-full max-w-md">
      <text class="text-2xl font-bold text-center text-gray-800 mb-6">注册</text>
      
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
        
        <view class="form-group">
          <text class="block text-sm font-medium text-gray-700 mb-1">设置密码</text>
          <input 
            type="password" 
            class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            placeholder="请设置密码"
            v-model="password"
          />
        </view>
        
        <view class="form-group">
          <text class="block text-sm font-medium text-gray-700 mb-1">确认密码</text>
          <input 
            type="password" 
            class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            placeholder="请确认密码"
            v-model="confirmPassword"
          />
        </view>
        
        <button 
          class="w-full py-3 bg-blue-500 text-white rounded-lg font-medium text-center"
          @click.prevent="register"
        >
          注册
        </button>
        
        <view class="flex justify-center text-sm text-gray-600">
          <text>已有账号？</text>
          <button @click.prevent="navigateToLogin" class="text-blue-500 ml-1">立即登录</button>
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
      password: '',
      confirmPassword: '',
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
    register() {
      if (!this.phone || !this.code || !this.password || !this.confirmPassword) {
        uni.showToast({ title: '请填写所有信息', icon: 'none' });
        return;
      }
      
      if (this.password !== this.confirmPassword) {
        uni.showToast({ title: '两次密码输入不一致', icon: 'none' });
        return;
      }
      
      // 模拟注册
      uni.showToast({ title: '注册成功', icon: 'success' });
      uni.navigateTo({ url: '/pages/login/index' });
    },
    navigateToLogin() {
      uni.navigateTo({ url: '/pages/login/index' });
    }
  }
};
</script>

<style scoped>
.container {
  min-height: 100vh;
}
</style>