<template>
  <view class="resume-page">
    <view v-if="role !== 'teacher'" class="form-card feedback-card">
      <text class="title">老师简历仅对老师身份开放</text>
      <text class="subtitle">当前账号是家长/学生身份，请在基础资料页完善找老师信息。</text>
    </view>

    <template v-else>
      <view class="header">
        <text class="title">我的老师简历</text>
        <text class="subtitle">老师必须完成简历与学校邮箱认证后，才能发布老师动态。</text>
      </view>

      <view v-if="loading" class="state-box feedback-card feedback-skeleton">
        <view class="skeleton-line title-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line feedback-skeleton-block"></view>
        <view class="skeleton-line content-line short feedback-skeleton-block"></view>
      </view>

      <view v-else class="form-card feedback-card" :class="{ 'is-pending': saving || verifying, 'form-card--editing': focusedField }">
        <view v-if="loadError" class="warn-box">
          <text class="warn-text">{{ loadError }}</text>
        </view>

        <view class="field">
          <text class="label">学历</text>
          <picker
            :range="educationOptions"
            range-key="label"
            :value="educationIndex"
            :disabled="saving || verifying"
            @change="onEducationChange"
          >
            <view class="picker-field">
              <text :class="{ placeholder: !educationLabel }">{{ educationLabel || "请选择学历" }}</text>
              <text class="picker-arrow">›</text>
            </view>
          </picker>
        </view>

        <view class="field">
          <text class="label">学校</text>
          <input v-model="form.school" :class="['input-field', { 'input-field--focused': focusedField === 'school' }]" :disabled="saving || verifying" placeholder="请输入学校名称" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" @focus="setFocusedField('school')" @blur="clearFocusedField" />
        </view>

        <view class="field">
          <text class="label">专业</text>
          <input v-model="form.major" :class="['input-field', { 'input-field--focused': focusedField === 'major' }]" :disabled="saving || verifying" placeholder="请输入专业名称" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" @focus="setFocusedField('major')" @blur="clearFocusedField" />
        </view>

        <view class="field">
          <text class="label">就读年级</text>
          <input v-model="form.current_grade" :class="['input-field', { 'input-field--focused': focusedField === 'current_grade' }]" :disabled="saving || verifying" placeholder="如：大二" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" @focus="setFocusedField('current_grade')" @blur="clearFocusedField" />
        </view>

        <view class="field">
          <text class="label">擅长学科</text>
          <input v-model="subjectTagsText" :class="['input-field', { 'input-field--focused': focusedField === 'subject_tags' }]" :disabled="saving || verifying" placeholder="多个学科请用逗号分隔" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" @focus="setFocusedField('subject_tags')" @blur="clearFocusedField" />
        </view>

        <view class="field">
          <text class="label">教学经验</text>
          <textarea v-model="form.experience" :class="['textarea-field', { 'textarea-field--focused': focusedField === 'experience' }]" :disabled="saving || verifying" placeholder="介绍授课经历和成果" maxlength="500" placeholder-style="color:#94a3b8;" :cursor-spacing="40" :adjust-position="true" @focus="setFocusedField('experience')" @blur="clearFocusedField" />
        </view>

        <view class="field">
          <text class="label">自我介绍</text>
          <textarea v-model="form.intro" :class="['textarea-field', { 'textarea-field--focused': focusedField === 'intro' }]" :disabled="saving || verifying" placeholder="介绍教学风格和优势" maxlength="500" placeholder-style="color:#94a3b8;" :cursor-spacing="40" :adjust-position="true" @focus="setFocusedField('intro')" @blur="clearFocusedField" />
        </view>

        <view class="field">
          <text class="label">性格特点</text>
          <input v-model="form.personality_traits" :class="['input-field', { 'input-field--focused': focusedField === 'personality_traits' }]" :disabled="saving || verifying" placeholder="例如：耐心、细致、善沟通" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" @focus="setFocusedField('personality_traits')" @blur="clearFocusedField" />
        </view>

        <view class="field">
          <text class="label">兴趣爱好</text>
          <input v-model="form.hobbies" :class="['input-field', { 'input-field--focused': focusedField === 'hobbies' }]" :disabled="saving || verifying" placeholder="例如：阅读、音乐、羽毛球" placeholder-style="color:#94a3b8;" :cursor-spacing="32" :adjust-position="true" @focus="setFocusedField('hobbies')" @blur="clearFocusedField" />
        </view>

        <view class="verify-card">
          <text class="verify-title">学校邮箱认证：{{ verificationStatusText }}</text>
          <button class="upload-material-btn feedback-button" :disabled="saving || verifying" @click="openStudentEmailVerification">
            前往邮箱认证
          </button>
          <text class="verify-note">请使用学校邮箱完成认证。</text>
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
import {
  getMyResume,
  upsertMyResume,
} from "@/api/profiles";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";

const session = useSessionStore();
const role = computed(() => session.state.role);
const loading = ref(true);
const saving = ref(false);
const verifying = ref(false);
const subjectTagsText = ref("");
const loadError = ref("");
const focusedField = ref("");

const educationOptions = [
  { value: "undergraduate_student", label: "本科生" },
  { value: "bachelor", label: "本科" },
  { value: "master_student", label: "硕士生" },
  { value: "master", label: "硕士" },
  { value: "phd_student", label: "博士生" },
  { value: "phd", label: "博士" },
];

