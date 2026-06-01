<template>
  <view class="page">
    <view class="card" v-if="complaint">
      <text class="title">投诉详情</text>
      <text class="status">状态：{{ complaint.status }}</text>
      <text class="line">投诉类型：{{ complaint.complaint_type }}</text>
      <text class="line">投诉说明：{{ complaint.reason }}</text>
      <text class="line">证据数量：{{ (complaint.evidence_urls || []).length }}</text>
      <text class="line" v-if="respondentCountdown">被投诉方回应剩余：{{ respondentCountdown }}</text>
      <text class="line" v-if="reviewCountdown">审核剩余：{{ reviewCountdown }}</text>
      <text class="line" v-if="complaint.admin_reply">处理回复：{{ complaint.admin_reply }}</text>

      <view v-if="canRespond" class="respond-box">
        <textarea v-model="respondText" class="textarea" placeholder="请输入你的回应（至少5字）" />
        <textarea v-model="respondEvidenceText" class="textarea" placeholder="补充证据链接（每行一个，可选）" />
        <button class="btn" :disabled="submitting" @click="submitRespond">提交回应</button>
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed, ref } from 'vue';
import { onLoad, onShow, onUnload } from '@dcloudio/uni-app';
import { getOrderComplaintDetail, respondOrderComplaint } from '@/api/transactions';
import { useSessionStore } from '@/store/session';

const session = useSessionStore();
const complaintId = ref(0);
const complaint = ref(null);
const submitting = ref(false);
const respondText = ref('');
const respondEvidenceText = ref('');
const nowTs = ref(Date.now());
let timer = null;

const canRespond = computed(() => {
  if (!complaint.value) return false;
  return complaint.value.status === 'waiting_respondent' && complaint.value.target_user === session.state.me?.id;
});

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
