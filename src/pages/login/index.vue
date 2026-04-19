<template>
  <view class="page">
    <view class="login-card feedback-card" :class="{ 'is-pending': submitting }">
      <text class="title">选择身份并登录</text>
      <text class="subtitle">登录后才能查看信息、搜索、发布和合作进度。</text>

      <view class="role-section">
        <text class="label">我是</text>
        <view class="role-row">
          <button
            v-for="item in roleOptions"
            :key="item.value"
            class="role-btn feedback-button"
            :class="{ active: role === item.value, 'is-disabled': submitting }"
            :disabled="submitting"
            @click="role = item.value"
          >
            <view class="role-visual">
              <image class="role-illustration" :src="item.image" mode="aspectFit" />
            </view>
            <view class="role-copy">
              <text class="role-name">{{ item.label }}</text>
              <text class="role-desc">{{ item.desc }}</text>
            </view>
          </button>
        </view>
      </view>

      <view class="field">
        <text class="label">手机号</text>
        <input
          v-model="phone"
          type="tel"
          class="input-field"
          :disabled="submitting"
          placeholder="请输入手机号"
          placeholder-style="color:#94a3b8;"
          :cursor-spacing="32"
          :adjust-position="true"
        />
      </view>

      <view class="field">
        <text class="label">验证码</text>
        <view class="code-row">
          <input
            v-model="code"
            type="text"
            class="input-field code-input"
            :disabled="submitting"
            placeholder="请输入验证码"
            placeholder-style="color:#94a3b8;"
            :cursor-spacing="32"
            :adjust-position="true"
          />
          <button
            class="code-btn feedback-button"
            :class="countdown > 0 || submitting ? 'disabled-btn is-disabled' : 'primary-inline-btn'"
            :disabled="countdown > 0 || submitting"
            @click="sendCode"
          >
            {{ countdown > 0 ? `${countdown}s` : "发送验证码" }}
          </button>
        </view>
      </view>

      <button
        class="primary-btn feedback-button"
        :class="{ 'is-pending': submitting, 'is-disabled': submitting }"
        :disabled="submitting"
        @click="login"
      >
        {{ submitting ? "登录中..." : "立即登录" }}
      </button>

      <view class="footer-actions">
        <button class="text-btn feedback-button" :disabled="submitting" @click="navigateToRegister">查看注册说明</button>
        <button class="text-btn muted feedback-button" :disabled="submitting" @click="goGuestHome">先看看游客版</button>
      </view>
    </view>
  </view>
</template>

<script>
import teacherRoleBird from "@/static/teacher-role-bird.png";
import studentRoleBird from "@/static/student-role-bird.png";
import { wechatLogin } from "../../api/auth";
import { useSessionStore } from "../../store/session";
import { triggerHaptic } from "../../utils/haptics";

const session = useSessionStore();

