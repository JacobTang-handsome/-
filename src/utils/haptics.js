const HAPTICS_STORAGE_KEY = "app:haptics-enabled";

let lastTriggerAt = 0;

export function getHapticsEnabled() {
  try {
    const stored = uni.getStorageSync(HAPTICS_STORAGE_KEY);
    return stored === "" || stored === undefined ? true : stored !== false;
  } catch (error) {
    return true;
  }
}

export function setHapticsEnabled(enabled) {
  const nextValue = !!enabled;
  try {
    uni.setStorageSync(HAPTICS_STORAGE_KEY, nextValue);
  } catch (error) {
    // Ignore storage failures and keep runtime behavior best-effort.
  }
  return nextValue;
}

export function triggerHaptic(type = "tap") {
  const normalizedType = ["tap", "success", "warning", "error"].includes(type) ? type : "tap";

  if (!getHapticsEnabled()) return false;

  const now = Date.now();
  const minInterval = normalizedType === "error" ? 320 : 140;
  if (now - lastTriggerAt < minInterval) return false;

  let triggered = false;

  // #ifdef MP-WEIXIN
  if (typeof wx !== "undefined") {
    try {
      if (normalizedType === "error") {
        wx.vibrateLong();
      } else {
        wx.vibrateShort();
      }
      triggered = true;
      lastTriggerAt = now;
    } catch (error) {
      triggered = false;
    }
  }
  // #endif

  return triggered;
}

export { HAPTICS_STORAGE_KEY };
