<template>
  <view class="splash-page" :class="{ 'is-leaving': isLeaving }">
    <view class="glow glow-top"></view>
    <view class="glow glow-bottom"></view>

    <view class="content" :class="{ 'is-leaving': isLeaving }">
      <image class="hero-image" :src="birdSrc" mode="aspectFit" @load="handleBirdLoad" @error="handleBirdError" />

      <text class="title">{{ titleText }}</text>
      <text class="subtitle">{{ subtitleText }}</text>

      <view class="status-pill">
        <view class="status-dot"></view>
        <text class="status-text">{{ statusText }}</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from "vue";
import { onLoad, onUnload } from "@dcloudio/uni-app";

import { splashBirdSrc, teacherRoleBirdSrc } from "@/constants/static-images";
import { useSessionStore } from "@/store/session";
import { debugImageUrl } from "@/utils/image-url";
import {
  clearOnboardingState,
  markExtendedOnboardingSeen,
  resolveOnboardingStep,
  saveOnboardingState,
} from "@/utils/onboarding";

const session = useSessionStore();
const isLeaving = ref(false);
const birdSrc = ref(splashBirdSrc);
const titleText = "\u6b22\u8fce\u6765\u5230\u5bb6\u6559\u4fe1\u606f\u5e73\u53f0";
const subtitleText = "\u4f18\u8d28\u8001\u5e08\u4e0e\u5bb6\u957f\u9700\u6c42\uff0c\u9a6c\u4e0a\u5f00\u59cb\u5339\u914d";
const statusText = "\u6b63\u5728\u8fdb\u5165\u9996\u9875";

const MIN_SPLASH_STAY = 1800;
const EXIT_DURATION = 320;
const IMAGE_READY_TIMEOUT = 1200;

const isImageReady = ref(false);
const hasMinStayElapsed = ref(false);
const isSessionReady = ref(false);
let targetUrl = "/pages/index/index";

let revealTimer = null;
let leaveTimer = null;
let imageReadyTimer = null;
let destroyed = false;
let leaveStarted = false;

const enterHome = () => {
  if (destroyed) return;

  const restoreSplash = (error) => {
    console.error("Splash navigation failed", error);
    leaveStarted = false;
    isLeaving.value = false;
  };

  const navigate = targetUrl === "/pages/index/index" ? uni.switchTab : uni.reLaunch;
  navigate({
    url: targetUrl,
    fail: () => {
      uni.reLaunch({
        url: targetUrl,
        fail: restoreSplash,
      });
    },
  });
};

const startLeave = () => {
  if (destroyed || leaveStarted || !hasMinStayElapsed.value || !isImageReady.value || !isSessionReady.value) return;

  leaveStarted = true;
  isLeaving.value = true;
  leaveTimer = setTimeout(() => {
    enterHome();
  }, EXIT_DURATION);
};

const handleBirdLoad = () => {
  debugImageUrl("splash.bird.load", birdSrc.value, birdSrc.value);
  isImageReady.value = true;
  startLeave();
};

const handleBirdError = (event) => {
  debugImageUrl("splash.bird.error", birdSrc.value, birdSrc.value, {
    event,
  });
  if (birdSrc.value !== teacherRoleBirdSrc) {
    birdSrc.value = teacherRoleBirdSrc;
    return;
  }
  isImageReady.value = true;
  startLeave();
};

onLoad(() => {
  session.initSession()
    .then(() => {
      const me = session.state.me;
      const step = session.state.isAuthenticated ? resolveOnboardingStep(me) : "identity";
      if (step) {
        targetUrl = `/pages/onboarding/${step}`;
        saveOnboardingState({ currentStep: step });
        if (step === "teacher-verification" || step === "teacher-profile" || step === "employer-profile") {
          markExtendedOnboardingSeen(me);
        }
      } else {
        targetUrl = "/pages/index/index";
        clearOnboardingState();
      }
    })
    .catch((error) => {
      console.error("Session init failed in splash page", error);
      targetUrl = "/pages/onboarding/identity";
    })
    .finally(() => {
      isSessionReady.value = true;
      startLeave();
    });

  revealTimer = setTimeout(() => {
    hasMinStayElapsed.value = true;
    startLeave();
  }, MIN_SPLASH_STAY);

  imageReadyTimer = setTimeout(() => {
    isImageReady.value = true;
    startLeave();
  }, IMAGE_READY_TIMEOUT);
});

onUnload(() => {
  destroyed = true;
  if (revealTimer) clearTimeout(revealTimer);
  if (leaveTimer) clearTimeout(leaveTimer);
  if (imageReadyTimer) clearTimeout(imageReadyTimer);
  revealTimer = null;
  leaveTimer = null;
  imageReadyTimer = null;
});
</script>

<style scoped>
.splash-page {
  position: relative;
  min-height: 100vh;
  overflow: hidden;
  background:
    radial-gradient(circle at 18% 20%, rgba(215, 192, 255, 0.45), rgba(215, 192, 255, 0) 24%),
    radial-gradient(circle at 82% 78%, rgba(255, 221, 231, 0.4), rgba(255, 221, 231, 0) 24%),
    linear-gradient(180deg, #fffefe 0%, #fdf9ff 54%, #fffefe 100%);
  opacity: 1;
  transition: opacity 320ms ease;
}

.splash-page.is-leaving {
  opacity: 0;
}

.glow {
  position: absolute;
  border-radius: 9999rpx;
  filter: blur(18rpx);
}

.glow-top {
  top: 120rpx;
  left: -80rpx;
  width: 300rpx;
  height: 300rpx;
  background: radial-gradient(circle, rgba(198, 156, 255, 0.34), rgba(198, 156, 255, 0));
}

.glow-bottom {
  right: -90rpx;
  bottom: 180rpx;
  width: 340rpx;
  height: 340rpx;
  background: radial-gradient(circle, rgba(243, 205, 255, 0.34), rgba(243, 205, 255, 0));
}

.content {
  position: relative;
  z-index: 2;
  min-height: 100vh;
  padding: 88rpx 40rpx 112rpx;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  transition: opacity 320ms ease, transform 320ms ease;
}

.content.is-leaving {
  opacity: 0;
  transform: scale(1.03);
}

.hero-image {
  width: 620rpx;
  height: 620rpx;
  display: block;
  animation: birdFloat 1.8s ease-in-out infinite;
}

.title {
  margin-top: 24rpx;
  font-size: 42rpx;
  font-weight: 700;
  color: #5d3a97;
  text-align: center;
}

.subtitle {
  margin-top: 16rpx;
  font-size: 26rpx;
  line-height: 1.7;
  color: #8b7a9d;
  text-align: center;
}

.status-pill {
  margin-top: 34rpx;
  padding: 16rpx 24rpx;
  border-radius: 9999rpx;
  display: flex;
  align-items: center;
  gap: 12rpx;
  background: rgba(255, 255, 255, 0.86);
  box-shadow: 0 16rpx 36rpx rgba(126, 87, 194, 0.08);
}

.status-dot {
  width: 14rpx;
  height: 14rpx;
  border-radius: 9999rpx;
  background: var(--brand-primary-strong);
  animation: pulse 1s ease-in-out infinite;
}

.status-text {
  font-size: 22rpx;
  color: #7b6f90;
}

@keyframes birdFloat {
  0%,
  100% {
    transform: translateY(0) scale(0.995);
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
