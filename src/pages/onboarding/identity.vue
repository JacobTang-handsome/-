<template>
  <view class="page">
    <view class="panel">
      <view class="hero-row">
        <view
          class="hero-option"
          :class="{ active: selectedHeroGroup === 'student' }"
          @click="selectHeroGroup('student')"
        >
          <image class="hero" :src="studentImage" mode="aspectFit" />
        </view>
        <view
          class="hero-option"
          :class="{ active: selectedHeroGroup === 'teacher' }"
          @click="selectHeroGroup('teacher')"
        >
          <image class="hero" :src="teacherImage" mode="aspectFit" />
        </view>
      </view>
      <text class="title">欢迎来到云天鸽学习</text>
      <text class="subtitle">请选择你的真实身份。一个手机号只能绑定一个身份，完成登录后将无法自行修改。</text>

      <view class="role-grid">
        <button
          v-for="item in identityOptions"
          :key="item.value"
          class="role-btn feedback-button"
          :class="{ active: form.selectedIdentity === item.value, disabled: isOptionDisabled(item) }"
          :disabled="isOptionDisabled(item)"
          @click="selectIdentity(item)"
        >
          {{ item.label }}
        </button>
      </view>
      <text v-if="lockedIdentity" class="locked-tip">身份已绑定，无法修改。</text>

      <view class="field">
        <text class="label">真实姓名</text>
        <view class="name-row">
          <input
            v-model="form.surname"
            class="input name-input"
            :disabled="submitting"
            placeholder="姓"
            placeholder-style="color:#94a3b8;"
            @blur="persist"
          />
          <input
            v-model="form.givenName"
            class="input name-input"
            :disabled="submitting"
            placeholder="名"
            placeholder-style="color:#94a3b8;"
            @blur="persist"
          />
        </view>
      </view>

      <button class="primary-btn feedback-button" :disabled="submitting" @click="goNext">
        下一步
      </button>
    </view>
  </view>
</template>

<script>
import { studentRoleBirdSrc, teacherRoleBirdSrc } from "@/constants/static-images";
import { upsertMyProfile } from "@/api/profiles";
import { useSessionStore } from "@/store/session";
import {
  IDENTITY_OPTIONS,
  getIdentityLabel,
  getOnboardingState,
  saveOnboardingState,
} from "@/utils/onboarding";
import { triggerHaptic } from "@/utils/haptics";

const session = useSessionStore();