const form = ref({
  education: "",
  school: "",
  major: "",
  current_grade: "",
  subject_tags: [],
  intro: "",
  experience: "",
  personality_traits: "",
  hobbies: "",
  education_verification_method: "school_email",
});

const educationIndex = computed(() => {
  const index = educationOptions.findIndex((item) => item.value === form.value.education);
  return index >= 0 ? index : 0;
});

const educationLabel = computed(() => (
  educationOptions.find((item) => item.value === form.value.education)?.label || ""
));

const verificationStatusText = computed(() => {
  const verification = session.state.me?.student_verification || {};
  return verification.is_verified ? "已认证" : "未认证";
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
    if (result) {
      form.value = {
        ...form.value,
        ...result,
        education_verification_method: "school_email",
      };
      subjectTagsText.value = Array.isArray(result.subject_tags) ? result.subject_tags.join(", ") : "";
    }
  } catch (error) {
    loadError.value = "无法连接后端，请先启动 Django 服务。";
  } finally {
    loading.value = false;
  }
};

const onEducationChange = (event) => {
  const index = Number(event.detail.value);
  form.value.education = educationOptions[index]?.value || "";
};

const openStudentEmailVerification = () => {
  triggerHaptic("tap");
  uni.navigateTo({ url: "/packageProfile/student-verification" });
};

const setFocusedField = (field) => {
  focusedField.value = field;
};

const clearFocusedField = () => {
  focusedField.value = "";
};

const saveResume = async () => {
  if (saving.value || verifying.value) return;
  triggerHaptic("tap");
  saving.value = true;
  try {
    const payload = {
      education: form.value.education,
      school: form.value.school,
      major: form.value.major,
      current_grade: form.value.current_grade,
      intro: form.value.intro,
      experience: form.value.experience,
      teaching_years: form.value.teaching_years,
      personality_traits: form.value.personality_traits,
      hobbies: form.value.hobbies,
      education_verification_method: "school_email",
    };
    const result = await upsertMyResume({
      ...payload,
      subject_tags: subjectTagsText.value.split(",").map((item) => item.trim()).filter(Boolean),
    });
    if (result?.moderation_status === "pending_review") {
      triggerHaptic("success");
      uni.showToast({ title: "已提交审核", icon: "none" });
      return;
    }
    try {
      await session.refreshMe(true);
    } catch (error) {
      console.warn("[resume] refresh me after save failed", error);
    }
    triggerHaptic("success");
    uni.showToast({ title: "保存成功", icon: "success" });
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error?.message || "保存失败", icon: "none" });
  } finally {
    saving.value = false;
  }
};

</script>

<style scoped>
.resume-page { min-height: 100vh; padding: 24rpx; box-sizing: border-box; background: #ffffff; }
.header { margin-bottom: 24rpx; }
.title { display: block; font-size: 36rpx; font-weight: 700; color: #2e1065; }
.subtitle { display: block; margin-top: 10rpx; font-size: 24rpx; color: #6b7280; }
.state-box, .form-card, .warn-box { padding: 28rpx; border-radius: 24rpx; background: #ffffff; }
.form-card--editing { border-left: 6rpx solid var(--brand-primary-strong); box-shadow: inset 0 0 0 1rpx rgba(var(--brand-primary-rgb), 0.14), var(--feedback-shadow-rest); }
.state-title { font-size: 30rpx; font-weight: 600; color: #2e1065; }
.warn-box { margin-bottom: 24rpx; }
.warn-text { font-size: 24rpx; line-height: 1.6; color: #9a3412; }
.field { margin-bottom: 24rpx; }
.label { display: block; margin-bottom: 10rpx; font-size: 24rpx; color: var(--brand-primary-deep); }
.input-field, .textarea-field, .picker-field { display: block; width: 100%; min-height: 88rpx; box-sizing: border-box; padding: 22rpx 24rpx; border: 2rpx solid var(--brand-surface-strong); border-radius: 18rpx; background: #ffffff; font-size: 28rpx; line-height: 40rpx; text-align: left; color: #1f2937; transition: border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease; }
.input-field:focus, .textarea-field:focus, .input-field--focused, .textarea-field--focused { border-color: var(--brand-primary-strong); background: #fdfbff; box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12); }
.picker-field { display: flex; align-items: center; justify-content: space-between; }
.placeholder { color: #94a3b8; }
.picker-arrow { color: rgba(var(--brand-primary-rgb), 0.62); font-size: 36rpx; line-height: 1; }
.textarea-field { min-height: 200rpx; padding-top: 24rpx; }
.verify-card { padding: 24rpx; border-radius: 18rpx; background: var(--brand-surface-soft); }
.verify-title { display: block; margin-bottom: 16rpx; font-size: 28rpx; font-weight: 600; color: var(--brand-primary-deep); }
.verify-note { display: block; margin-top: 12rpx; font-size: 22rpx; line-height: 1.6; color: #6b7280; }
.primary-btn, .upload-material-btn { display: flex; align-items: center; justify-content: center; width: 100%; margin-top: 18rpx; padding: 22rpx 24rpx; border-radius: 18rpx; font-size: 28rpx; background: var(--brand-primary-strong); color: #fff; }
.upload-material-btn { background: #ffffff; color: var(--brand-primary-deep); border: 2rpx solid var(--brand-surface-strong); }
.skeleton-line { border-radius: 18rpx; }
.title-line { width: 48%; height: 40rpx; }
.content-line { margin-top: 18rpx; height: 30rpx; }
.content-line.short { width: 70%; }
</style>
