<script>
import { useSessionStore } from './store/session';
import { ensureCloudContainerReady } from './utils/cloud-container';
import { captureReferralFromLaunchOptions } from './utils/share';

export default {
  async onLaunch(options) {
    console.log('App onLaunch start', options || {});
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

.feedback-card--static input,
.feedback-card--static textarea,
.feedback-card--static .input,
.feedback-card--static .input-field,
.feedback-card--static .textarea-field,
.feedback-card--static .feedback-input,
.feedback-card--static .feedback-textarea {
  transition:
    border-color var(--feedback-duration-fast) var(--feedback-timing),
    box-shadow var(--feedback-duration-fast) var(--feedback-timing),
    background-color var(--feedback-duration-fast) var(--feedback-timing);
}

.feedback-card--static input:focus,
.feedback-card--static textarea:focus,
.feedback-card--static .input--focused,
.feedback-card--static .input-field--focused,
.feedback-card--static .textarea-field--focused,
.feedback-card--static .feedback-input--focused,
.feedback-card--static .feedback-textarea--focused {
  border-color: var(--brand-primary-strong);
  background: #fdfbff;
  box-shadow:
    inset 0 0 0 1rpx rgba(var(--brand-primary-rgb), 0.18),
    0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12);
}

.is-pressable:active,
.feedback-card:not(.feedback-card--static):active,
.feedback-button:active,
.is-pressable.is-active,
.feedback-card:not(.feedback-card--static).is-active,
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
  background: rgba(255, 255, 255, 0.96) !important;
  border: 1rpx solid rgba(var(--brand-primary-rgb), 0.14) !important;
  box-shadow: none !important;
  animation: feedbackPulse 1.2s ease-in-out infinite;
}

.feedback-skeleton-block {
  border-radius: 18rpx;
  background: transparent !important;
  border: 1rpx solid rgba(var(--brand-primary-rgb), 0.22) !important;
  box-shadow: none !important;
}

@keyframes feedbackPulse {
  0% {
    opacity: 0.92;
  }

  100% {
    opacity: 0.72;
  }
}

@media (hover: hover) {
  .is-pressable:hover,
  .feedback-card:not(.feedback-card--static):hover,
  .feedback-button:hover {
    cursor: pointer;
    transform: translateY(-2rpx);
    box-shadow: 0 16rpx 36rpx rgba(126, 105, 171, 0.16);
  }
}
</style>
