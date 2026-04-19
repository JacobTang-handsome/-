<template>
  <view class="splash-page" :class="{ 'is-leaving': isLeaving }">
    <view class="glow glow-top"></view>
    <view class="glow glow-bottom"></view>

    <view class="content" :class="{ 'is-leaving': isLeaving }">
      <view class="bird-frame">
        <image class="bird-image" src="/static/student-role-bird.png" mode="aspectFit" />
      </view>

      <view class="copy">
        <text class="title">欢迎来到家教平台</text>
        <text class="subtitle">优质老师与家长需求，马上开始匹配</text>
      </view>

      <view class="brand-pill">
        <view class="brand-dot"></view>
        <text class="brand-text">正在进入首页</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from "vue";
import { onLoad, onUnload } from "@dcloudio/uni-app";

import { useSessionStore } from "@/store/session";

const session = useSessionStore();
const isLeaving = ref(false);

let revealTimer = null;
let leaveTimer = null;
let destroyed = false;

const enterHome = () => {
  if (destroyed) return;

  uni.switchTab({
    url: "/pages/index/index",
    fail: () => {
      uni.reLaunch({
        url: "/pages/index/index",
      });
    },
  });
};

onLoad(() => {
  session.initSession().catch((error) => {
    console.error("Session init failed in splash page", error);
  });

  revealTimer = setTimeout(() => {
    isLeaving.value = true;

    leaveTimer = setTimeout(() => {
      enterHome();
    }, 320);
  }, 1000);
});

onUnload(() => {
  destroyed = true;
  if (revealTimer) clearTimeout(revealTimer);
  if (leaveTimer) clearTimeout(leaveTimer);
  revealTimer = null;
  leaveTimer = null;
});
</script>

<style scoped>
.splash-page {
  position: relative;
  height: 100vh;
  min-height: 100vh;
  overflow: hidden;
  opacity: 1;
  background:
    radial-gradient(circle at 50% 18%, rgba(210, 179, 255, 0.4), rgba(210, 179, 255, 0) 28%),
    radial-gradient(circle at 20% 82%, rgba(237, 215, 255, 0.52), rgba(237, 215, 255, 0) 26%),
    linear-gradient(180deg, #fffdfd 0%, #fdf8ff 52%, #ffffff 100%);
  transition: opacity 320ms ease;
}

.splash-page.is-leaving {
  opacity: 0;
}

.content {
  position: relative;
  z-index: 2;
  height: 100%;
  min-height: 100vh;
  padding: 120rpx 48rpx 110rpx;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  transform: scale(1);
  transition:
    opacity 320ms ease,
    transform 320ms ease;
}

.content.is-leaving {
  opacity: 0;
  transform: scale(1.04);
}

.glow {
  position: absolute;
  border-radius: 9999rpx;
  filter: blur(18rpx);
  opacity: 0.82;
}

.glow-top {
  top: 140rpx;
  left: -60rpx;
  width: 280rpx;
  height: 280rpx;
  background: radial-gradient(circle, rgba(194, 144, 255, 0.42), rgba(194, 144, 255, 0));
}

.glow-bottom {
  right: -80rpx;
  bottom: 180rpx;
  width: 320rpx;
  height: 320rpx;
  background: radial-gradient(circle, rgba(242, 199, 255, 0.42), rgba(242, 199, 255, 0));
}

.bird-frame {
  width: 430rpx;
  height: 430rpx;
  border-radius: 9999rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.95), rgba(248, 240, 255, 0.92));
  box-shadow:
    0 28rpx 72rpx rgba(118, 77, 179, 0.14),
    inset 0 0 0 2rpx rgba(255, 255, 255, 0.78);
  animation: birdFloat 1.4s ease-in-out infinite;
}

.bird-image {
  width: 360rpx;
  height: 360rpx;
}

.copy {
  margin-top: 40rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
}

.title {
  font-size: 40rpx;
  font-weight: 700;
  color: #5e3a98;
  letter-spacing: 2rpx;
}

.subtitle {
  margin-top: 16rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #8b7a9d;
}

.brand-pill {
  margin-top: 34rpx;
  padding: 16rpx 24rpx;
  border-radius: 9999rpx;
  display: flex;
  align-items: center;
  gap: 12rpx;
  background: rgba(255, 255, 255, 0.82);
  box-shadow: 0 18rpx 40rpx rgba(126, 87, 194, 0.08);
}

.brand-dot {
  width: 14rpx;
  height: 14rpx;
  border-radius: 9999rpx;
  background: #8b5cf6;
  animation: pulse 1s ease-in-out infinite;
}

.brand-text {
  font-size: 22rpx;
  color: #7b6f90;
  letter-spacing: 1rpx;
}

@keyframes birdFloat {
  0%,
  100% {
    transform: translateY(0) scale(0.99);
  }

  50% {
    transform: translateY(-10rpx) scale(1.01);
  }
}

@keyframes pulse {
  0%,
  100% {
    opacity: 0.45;
    transform: scale(0.9);
  }

  50% {
    opacity: 1;
    transform: scale(1.08);
  }
}
</style>
