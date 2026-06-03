<template>
  <view v-if="modelValue" class="feedback-mask" @click="close">
    <view class="feedback-modal feedback-card" @click.stop>
      <view class="feedback-modal-head">
        <text class="feedback-modal-title">提交意见反馈</text>
        <text class="feedback-modal-close" @click="close">关闭</text>
      </view>

      <view class="feedback-type-group">
        <button
          v-for="item in feedbackTypes"
          :key="item.value"
          class="feedback-type-btn feedback-button"
          :class="{ 'feedback-type-btn--active': form.feedbackType === item.value }"
          hover-class="none"
          @click="selectFeedbackType(item.value)"
        >
          {{ item.label }}
        </button>
      </view>

      <input
        v-model.trim="form.title"
        :class="['feedback-input', { 'feedback-input--focused': focusedField === 'feedback_title' }]"
        maxlength="50"
        placeholder="反馈标题（选填）"
        placeholder-style="color:#94a3b8;"
        :cursor-spacing="32"
        :adjust-position="true"
        @focus="setFocusedField('feedback_title')"
        @blur="clearFocusedField"
      />

      <input
        v-model.trim="form.contact"
        :class="['feedback-input', { 'feedback-input--focused': focusedField === 'feedback_contact' }]"
        maxlength="50"
        placeholder="联系方式（微信 / 手机号，选填）"
        placeholder-style="color:#94a3b8;"
        :cursor-spacing="32"
        :adjust-position="true"
        @focus="setFocusedField('feedback_contact')"
        @blur="clearFocusedField"
      />

      <textarea
        v-model.trim="form.content"
        :class="['feedback-textarea', { 'feedback-textarea--focused': focusedField === 'feedback_content' }]"
        maxlength="500"
        placeholder="请描述你遇到的问题、异常现象或改进建议"
        placeholder-style="color:#94a3b8;"
        :cursor-spacing="40"
        :adjust-position="true"
        @focus="setFocusedField('feedback_content')"
        @blur="clearFocusedField"
      />

      <view class="feedback-tip">提交后我们会尽快处理，必要时会通过站内流程跟进。</view>

      <button
        class="feedback-submit feedback-button"
        :class="{ 'is-pending': submitting, 'is-disabled': submitting }"
        :disabled="submitting"
        @click="submit"
      >
        {{ submitting ? "提交中..." : "确认提交" }}
      </button>
    </view>
  </view>
</template>

<script setup>
import { reactive, ref, watch } from "vue";

import { createFeedback } from "@/api/transactions";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  sourcePage: {
    type: String,
    default: "home",
  },
});

const emit = defineEmits(["update:modelValue", "submitted"]);

const session = useSessionStore();
const submitting = ref(false);
const focusedField = ref("");
const feedbackTypes = [
  { value: "issue", label: "问题" },
  { value: "error", label: "异常" },
  { value: "suggestion", label: "建议" },
  { value: "complaint", label: "投诉" },
];
const feedbackTypeLabelMap = feedbackTypes.reduce((acc, item) => {
  acc[item.value] = item.label;
  return acc;
}, {});
const form = reactive({
  feedbackType: "issue",
  title: "",
  contact: "",
  content: "",
});

watch(
  () => props.modelValue,
  (value) => {
    if (!value) {
      resetForm();
      focusedField.value = "";
    }
  },
);

function ensureAuthed(message = "请先登录后再提交反馈") {
  if (!session.state.isAuthenticated) {
    uni.showToast({ title: message, icon: "none" });
    return false;
  }
  return true;
}

function selectFeedbackType(value) {
  form.feedbackType = value;
  triggerHaptic("tap");
}

function setFocusedField(field) {
  focusedField.value = field;
}

function clearFocusedField() {
  focusedField.value = "";
}

function close() {
  if (submitting.value) return;
  emit("update:modelValue", false);
}

function resetForm() {
  form.feedbackType = "issue";
  form.title = "";
  form.contact = "";
  form.content = "";
}

function buildPayload() {
  const typeLabel = feedbackTypeLabelMap[form.feedbackType] || "问题";
  const normalizedTitle = form.title.trim();
  return {
    title: normalizedTitle ? `[${typeLabel}] ${normalizedTitle}` : `${typeLabel}反馈`,
    contact: form.contact.trim(),
    content: form.content.trim(),
    source_page: props.sourcePage,
  };
}

async function submit() {
  if (!ensureAuthed()) return;
  if (!form.content || form.content.trim().length < 5) {
    triggerHaptic("error");
    uni.showToast({ title: "反馈内容至少填写 5 个字", icon: "none" });
    return;
  }

  triggerHaptic("tap");
  submitting.value = true;
  try {
    await createFeedback(buildPayload());
    triggerHaptic("success");
    uni.showToast({ title: "反馈已提交，我们会尽快处理", icon: "success" });
    emit("submitted", { sourcePage: props.sourcePage, feedbackType: form.feedbackType });
    emit("update:modelValue", false);
    resetForm();
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: "提交失败，请稍后重试", icon: "none" });
  } finally {
    submitting.value = false;
  }
}
</script>

<style scoped>
.feedback-mask {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  padding: 32rpx 24rpx calc(32rpx + env(safe-area-inset-bottom));
  background: rgba(15, 23, 42, 0.34);
}

.feedback-modal {
  width: 100%;
  padding: 28rpx;
  border-radius: 28rpx;
  background: #ffffff;
}

.feedback-modal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-bottom: 20rpx;
}

.feedback-modal-title {
  font-size: 32rpx;
  font-weight: 700;
  color: #2e1065;
}

.feedback-modal-close {
  font-size: 24rpx;
  color: #8b5cf6;
}

.feedback-type-group {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-bottom: 18rpx;
}

.feedback-type-btn {
  min-width: 120rpx;
  min-height: 60rpx;
  padding: 0 20rpx;
  border-radius: 9999rpx;
  border: 2rpx solid rgba(var(--brand-primary-rgb), 0.16);
  background: #f8f5ff;
  color: #6b7280;
  font-size: 24rpx;
  line-height: 60rpx;
}

.feedback-type-btn::after {
  border: none;
}

.feedback-type-btn--active {
  border-color: #8b5cf6;
  background: rgba(var(--brand-primary-rgb), 0.16);
  color: #6d28d9;
}

.feedback-input,
.feedback-textarea {
  width: 100%;
  box-sizing: border-box;
  border: 2rpx solid #ece7f8;
  border-radius: 18rpx;
  background: #ffffff;
  color: #1f2937;
  font-size: 28rpx;
}

.feedback-input {
  min-height: 88rpx;
  margin-top: 16rpx;
  padding: 22rpx 24rpx;
}

.feedback-textarea {
  min-height: 220rpx;
  margin-top: 16rpx;
  padding: 22rpx 24rpx;
}

.feedback-input--focused,
.feedback-textarea--focused {
  border-color: #8b5cf6;
  background: #fdfbff;
  box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.1);
}

.feedback-tip {
  margin-top: 16rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #6b7280;
}

.feedback-submit {
  margin-top: 24rpx;
  border-radius: 18rpx;
  background: var(--brand-primary-strong);
  color: #ffffff;
  font-size: 28rpx;
  font-weight: 600;
}

.feedback-submit::after {
  border: none;
}
</style>
