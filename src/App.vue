<script>
import { useSessionStore } from './store/session';
import { ensureCloudContainerReady } from './utils/cloud-container';
import { captureReferralFromLaunchOptions } from './utils/share';

export default {
  async onLaunch(options) {
    captureReferralFromLaunchOptions(options || {});

    try {
      await ensureCloudContainerReady();
    } catch (error) {
      console.error('Cloud container init failed', error);
    }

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
  --brand-primary: #b49dee;
  --brand-primary-rgb: 180, 157, 238;
  --brand-primary-strong: #9d81e0;
  --brand-primary-deep: #7458b2;
  --brand-primary-soft: #ddd0f6;
  --brand-gradient: linear-gradient(135deg, #7458b2 0%, #9d81e0 58%, #b49dee 100%);
  --brand-gradient-soft: linear-gradient(135deg, rgba(180, 157, 238, 0.14) 0%, rgba(221, 208, 246, 0.28) 100%);
  --brand-surface-soft: #faf7ff;
  --brand-surface: #f5efff;
  --brand-surface-strong: #ece3fd;
  --brand-border-soft: rgba(180, 157, 238, 0.18);
  --brand-page-end: #f7f4f0;
  --brand-page-end-soft: #faf8f5;
  --feedback-press-scale: 0.985;
  --feedback-press-opacity: 0.92;
  --feedback-shadow-rest: 0 12rpx 30rpx rgba(126, 105, 171, 0.12);
  --feedback-shadow-active: 0 8rpx 18rpx rgba(126, 105, 171, 0.18);
  --feedback-shadow-pending: 0 10rpx 22rpx rgba(126, 105, 171, 0.16);
  --feedback-disabled-opacity: 0.55;
  --feedback-duration-fast: 160ms;
  --feedback-timing: ease;
}

page {
  background-color: var(--brand-page-end-soft);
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
  background:
    linear-gradient(
      110deg,
      rgba(244, 238, 252, 0.96) 18%,
      rgba(255, 255, 255, 0.98) 34%,
      rgba(232, 223, 248, 0.96) 50%,
      rgba(255, 255, 255, 0.98) 68%,
      rgba(244, 238, 252, 0.96) 82%
    );
  background-size: 240% 100%;
  animation: feedbackShimmer 1.35s ease infinite;
}

.feedback-skeleton-block {
  border-radius: 18rpx;
  background: rgba(220, 207, 245, 0.58);
  box-shadow: inset 0 0 0 1rpx rgba(var(--brand-primary-rgb), 0.08);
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
    box-shadow: 0 16rpx 36rpx rgba(126, 105, 171, 0.16);
  }
}
</style>
