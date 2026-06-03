<template>
  <view class="page">
    <view class="card">
      <text class="title">提交投诉</text>
      <text class="hint">请选择投诉原因并填写说明。前8类需至少1条证据链接。</text>

      <picker :range="reasonLabels" @change="onReasonChange">
        <view class="input">{{ selectedReasonLabel }}</view>
      </picker>

      <textarea v-model="reason" class="textarea" placeholder="请描述投诉经过（至少5个字）" maxlength="2000" />

      <textarea v-model="evidenceText" class="textarea" placeholder="证据链接，每行一个（可留空，仅第9类可无证据）" />

      <button class="btn" :disabled="submitting" @click="submitComplaint">
        {{ submitting ? '提交中...' : '提交投诉并冻结资金' }}
      </button>
    </view>
  </view>
</template>

<script setup>
import { computed, ref } from 'vue';
import { onLoad } from '@dcloudio/uni-app';
import { createOrderComplaint, listMatchOrders } from '@/api/transactions';

const orderId = ref(null);
const order = ref(null);
const submitting = ref(false);
const reason = ref('');
const evidenceText = ref('');
const selectedReason = ref('contact_invalid');

const reasons = [
  { value: 'contact_invalid', label: '联系方式无效' },
  { value: 'not_same_person', label: '非本人联系' },
  { value: 'no_response_72h', label: '72小时内完全不回复' },
  { value: 'identity_fake', label: '身份明显不符/虚假' },
  { value: 'demand_fake', label: '需求或服务信息严重不实' },
  { value: 'off_platform_transfer', label: '诱导私下转账' },
  { value: 'harass_threat', label: '骚扰威胁' },
  { value: 'contact_exchanged_before_pay', label: '付款前交换联系方式' },
  { value: 'other_serious', label: '其他严重违规' },
];

const reasonLabels = computed(() => reasons.map((item) => item.label));
const selectedReasonLabel = computed(() => reasons.find((item) => item.value === selectedReason.value)?.label || '请选择原因');

onLoad(async (query) => {
  orderId.value = Number(query?.orderId || 0);
  if (!orderId.value) return;
  const rows = await listMatchOrders();
  const list = Array.isArray(rows) ? rows : rows?.results || [];
  order.value = list.find((item) => item.id === orderId.value) || null;
});

function onReasonChange(event) {
  const idx = Number(event?.detail?.value || 0);
  selectedReason.value = reasons[idx]?.value || reasons[0].value;
}

function evidenceList() {
  return evidenceText.value
    .split('\n')
    .map((s) => s.trim())
    .filter(Boolean);
}

async function submitComplaint() {
  if (!orderId.value || !order.value) {
    uni.showToast({ title: '订单信息无效', icon: 'none' });
    return;
  }
  if (reason.value.trim().length < 5) {
    uni.showToast({ title: '请补充投诉说明', icon: 'none' });
    return;
  }
  const evidence = evidenceList();
  if (selectedReason.value !== 'other_serious' && evidence.length < 1) {
    uni.showToast({ title: '该类型需至少1条证据', icon: 'none' });
    return;
  }

  const targetUser = order.value.viewer_side === 'publisher' ? order.value.candidate_user : order.value.publisher_user;

  submitting.value = true;
  try {
    const result = await createOrderComplaint(orderId.value, {
      target_user: targetUser,
      complaint_type: selectedReason.value,
      reason: reason.value.trim(),
      evidence_urls: evidence,
    });
    const complaintId = result?.id;
    uni.showToast({ title: '投诉已提交', icon: 'success' });
    if (complaintId) {
      setTimeout(() => {
        uni.navigateTo({ url: `/packageProfile/complaint-detail?complaintId=${complaintId}` });
      }, 300);
    }
  } catch (err) {
    uni.showToast({ title: err.message || '提交失败', icon: 'none' });
  } finally {
    submitting.value = false;
  }
}
</script>

<style scoped>
.page { min-height: 100vh; background: #f8fafc; padding: 24rpx; }
.card { background: #fff; border-radius: 18rpx; padding: 24rpx; }
.title { display: block; font-size: 32rpx; font-weight: 700; color: #111827; }
.hint { display: block; margin-top: 8rpx; color: #6b7280; font-size: 24rpx; }
.input { margin-top: 16rpx; padding: 20rpx; border: 1px solid #e5e7eb; border-radius: 12rpx; }
.textarea { width: 100%; min-height: 180rpx; margin-top: 16rpx; padding: 16rpx; border: 1px solid #e5e7eb; border-radius: 12rpx; box-sizing: border-box; }
.btn { margin-top: 20rpx; background: #1d4ed8; color: #fff; border-radius: 12rpx; }
</style>
