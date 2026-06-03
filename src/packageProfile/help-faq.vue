<template>
  <view class="page">
    <view class="hero feedback-card">
      <text class="hero-title">常见问题</text>
      <text class="hero-subtitle">保证金、信息费、退款、联系方式释放相关说明</text>
    </view>

    <view v-for="item in faqItems" :key="item.question" class="faq-card feedback-card">
      <text class="faq-question">{{ item.question }}</text>
      <text class="faq-answer">{{ item.answer }}</text>
    </view>
  </view>
</template>

<script setup>
const faqItems = [
  {
    question: "1. 为什么要支付防欺诈保证金？",
    answer:
      "用于降低虚假联系、跳单和恶意爽约风险。只有按平台流程推进并在规则范围内完成合作，保证金才会按规则退回。",
  },
  {
    question: "2. 信息服务费什么时候支付？",
    answer:
      "在双方确认意向、按顺序完成保证金支付后，由浏览联系方支付信息服务费。支付成功后平台才会释放双方联系方式。",
  },
  {
    question: "3. 双方联系方式什么时候释放？",
    answer:
      "按照当前订单流程，信息服务费支付成功后才会显示联系方式。付款前不要私下交换联系方式，以免影响平台保护。",
  },
  {
    question: "4. 退款多久处理？",
    answer:
      "退款进度以订单状态和微信支付结果为准。无投诉时按流程自动完成；有投诉时会先进入审核处理，再根据结论决定退款或扣除。",
  },
  {
    question: "5. 72 小时保障期是什么意思？",
    answer:
      "联系方式释放后进入 72 小时联系保障期。若期间发生无效联系、完全不回复等问题，可按平台规则提交投诉并保留证据。",
  },
  {
    question: "6. 遇到跳单、留号、骚扰怎么办？",
    answer:
      "请优先保留聊天记录、截图和支付证据，并尽快通过平台反馈或投诉流程提交。平台会结合订单记录、证据材料和规则处理。",
  },
];
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background:
    radial-gradient(circle at top right, rgba(var(--brand-primary-rgb), 0.08), rgba(var(--brand-primary-rgb), 0) 22%),
    linear-gradient(180deg, #faf7ff 0%, #f5f2fb 100%);
}

.hero,
.faq-card {
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
}

.faq-card {
  margin-top: 20rpx;
}

.hero-title,
.faq-question {
  display: block;
  color: #2e1065;
}

.hero-title {
  font-size: 36rpx;
  font-weight: 700;
}

.hero-subtitle,
.faq-answer {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.7;
  color: #6b7280;
}

.faq-question {
  font-size: 29rpx;
  font-weight: 600;
  line-height: 1.5;
}
</style>
