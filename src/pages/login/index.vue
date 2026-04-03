<template>
  <view class="page flex flex-col items-center justify-center min-h-screen bg-slate-100 px-4 py-8">
    <view class="mb-8 text-center">
      <text class="block text-2xl font-bold text-slate-900">家教平台</text>
      <text class="mt-2 block text-sm text-slate-500">登录后发布需求、联系老师</text>
    </view>

    <view class="w-full max-w-md rounded-2xl bg-white p-6 shadow-card">
      <text class="mb-6 block text-center text-lg font-semibold text-slate-800">登录</text>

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

        <button
          class="mt-2 w-full rounded-xl bg-brand-600 py-3 text-center text-base font-semibold text-white"
          @click="login"
        >
          登录
        </button>

        <!-- 临时：联动测试前后端（调用 JWT 接口并拉取 /users/me/） -->
        <button
          class="mt-3 w-full rounded-xl bg-slate-50 py-3 text-center text-base font-semibold text-slate-700 ring-1 ring-slate-200"
          @click="backendLinkTest"
        >
          联动测试：获取后端用户信息
        </button>

        <view class="flex justify-between pt-1 text-sm">
          <button class="text-brand-600" @click="navigateToRegister">注册新账号</button>
          <button class="text-slate-500" @click="forgotPassword">忘记密码</button>
        </view>

        <view class="mt-4 border-t border-slate-100 pt-5">
          <text class="mb-4 block text-center text-xs text-slate-400">其他登录方式（演示）</text>
          <view class="flex justify-center gap-4">
            <button
              v-for="(item, i) in socialDemo"
              :key="i"
              class="flex h-12 w-12 items-center justify-center rounded-full bg-slate-50 text-xl ring-1 ring-slate-200"
            >
              <text>{{ item }}</text>
            </button>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script>
import { wechatLogin } from '../../api/auth';
import { getMe } from '../../api/user';
import { setTokens } from '../../utils/token';

export default {
  data() {
    return {
      phone: '',
      code: '',
      countdown: 0,
      socialDemo: ['🍎', '🤖', '💬'],
    };
  },
  methods: {
    async backendLinkTest() {
      try {
        // 当前后端支持未配置微信 AppID/Secret 时的 mock openid，
        // 所以测试时可以直接传任意 code。
        const authRes = await wechatLogin(`dev_code_${Date.now()}`);
        setTokens({ access: authRes.access, refresh: authRes.refresh });

        const me = await getMe();
        uni.showToast({
          title: `联动成功：${me.nickname || me.phone || me.wechat_openid || 'user'}`,
          icon: 'success',
        });
      } catch (e) {
        uni.showToast({
          title: `联动失败：${e.message || e}`,
          icon: 'none',
        });
      }
    },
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
    login() {
      if (!this.phone || !this.code) {
        uni.showToast({ title: '请填写手机号和验证码', icon: 'none' });
        return;
      }
      uni.showToast({ title: '登录成功', icon: 'success' });
      uni.switchTab({ url: '/pages/index/index' });
    },
    navigateToRegister() {
      uni.navigateTo({ url: '/pages/register/index' });
    },
    forgotPassword() {
      uni.showToast({ title: '找回密码功能开发中', icon: 'none' });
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