export default {
  data() {
    return {
      studentImage: studentRoleBirdSrc,
      teacherImage: teacherRoleBirdSrc,
      identityOptions: IDENTITY_OPTIONS,
      submitting: false,
      lockedIdentity: false,
      boundRole: "",
      form: getOnboardingState(),
    };
  },
  computed: {
    selectedHeroGroup() {
      return this.form.selectedIdentity === "teacher" ? "teacher" : "student";
    },
  },
  onShow() {
    const state = getOnboardingState();
    const me = session.state.me || {};
    this.boundRole = me.phone ? (me.role || "") : "";
    this.lockedIdentity = !!me.phone && !!me.role;
    if (this.lockedIdentity || this.boundRole) {
      const selectedIdentity = me.role === "teacher" ? "teacher" : "employer";
      this.form = {
        ...state,
        selectedIdentity,
        selectedRole: me.role,
        employerIdentity: me.employer_identity || state.employerIdentity,
        surname: state.surname || "",
        givenName: state.givenName || "",
      };
      saveOnboardingState(this.form);
      return;
    }
    this.form = state;
  },
  methods: {
    selectIdentity(item) {
      if (!item) return;
      if (this.isOptionDisabled(item)) return;
      this.form.selectedIdentity = item.value;
      this.form.selectedRole = item.role;
      this.form.employerIdentity = item.employerIdentity;
      this.persist();
      triggerHaptic("tap");
    },
    selectHeroGroup(group) {
      if (group === "teacher") {
        this.selectIdentity(this.identityOptions.find((item) => item.value === "teacher"));
        return;
      }
      this.selectIdentity(this.identityOptions.find((item) => item.value === "employer"));
    },
    isOptionDisabled(item) {
      return this.lockedIdentity || (!!this.boundRole && item.role !== this.boundRole);
    },
    persist() {
      saveOnboardingState({
        ...this.form,
        currentStep: "identity",
      });
    },
    goNext() {
      const surname = String(this.form.surname || "").trim();
      const givenName = String(this.form.givenName || "").trim();
      if (!this.form.selectedIdentity) {
        uni.showToast({ title: "请选择身份", icon: "none" });
        return;
      }
      if (!surname || !givenName) {
        uni.showToast({ title: "请填写姓和名", icon: "none" });
        return;
      }
      this.form.surname = surname;
      this.form.givenName = givenName;
      this.persist();

      const next = async () => {
        if (session.state.isAuthenticated && session.state.me?.phone) {
          this.submitting = true;
          try {
            const result = await upsertMyProfile({
              real_name: `${surname}${givenName}`,
              employer_identity: this.form.employerIdentity || undefined,
            });
            session.patchMe(result);
            await session.refreshMe(true);
          } catch (error) {
            uni.showToast({ title: error.message || "资料保存失败", icon: "none" });
            this.submitting = false;
            return;
          }
          this.submitting = false;
        }
        uni.navigateTo({ url: "/pages/onboarding/phone" });
      };
      if (this.lockedIdentity) {
        next();
        return;
      }
      uni.showModal({
        title: "确认身份",
        content: `请确认你的身份是「${getIdentityLabel(this.form.selectedIdentity)}」。该身份将与当前手机号绑定，后续不能自行修改。`,
        confirmText: "确认",
        cancelText: "再看看",
        success: (res) => {
          if (res.confirm) next();
        },
      });
    },
  },
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 32rpx;
  box-sizing: border-box;
  background: linear-gradient(180deg, var(--brand-surface-soft) 0%, #ffffff 68%, var(--brand-page-end-soft) 100%);
}

.panel {
  margin-top: 40rpx;
  padding: 34rpx 30rpx;
  border-radius: 28rpx;
  background: rgba(255, 255, 255, 0.94);
}

.hero-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 18rpx;
  margin-bottom: 18rpx;
}

.hero-option {
  height: 240rpx;
  padding: 10rpx;
  box-sizing: border-box;
  border-radius: 24rpx;
  border: 2rpx solid transparent;
  background: rgba(250, 245, 255, 0.72);
  opacity: 0.58;
  transition: opacity 180ms ease, border-color 180ms ease, background 180ms ease;
}

.hero-option.active {
  opacity: 1;
  border-color: rgba(var(--brand-primary-rgb), 0.38);
  background: #ffffff;
}

.hero {
  width: 100%;
  height: 220rpx;
}

.title {
  display: block;
  font-size: 42rpx;
  font-weight: 700;
  color: #2e1065;
}

.subtitle,
.locked-tip {
  display: block;
  margin-top: 12rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.role-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 16rpx;
  margin-top: 28rpx;
}

.role-btn {
  padding: 24rpx;
  border-radius: 20rpx;
  background: var(--brand-surface-soft);
  color: var(--brand-primary-deep);
  border: 2rpx solid var(--brand-surface-strong);
  font-size: 28rpx;
  font-weight: 700;
}

.role-btn.active {
  background: var(--brand-primary-strong);
  color: #ffffff;
  border-color: var(--brand-primary-strong);
}

.role-btn.disabled {
  opacity: 0.82;
}

.field {
  margin-top: 28rpx;
}

.label {
  display: block;
  margin-bottom: 10rpx;
  font-size: 24rpx;
  color: var(--brand-primary-deep);
}

.name-row {
  display: flex;
  gap: 16rpx;
}

.input {
  min-height: 88rpx;
  padding: 22rpx 24rpx;
  box-sizing: border-box;
  border: 2rpx solid var(--brand-surface-strong);
  border-radius: 20rpx;
  background: #ffffff;
  font-size: 28rpx;
  color: #1f2937;
}

.name-input {
  flex: 1;
  min-width: 0;
}

.primary-btn {
  margin-top: 30rpx;
  padding: 24rpx;
  border-radius: 20rpx;
  background: var(--brand-primary-strong);
  color: #ffffff;
  font-size: 28rpx;
}
</style>
