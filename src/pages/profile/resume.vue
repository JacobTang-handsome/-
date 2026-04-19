<template>
  <view class="resume-page">
    <view v-if="role !== 'teacher'" class="form-card feedback-card">
      <text class="title">老师简历仅对老师身份开放</text>
      <text class="subtitle">当前账号是家长/学生身份，请在基础资料页完善找老师信息。</text>
    </view>

    <template v-else>
      <view class="header">
        <text class="title">我的老师简历</text>
        <text class="subtitle">老师必须完成简历与学历认证后，才能发布老师动态。</text>
      </view>

      <view v-if="loading" class="state-box feedback-card feedback-skeleton">
        <view class="skeleton-line title-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line short feedback-skeleton-block"></view>
      </view>

      <view v-else class="form-card feedback-card" :class="{ 'is-pending': saving || verifying }">
        <view v-if="loadError" class="warn-box">
          <text class="warn-text">{{ loadError }}</text>
        </view>

        <view class="field">
          <text class="label">学历</text>
          <input v-model="form.education" class="input-field" :disabled="saving || verifying" placeholder="例如：本科 / 研究生" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" />
        </view>

        <view class="field">
          <text class="label">学校</text>
          <input v-model="form.school" class="input-field" :disabled="saving || verifying" placeholder="请输入学校名称" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" />
        </view>

        <view class="field">
          <text class="label">专业</text>
          <input v-model="form.major" class="input-field" :disabled="saving || verifying" placeholder="请输入专业名称" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" />
        </view>

        <view class="field">
          <text class="label">毕业年份</text>
          <input v-model="form.graduation_year" type="number" class="input-field" :disabled="saving || verifying" placeholder="例如：2026" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" />
        </view>

        <view class="field">
          <text class="label">擅长学科</text>
          <input v-model="subjectTagsText" class="input-field" :disabled="saving || verifying" placeholder="多个学科请用逗号分隔" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" />
        </view>

        <view class="field">
          <text class="label">主打方向</text>
          <input v-model="form.expected_subject" class="input-field" :disabled="saving || verifying" placeholder="例如：初中数学" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" />
        </view>

        <view class="field">
          <text class="label">教学经验</text>
          <textarea v-model="form.experience" class="textarea-field" :disabled="saving || verifying" placeholder="介绍授课经历和成果" maxlength="500" placeholder-style="color:#94a3b8;" :cursor-spacing="40" :adjust-position="true" />
        </view>

        <view class="field">
          <text class="label">教学案例</text>
          <textarea v-model="form.teaching_cases" class="textarea-field" :disabled="saving || verifying" placeholder="补充典型案例" maxlength="500" placeholder-style="color:#94a3b8;" :cursor-spacing="40" :adjust-position="true" />
        </view>

        <view class="field">
          <text class="label">自我介绍</text>
          <textarea v-model="form.intro" class="textarea-field" :disabled="saving || verifying" placeholder="介绍教学风格和优势" maxlength="500" placeholder-style="color:#94a3b8;" :cursor-spacing="40" :adjust-position="true" />
        </view>

        <view class="field">
          <text class="label">性格特点</text>
          <input v-model="form.personality_traits" class="input-field" :disabled="saving || verifying" placeholder="例如：耐心、细致、善沟通" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" />
        </view>

        <view class="field">
          <text class="label">兴趣爱好</text>
          <input v-model="form.hobbies" class="input-field" :disabled="saving || verifying" placeholder="例如：阅读、音乐、羽毛球" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" />
        </view>

        <view class="field">
          <text class="label">学历证明链接</text>
          <input v-model="form.education_proof_url" class="input-field" :disabled="saving || verifying" placeholder="可选：填写证明文件链接" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" />
        </view>

        <view class="verify-card">
          <text class="verify-title">学历认证：{{ verificationStatusText }}</text>
          <input v-model="verificationCode" class="input-field" :disabled="saving || verifying" placeholder="请输入认证码" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" />
          <button
            class="verify-btn feedback-button"
            :class="{ 'is-pending': verifying, 'is-disabled': verifying || saving }"
            :disabled="verifying || saving"
            @click="triggerVerify"
          >
            {{ verifying ? "提交中..." : "发起认证" }}
          </button>
          <text class="verify-note">{{ form.chsi_verification_note || "尚未发起认证" }}</text>
        </view>

        <button
          class="primary-btn feedback-button"
          :class="{ 'is-pending': saving, 'is-disabled': saving || verifying }"
          :disabled="saving || verifying"
          @click="saveResume"
        >
          {{ saving ? "保存中..." : "保存简历" }}
        </button>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";
import { getMyResume, upsertMyResume, verifyChsi } from "@/api/profiles";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";

