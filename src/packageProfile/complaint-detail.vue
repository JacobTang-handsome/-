<template>
  <view class="page">
    <view class="card" v-if="complaint">
      <text class="title">投诉详情</text>
      <text class="status">状态：{{ complaintStatusText }}</text>
      <text class="line">投诉类型：{{ complaintTypeText }}</text>
      <text class="line">投诉说明：{{ complaint.reason }}</text>
      <text class="line">证据数量：{{ (complaint.evidence_urls || []).length }}</text>
      <text class="line" v-if="respondentCountdown">被投诉方回应剩余：{{ respondentCountdown }}</text>
      <text class="line" v-if="reviewCountdown">审核剩余：{{ reviewCountdown }}</text>
      <text class="line" v-if="complaint.resolution">处理结论：{{ resolutionText }}</text>
      <text class="line" v-if="complaint.admin_reply">处理回复：{{ complaint.admin_reply }}</text>
      <text class="line" v-if="complaint.appeal_status && complaint.appeal_status !== 'none'">申诉状态：{{ appealStatusText }}</text>
      <text class="line" v-if="complaint.appeal_reason">申诉说明：{{ complaint.appeal_reason }}</text>
      <text class="line" v-if="complaint.appeal_admin_reply">申诉回复：{{ complaint.appeal_admin_reply }}</text>

      <view v-if="canRespond" class="respond-box">
        <textarea v-model="respondText" class="textarea" placeholder="请输入你的回应（至少5字）" />
        <textarea v-model="respondEvidenceText" class="textarea" placeholder="补充证据链接（每行一个，可选）" />
        <button class="btn" :disabled="submitting" @click="submitRespond">提交回应</button>
      </view>

      <view v-if="canAppeal" class="respond-box">
        <textarea v-model="appealReasonText" class="textarea" placeholder="请输入申诉说明（至少5字）" />
        <textarea v-model="appealEvidenceText" class="textarea" placeholder="新增证据链接（每行一个，至少1条）" />
        <button class="btn" :disabled="submittingAppeal" @click="submitAppeal">提交申诉</button>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, ref } from 'vue';
import { onLoad, onShow, onUnload } from '@dcloudio/uni-app';
import { getOrderComplaintDetail, respondOrderComplaint, submitOrderComplaintAppeal } from '@/api/transactions';
import { useSessionStore } from '@/store/session';

const session = useSessionStore();
const complaintId = ref(0);
const complaint = ref(null);
const submitting = ref(false);
const submittingAppeal = ref(false);
const respondText = ref('');
const respondEvidenceText = ref('');
const appealReasonText = ref('');
const appealEvidenceText = ref('');
const nowTs = ref(Date.now());
let timer = null;

const STATUS_TEXT_MAP = {
  opened: '已创建',
  waiting_respondent: '待被投诉方回应',
  under_review: '审核中',
  resolved_valid: '投诉成立',
  resolved_invalid: '投诉不成立',
  resolved_both_fault: '双方均违规',
  resolved_unable_to_determine: '无法认定',
};
const RESOLUTION_TEXT_MAP = {
  valid: '投诉成立',
  invalid: '投诉不成立',
  both_fault: '双方均违规',
  unable_to_determine: '无法认定',
  invalid_by_appeal: '申诉改判为不成立',
};
const APPEAL_STATUS_TEXT_MAP = {
  none: '无申诉',
  pending: '申诉待复核',
  resolved_upheld: '申诉驳回',
  resolved_reversed: '申诉改判',
};

const canRespond = computed(() => {
  if (!complaint.value) return false;
  return complaint.value.status === 'waiting_respondent' && complaint.value.target_user === session.state.me?.id;
});
const canAppeal = computed(() => {
  if (!complaint.value) return false;
  const meId = session.state.me?.id;
  const isParticipant = [complaint.value.submitter, complaint.value.target_user].includes(meId);
  const resolvedStatuses = ['resolved_valid', 'resolved_invalid', 'resolved_both_fault', 'resolved_unable_to_determine'];
  return isParticipant
    && resolvedStatuses.includes(complaint.value.status)
    && complaint.value.appeal_count < 1
    && complaint.value.appeal_status !== 'pending';
});
const complaintStatusText = computed(() => STATUS_TEXT_MAP[complaint.value?.status] || complaint.value?.status || '');
const complaintTypeText = computed(() => {
  const options = complaint.value?.complaint_type_options || [];
  const matched = options.find((item) => item.value === complaint.value?.complaint_type);
  return matched?.label || complaint.value?.complaint_type || '';
});
const resolutionText = computed(() => RESOLUTION_TEXT_MAP[complaint.value?.resolution] || complaint.value?.resolution || '');
const appealStatusText = computed(() => APPEAL_STATUS_TEXT_MAP[complaint.value?.appeal_status] || complaint.value?.appeal_status || '');

