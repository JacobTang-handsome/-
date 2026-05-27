<template>
  <view class="loading-screen">
    <view class="mist mist-left"></view>
    <view class="mist mist-right"></view>

    <view class="stage">
      <view class="bird-wrap">
        <image
          class="bird-image"
          :src="birdImageUrl"
          mode="aspectFit"
          @load="handleBirdLoad"
          @error="handleBirdError"
        />
      </view>
    </view>

    <view class="loading-copy">
      <text
        v-for="(char, index) in loadingChars"
        :key="`${char}-${index}`"
        class="loading-char"
        :style="{ animationDelay: `${index * 0.12}s` }"
      >
        {{ char === " " ? "\u00A0" : char }}
      </text>
    </view>

    <text v-if="subtitle" class="loading-subtitle">{{ subtitle }}</text>
  </view>
</template>

<script setup>
import { computed, ref } from "vue";

import { loadingBirdSingingSrc, teacherRoleBirdSrc } from "@/constants/static-images";
import { debugImageUrl } from "@/utils/image-url";

const props = defineProps({
  message: {
    type: String,
    default: "加载中...",
  },
  subtitle: {
    type: String,
    default: "请稍等一下",
  },
});

const birdImageUrl = ref(loadingBirdSingingSrc);
const loadingChars = computed(() => (props.message || "加载中...").split(""));

const handleBirdLoad = () => {
  debugImageUrl("app-loading.bird.load", birdImageUrl.value, birdImageUrl.value);
};

const handleBirdError = (event) => {
  debugImageUrl("app-loading.bird.error", birdImageUrl.value, birdImageUrl.value, {
    event,
  });
  birdImageUrl.value = teacherRoleBirdSrc;
};
</script>

<style scoped>
.loading-screen {
  position: relative;
  height: 100vh;
  min-height: 100vh;
  box-sizing: border-box;
  padding: 120rpx 36rpx 88rpx;
  overflow: hidden;
  background:
    radial-gradient(circle at top, rgba(255, 247, 236, 0.98), rgba(255, 251, 246, 0.97) 42%, #fffdf9 74%, #fffefc 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.mist {
  position: absolute;
  border-radius: 9999rpx;
  filter: blur(14rpx);
  opacity: 0.68;
}

.mist-left {
  top: 150rpx;
  left: -110rpx;
  width: 300rpx;
  height: 300rpx;
  background: radial-gradient(circle, rgba(255, 215, 188, 0.72), rgba(255, 215, 188, 0));
}

.mist-right {
  right: -120rpx;
  bottom: 180rpx;
  width: 340rpx;
  height: 340rpx;
  background: radial-gradient(circle, rgba(204, 187, 255, 0.48), rgba(204, 187, 255, 0));
}

.stage {
  position: relative;
  width: 420rpx;
  height: 420rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}

.bird-wrap {
  position: relative;
  z-index: 2;
  width: 360rpx;
  height: 360rpx;
  border-radius: 9999rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.84);
  box-shadow:
    0 24rpx 48rpx rgba(134, 103, 191, 0.12),
    inset 0 0 0 2rpx rgba(255, 255, 255, 0.66);
  animation: birdFloat 2.5s ease-in-out infinite;
}

.bird-image {
  width: 332rpx;
  height: 332rpx;
}

.loading-copy {
  position: relative;
  z-index: 2;
  margin-top: 26rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4rpx;
}

.loading-char {
  font-size: 36rpx;
  line-height: 1;
  font-weight: 700;
  color: #715d58;
  letter-spacing: 2rpx;
  animation: charBounce 1.18s ease-in-out infinite;
}

.loading-subtitle {
  position: relative;
  z-index: 2;
  margin-top: 16rpx;
  font-size: 24rpx;
  color: #aa9188;
  letter-spacing: 2rpx;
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

@keyframes charBounce {
  0%,
  100% {
    transform: translateY(0);
    opacity: 0.7;
  }

  45% {
    transform: translateY(-9rpx);
    opacity: 1;
  }

  70% {
    transform: translateY(2rpx);
    opacity: 0.88;
  }
}
</style>
