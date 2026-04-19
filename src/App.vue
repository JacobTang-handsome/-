<script>
import { useSessionStore } from './store/session';

export default {
  onLaunch() {
    const session = useSessionStore();
    session.initSession().catch((error) => {
      console.error('Session init failed', error);
    });
    console.log('App Launch');
  },
  onShow() {
    console.log('App Show');
  },
  onHide() {
    console.log('App Hide');
  },
};
</script>

<style>
@import "tailwindcss/base";
@import "tailwindcss/components";
@import "tailwindcss/utilities";

:root {
  --feedback-press-scale: 0.985;
  --feedback-press-opacity: 0.92;
  --feedback-shadow-rest: 0 12rpx 30rpx rgba(91, 33, 182, 0.08);
  --feedback-shadow-active: 0 8rpx 18rpx rgba(91, 33, 182, 0.14);
  --feedback-shadow-pending: 0 10rpx 22rpx rgba(91, 33, 182, 0.1);
  --feedback-disabled-opacity: 0.55;
  --feedback-duration-fast: 160ms;
  --feedback-timing: ease;
}

page {
  background-color: #f1f5f9;
  color: #0f172a;
}

button {
  margin: 0;
  padding: 0;
  line-height: inherit;
  font-size: inherit;
  background-color: transparent;
  border-radius: 0;
}

button::after {
  border: none !important;
}

.safe-bottom {
  padding-bottom: calc(24rpx + env(safe-area-inset-bottom));
}

.is-pressable,
.feedback-card,
.feedback-button {
  transition:
    transform var(--feedback-duration-fast) var(--feedback-timing),
    box-shadow var(--feedback-duration-fast) var(--feedback-timing),
    opacity var(--feedback-duration-fast) var(--feedback-timing),
    filter var(--feedback-duration-fast) var(--feedback-timing),
    background-color var(--feedback-duration-fast) var(--feedback-timing);
  transform-origin: center;
}

.feedback-card {
  box-shadow: var(--feedback-shadow-rest);
}

.is-pressable:active,
.feedback-card:active,
.feedback-button:active,
.is-pressable.is-active,
.feedback-card.is-active,
.feedback-button.is-active {
  transform: scale(var(--feedback-press-scale));
  opacity: var(--feedback-press-opacity);
  box-shadow: var(--feedback-shadow-active);
}

.is-pending,
.feedback-card.is-pending,
.feedback-button.is-pending {
  opacity: 0.88;
  box-shadow: var(--feedback-shadow-pending);
}

.is-disabled,
.feedback-card.is-disabled,
.feedback-button.is-disabled,
button[disabled] {
  opacity: var(--feedback-disabled-opacity);
  pointer-events: none;
  filter: saturate(0.85);
}

.feedback-skeleton {
  position: relative;
  overflow: hidden;
  background: linear-gradient(90deg, #f5f3ff 25%, #ede9fe 37%, #f5f3ff 63%);
  background-size: 400% 100%;
  animation: feedbackShimmer 1.35s ease infinite;
}

.feedback-skeleton-block {
  border-radius: 18rpx;
  background: rgba(255, 255, 255, 0.86);
}

@keyframes feedbackShimmer {
  0% {
    background-position: 100% 0;
  }

  100% {
    background-position: 0 0;
  }
}

@media (hover: hover) {
  .is-pressable:hover,
  .feedback-card:hover,
  .feedback-button:hover {
    cursor: pointer;
    transform: translateY(-2rpx);
    box-shadow: 0 16rpx 36rpx rgba(91, 33, 182, 0.12);
  }
}
</style>