const respondentCountdown = computed(() => remainText(complaint.value?.respondent_deadline_at));
const reviewCountdown = computed(() => remainText(complaint.value?.review_deadline_at));

onLoad((query) => {
  complaintId.value = Number(query?.complaintId || 0);
});

onShow(async () => {
  startTimer();
  await loadDetail();
});

onUnload(() => stopTimer());

function startTimer() {
  stopTimer();
  nowTs.value = Date.now();
  timer = setInterval(() => (nowTs.value = Date.now()), 1000);
}
function stopTimer() {
  if (timer) clearInterval(timer);
  timer = null;
}

function remainText(at) {
  if (!at) return '';
  const ts = new Date(at).getTime();
  if (!Number.isFinite(ts)) return '';
  const diff = ts - nowTs.value;
  if (diff <= 0) return '00:00:00';
  const s = Math.floor(diff / 1000);
  const h = String(Math.floor(s / 3600)).padStart(2, '0');
  const m = String(Math.floor((s % 3600) / 60)).padStart(2, '0');
  const sec = String(s % 60).padStart(2, '0');
  return `${h}:${m}:${sec}`;
}

async function loadDetail() {
  if (!complaintId.value) return;
  complaint.value = await getOrderComplaintDetail(complaintId.value);
}

function parseEvidenceLines(text) {
  return text.split('\n').map((s) => s.trim()).filter(Boolean);
}

async function submitRespond() {
  if (respondText.value.trim().length < 5) {
    uni.showToast({ title: '回应内容太短', icon: 'none' });
    return;
  }
  submitting.value = true;
  try {
    await respondOrderComplaint(complaintId.value, {
      respondent_reply: respondText.value.trim(),
      evidence_urls: parseEvidenceLines(respondEvidenceText.value),
    });
    uni.showToast({ title: '回应已提交', icon: 'success' });
    await loadDetail();
  } catch (err) {
    uni.showToast({ title: err.message || '提交失败', icon: 'none' });
  } finally {
    submitting.value = false;
  }
}

async function submitAppeal() {
  if (appealReasonText.value.trim().length < 5) {
    uni.showToast({ title: '申诉说明太短', icon: 'none' });
    return;
  }
  const evidence = parseEvidenceLines(appealEvidenceText.value);
  if (evidence.length < 1) {
    uni.showToast({ title: '请至少填写1条新增证据', icon: 'none' });
    return;
  }
  submittingAppeal.value = true;
  try {
    await submitOrderComplaintAppeal(complaintId.value, {
      appeal_reason: appealReasonText.value.trim(),
      appeal_evidence_urls: evidence,
    });
    uni.showToast({ title: '申诉已提交', icon: 'success' });
    appealReasonText.value = '';
    appealEvidenceText.value = '';
    await loadDetail();
  } catch (err) {
    uni.showToast({ title: err.message || '提交失败', icon: 'none' });
  } finally {
    submittingAppeal.value = false;
  }
}
</script>

<style scoped>
.page { min-height: 100vh; background: #f8fafc; padding: 24rpx; }
.card { background: #fff; border-radius: 18rpx; padding: 24rpx; }
.title { display:block; font-size: 32rpx; font-weight: 700; }
.status,.line { display:block; margin-top: 10rpx; color: #374151; font-size: 24rpx; }
.respond-box { margin-top: 18rpx; }
.textarea { width: 100%; min-height: 160rpx; margin-top: 12rpx; padding: 16rpx; border: 1px solid #e5e7eb; border-radius: 12rpx; box-sizing: border-box; }
.btn { margin-top: 16rpx; background: #1d4ed8; color:#fff; border-radius: 12rpx; }
</style>
