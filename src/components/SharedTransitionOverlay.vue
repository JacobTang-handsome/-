<template>
  <view v-if="state?.visible" class="shared-transition-overlay">
    <view
      v-if="state.shell"
      class="shared-transition-shell"
      :style="state.shell.style"
    ></view>

    <view
      v-if="state.title"
      class="shared-transition-title"
      :style="state.title.style"
    >
      <text class="shared-transition-title-text" :style="state.title.textStyle">
        {{ state.title.text }}
      </text>
    </view>

    <view
      v-if="state.avatar"
      class="shared-transition-avatar"
      :style="state.avatar.style"
    >
      <image
        v-if="state.avatar.url"
        class="shared-transition-avatar-image"
        :src="state.avatar.url"
        mode="aspectFill"
      />
      <text v-else class="shared-transition-avatar-text" :style="state.avatar.textStyle">
        {{ state.avatar.text }}
      </text>
    </view>
  </view>
</template>

<script setup>
defineProps({
  state: {
    type: Object,
    default: () => null,
  },
});
</script>

<style scoped>
.shared-transition-overlay {
  position: fixed;
  inset: 0;
  z-index: 999;
  pointer-events: none;
}

.shared-transition-shell,
.shared-transition-title,
.shared-transition-avatar {
  position: fixed;
  box-sizing: border-box;
  pointer-events: none;
}

.shared-transition-shell {
  background: #ffffff;
  box-shadow: 0 16rpx 42rpx rgba(126, 105, 171, 0.16);
}

.shared-transition-title {
  display: flex;
  align-items: flex-start;
}

.shared-transition-title-text {
  display: block;
  width: 100%;
  color: #24104f;
}

.shared-transition-avatar {
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, var(--brand-surface-strong), rgba(var(--brand-primary-rgb), 0.3));
  color: var(--brand-primary-deep);
  box-shadow: 0 12rpx 32rpx rgba(126, 105, 171, 0.16);
}

.shared-transition-avatar-image {
  width: 100%;
  height: 100%;
}

.shared-transition-avatar-text {
  display: block;
  width: 100%;
  text-align: center;
  font-weight: 700;
  color: var(--brand-primary-deep);
}
</style>