export default {
  data() {
    return {
      phone: "",
      code: "",
      role: "teacher",
      countdown: 0,
      submitting: false,
      countdownTimer: null,
      roleOptions: [
        {
          value: "teacher",
          label: "老师",
          desc: "发布老师信息、完善简历、参与合作流程",
          image: teacherRoleBird,
        },
        {
          value: "employer",
          label: "家长/学生",
          desc: "发布找老师信息、发起联系并确认合作",
          image: studentRoleBird,
        },
      ],
    };
  },
  beforeUnmount() {
    if (this.countdownTimer) {
      clearInterval(this.countdownTimer);
      this.countdownTimer = null;
    }
  },
  methods: {
    async performMockLogin() {
      const authResult = await wechatLogin(`dev_code_${Date.now()}`, this.role);
      await session.loginWithTokens(
        {
          access: authResult.access,
          refresh: authResult.refresh,
        },
        authResult.user || null,
      );
    },
    sendCode() {
      if (!this.phone) {
        triggerHaptic("error");
        uni.showToast({ title: "请输入手机号", icon: "none" });
        return;
      }

      triggerHaptic("success");
      uni.showToast({ title: "验证码已发送", icon: "success" });
      this.countdown = 60;
      if (this.countdownTimer) {
        clearInterval(this.countdownTimer);
      }
      this.countdownTimer = setInterval(() => {
        this.countdown -= 1;
        if (this.countdown <= 0) {
          clearInterval(this.countdownTimer);
          this.countdownTimer = null;
        }
      }, 1000);
    },
    async login() {
      if (!this.phone || !this.code) {
        triggerHaptic("error");
        uni.showToast({ title: "请输入手机号和验证码", icon: "none" });
        return;
      }
      if (this.submitting) return;

      triggerHaptic("tap");
      this.submitting = true;
      try {
        await this.performMockLogin();
        triggerHaptic("success");
        uni.showToast({ title: "登录成功", icon: "success" });
        uni.switchTab({ url: "/pages/index/index" });
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({
          title: `登录失败：${error.message || error}`,
          icon: "none",
        });
      } finally {
        this.submitting = false;
      }
    },
    navigateToRegister() {
      triggerHaptic("tap");
      uni.navigateTo({ url: `/pages/register/index?role=${this.role}` });
    },
    goGuestHome() {
      triggerHaptic("tap");
      uni.switchTab({ url: "/pages/index/index" });
    },
  },
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 32rpx;
  box-sizing: border-box;
  background:
    radial-gradient(circle at top, rgba(168, 85, 247, 0.14), transparent 32%),
    linear-gradient(180deg, #fcfbff 0%, #ffffff 100%);
}

.login-card {
  margin-top: 80rpx;
  padding: 36rpx 32rpx;
  border-radius: 28rpx;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(10rpx);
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

.role-section,
.field {
  margin-top: 28rpx;
}

.label {
  display: block;
  margin-bottom: 10rpx;
  font-size: 24rpx;
  color: #6b21a8;
}

.role-row {
  display: flex;
  gap: 16rpx;
  align-items: stretch;
}

.role-btn {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 16rpx;
  padding: 20rpx;
  border-radius: 22rpx;
  text-align: left;
  background: #faf5ff;
  border: 2rpx solid #e9d5ff;
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease,
    background 0.2s ease;
}

.role-btn.active {
  background: #7c3aed;
  border-color: #7c3aed;
  box-shadow: 0 14rpx 30rpx rgba(124, 58, 237, 0.18);
}

.role-visual {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 248rpx;
  padding: 4rpx;
  border-radius: 18rpx;
  background: linear-gradient(180deg, #ffffff 0%, #f3e8ff 100%);
}

.role-btn.active .role-visual {
  background: rgba(255, 255, 255, 0.16);
}

.role-illustration {
  width: 100%;
  height: 224rpx;
}

.role-copy {
  display: block;
}

.role-name {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #3b0764;
}

.role-btn.active .role-name,
.role-btn.active .role-desc {
  color: #ffffff;
}

.role-desc {
  display: block;
  margin-top: 10rpx;
  font-size: 22rpx;
  line-height: 1.5;
  color: #6b7280;
}

.input-field {
  display: block;
  width: 100%;
  min-height: 88rpx;
  box-sizing: border-box;
  padding: 24rpx 26rpx;
  border: 2rpx solid #e9d5ff;
  border-radius: 20rpx;
  background: #faf5ff;
  font-size: 28rpx;
  line-height: 40rpx;
  text-align: left;
  color: #1f2937;
}

.code-row {
  display: flex;
  gap: 16rpx;
}

.code-input {
  flex: 1;
  min-width: 0;
}

.code-btn {
  min-width: 180rpx;
  border-radius: 20rpx;
  font-size: 24rpx;
}

.primary-btn,
.primary-inline-btn,
.disabled-btn {
  display: flex;
  align-items: center;
  justify-content: center;
}

.primary-inline-btn,
.disabled-btn {
  padding: 0 20rpx;
}

.primary-btn {
  margin-top: 28rpx;
  padding: 24rpx;
  border-radius: 20rpx;
  font-size: 28rpx;
  background: #7c3aed;
  color: #ffffff;
}

.primary-inline-btn {
  background: #7c3aed;
  color: #ffffff;
}

.disabled-btn {
  background: #d8b4fe;
  color: #ffffff;
}

.footer-actions {
  display: flex;
  justify-content: space-between;
  margin-top: 24rpx;
}

.text-btn {
  color: #7c3aed;
  font-size: 24rpx;
}

.text-btn.muted {
  color: #6b7280;
}
</style>