const session = useSessionStore();
const role = computed(() => session.state.role);
const loading = ref(true);
const saving = ref(false);
const verifying = ref(false);
const verificationCode = ref("");
const subjectTagsText = ref("");
const loadError = ref("");

const form = ref({
  education: "",
  school: "",
  major: "",
  graduation_year: "",
  expected_subject: "",
  subject_tags: [],
  intro: "",
  experience: "",
  teaching_cases: "",
  personality_traits: "",
  hobbies: "",
  education_proof_url: "",
  chsi_verification_status: "not_submitted",
  chsi_verification_note: "",
});

const verificationStatusText = computed(() => {
  const map = {
    not_submitted: "未提交",
    pending: "审核中",
    verified: "已认证",
    rejected: "未通过",
  };
  return map[form.value.chsi_verification_status] || "未提交";
});

onMounted(async () => {
  if (role.value === "teacher") {
    await loadResume();
  } else {
    loading.value = false;
  }
});

const loadResume = async () => {
  loading.value = true;
  loadError.value = "";
  try {
    const result = await getMyResume();
    const rows = Array.isArray(result) ? result : result.results || [];
    if (rows.length > 0) {
      form.value = { ...form.value, ...rows[0] };
      subjectTagsText.value = Array.isArray(rows[0].subject_tags) ? rows[0].subject_tags.join(", ") : "";
    }
  } catch (error) {
    loadError.value = "无法连接后端，请先启动 Django 服务。";
  } finally {
    loading.value = false;
  }
};

const saveResume = async () => {
  if (saving.value || verifying.value) return;
  triggerHaptic("tap");
  saving.value = true;
  try {
    await upsertMyResume({
      ...form.value,
      graduation_year: form.value.graduation_year ? Number(form.value.graduation_year) : null,
      subject_tags: subjectTagsText.value.split(",").map((item) => item.trim()).filter(Boolean),
    });
    await session.refreshMe(true);
    triggerHaptic("success");
    uni.showToast({ title: "保存成功", icon: "success" });
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: "保存失败", icon: "none" });
  } finally {
    saving.value = false;
  }
};

const triggerVerify = async () => {
  if (!verificationCode.value.trim()) {
    triggerHaptic("error");
    uni.showToast({ title: "请输入认证码", icon: "none" });
    return;
  }
  if (saving.value || verifying.value) return;

  triggerHaptic("tap");
  verifying.value = true;
  try {
    const result = await verifyChsi({ verification_code: verificationCode.value.trim() });
    form.value = { ...form.value, ...result.resume };
    await session.refreshMe(true);
    triggerHaptic("success");
    uni.showToast({ title: result.verified ? "认证通过" : "已提交认证", icon: "success" });
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: "认证失败", icon: "none" });
  } finally {
    verifying.value = false;
  }
};
</script>

<style scoped>
.resume-page { min-height: 100vh; padding: 24rpx; box-sizing: border-box; background: #ffffff; }
.header { margin-bottom: 24rpx; }
.title { display: block; font-size: 36rpx; font-weight: 700; color: #2e1065; }
.subtitle { display: block; margin-top: 10rpx; font-size: 24rpx; color: #6b7280; }
.state-box, .form-card, .warn-box { padding: 28rpx; border-radius: 24rpx; background: #ffffff; }
.state-title { font-size: 30rpx; font-weight: 600; color: #2e1065; }
.warn-box { margin-bottom: 24rpx; }
.warn-text { font-size: 24rpx; line-height: 1.6; color: #9a3412; }
.field { margin-bottom: 24rpx; }
.label { display: block; margin-bottom: 10rpx; font-size: 24rpx; color: #6b21a8; }
.input-field, .textarea-field { display: block; width: 100%; min-height: 88rpx; box-sizing: border-box; padding: 22rpx 24rpx; border: 2rpx solid #e9d5ff; border-radius: 18rpx; background: #faf5ff; font-size: 28rpx; line-height: 40rpx; text-align: left; color: #1f2937; }
.textarea-field { min-height: 200rpx; padding-top: 24rpx; }
.verify-card { padding: 24rpx; border-radius: 18rpx; background: #faf5ff; }
.verify-title { display: block; margin-bottom: 16rpx; font-size: 28rpx; font-weight: 600; color: #5b21b6; }
.verify-note { display: block; margin-top: 12rpx; font-size: 22rpx; line-height: 1.6; color: #6b7280; }
.verify-btn, .primary-btn { display: flex; align-items: center; justify-content: center; width: 100%; margin-top: 18rpx; padding: 22rpx 24rpx; border-radius: 18rpx; font-size: 28rpx; background: #7c3aed; color: #fff; }
.skeleton-line { border-radius: 18rpx; }
.title-line { width: 48%; height: 40rpx; }
.content-line { margin-top: 18rpx; height: 30rpx; }
.content-line.short { width: 70%; }
</style>
