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

        <view class="verify-card">
          <text class="verify-title">学历认证：{{ verificationStatusText }}</text>
          <picker
            :range="verificationMethodOptions"
            range-key="label"
            :value="verificationMethodIndex"
            :disabled="saving || verifying"
            @change="onVerificationMethodChange"
          >
            <view class="picker-field verify-picker">
              <text>{{ verificationMethodLabel }}</text>
              <text class="picker-arrow">›</text>
            </view>
          </picker>

          <template v-if="form.education_verification_method === 'cuhksz_api'">
            <input
              v-model="form.cuhksz_identifier"
              class="input-field verify-input"
              :disabled="saving || verifying"
              placeholder="请输入港中深认证标识/学号"
              placeholder-style="color:#94a3b8;"
              :cursor-spacing="32"
              :adjust-position="true"
            />
          </template>

          <template v-else>
            <view class="material-input-row">
              <input
                v-model="materialUrlDraft"
                class="input-field material-input"
                :disabled="saving || verifying"
                :placeholder="materialPlaceholder"
                placeholder-style="color:#94a3b8;"
                :cursor-spacing="32"
                :adjust-position="true"
              />
              <button class="add-material-btn feedback-button" :disabled="saving || verifying" @click="addMaterialUrl">添加</button>
            </view>
            <button
              class="upload-material-btn feedback-button"
              :class="{ 'is-pending': uploadingMaterial, 'is-disabled': saving || verifying || uploadingMaterial }"
              :disabled="saving || verifying || uploadingMaterial"
              @click="chooseAndUploadMaterial"
            >
              {{ uploadingMaterial ? "上传中..." : "从相册上传认证图片" }}
            </button>
            <view v-if="form.education_verification_materials.length" class="material-list">
              <view
                v-for="(item, index) in form.education_verification_materials"
                :key="`${item}-${index}`"
                class="material-item"
              >
                <text class="material-text">{{ item }}</text>
                <button class="remove-material-btn feedback-button" :disabled="saving || verifying" @click="removeMaterialUrl(index)">删除</button>
              </view>
            </view>
          </template>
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
import {
  getMyResume,
  uploadEducationVerificationMaterial,
  upsertMyResume,
  verifyChsi,
} from "@/api/profiles";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";

const session = useSessionStore();
const role = computed(() => session.state.role);
const loading = ref(true);
const saving = ref(false);
const verifying = ref(false);
const uploadingMaterial = ref(false);
const materialUrlDraft = ref("");
const subjectTagsText = ref("");
const loadError = ref("");

const educationOptions = [
  { value: "undergraduate_student", label: "本科生" },
  { value: "bachelor", label: "本科" },
  { value: "master_student", label: "硕士生" },
  { value: "master", label: "硕士" },
  { value: "phd_student", label: "博士生" },
  { value: "phd", label: "博士" },
];

const verificationMethodOptions = [
  { value: "student_card", label: "提交学生证" },
  { value: "chsi_screenshot", label: "提交学信网截图" },
  { value: "cuhksz_api", label: "港中深认证接口" },
];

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
  education_verification_method: "student_card",
  education_verification_materials: [],
  cuhksz_identifier: "",
  chsi_verification_status: "not_submitted",
  chsi_verification_note: "",
});

const educationIndex = computed(() => {
  const index = educationOptions.findIndex((item) => item.value === form.value.education);
  return index >= 0 ? index : 0;
});

const educationLabel = computed(() => (
  educationOptions.find((item) => item.value === form.value.education)?.label || ""
));

const verificationMethodIndex = computed(() => {
  const index = verificationMethodOptions.findIndex((item) => item.value === form.value.education_verification_method);
  return index >= 0 ? index : 0;
});

const verificationMethodLabel = computed(() => (
  verificationMethodOptions.find((item) => item.value === form.value.education_verification_method)?.label || "提交学生证"
));

const materialPlaceholder = computed(() => (
  form.value.education_verification_method === "chsi_screenshot"
    ? "填写学信网截图图片链接"
    : "填写学生证图片链接"
));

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
      form.value = {
        ...form.value,
        ...rows[0],
        education_verification_method: rows[0].education_verification_method || "student_card",
        education_verification_materials: Array.isArray(rows[0].education_verification_materials)
          ? rows[0].education_verification_materials
          : [],
      };
      subjectTagsText.value = Array.isArray(rows[0].subject_tags) ? rows[0].subject_tags.join(", ") : "";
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

const onVerificationMethodChange = (event) => {
  const index = Number(event.detail.value);
  form.value.education_verification_method = verificationMethodOptions[index]?.value || "student_card";
};

const addMaterialUrl = () => {
  const value = materialUrlDraft.value.trim();
  if (!value) {
    uni.showToast({ title: "请填写材料链接", icon: "none" });
    return;
  }
  if (!form.value.education_verification_materials.includes(value)) {
    form.value.education_verification_materials = [
      ...form.value.education_verification_materials,
      value,
    ].slice(0, 6);
  }
  materialUrlDraft.value = "";
};

const removeMaterialUrl = (index) => {
  form.value.education_verification_materials = form.value.education_verification_materials.filter(
    (_, currentIndex) => currentIndex !== index
  );
};

const chooseAndUploadMaterial = () => {
  if (uploadingMaterial.value) return;
  uni.chooseImage({
    count: 1,
    sizeType: ["compressed"],
    sourceType: ["album", "camera"],
    success: async (res) => {
      const filePath = res.tempFilePaths?.[0];
      if (!filePath) return;
      uploadingMaterial.value = true;
      try {
        const result = await uploadEducationVerificationMaterial(filePath);
        if (result?.url) {
          form.value.education_verification_materials = [
            ...form.value.education_verification_materials,
            result.url,
          ].slice(0, 6);
          triggerHaptic("success");
          uni.showToast({ title: "上传成功", icon: "success" });
        }
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: "上传失败", icon: "none" });
      } finally {
        uploadingMaterial.value = false;
      }
    },
  });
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
  const method = form.value.education_verification_method || "student_card";
  if (method === "cuhksz_api" && !form.value.cuhksz_identifier.trim()) {
    triggerHaptic("error");
    uni.showToast({ title: "请输入港中深认证标识", icon: "none" });
    return;
  }
  if (method !== "cuhksz_api" && form.value.education_verification_materials.length === 0) {
    triggerHaptic("error");
    uni.showToast({ title: "请先添加认证材料", icon: "none" });
    return;
  }
  if (saving.value || verifying.value) return;

  triggerHaptic("tap");
  verifying.value = true;
  try {
    const result = await verifyChsi({
      method,
      education_verification_method: method,
      education_verification_materials: form.value.education_verification_materials,
      material_urls: form.value.education_verification_materials,
      cuhksz_identifier: form.value.cuhksz_identifier.trim(),
    });
    form.value = {
      ...form.value,
      ...result.resume,
      education_verification_materials: Array.isArray(result.resume?.education_verification_materials)
        ? result.resume.education_verification_materials
        : form.value.education_verification_materials,
    };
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
.label { display: block; margin-bottom: 10rpx; font-size: 24rpx; color: var(--brand-primary-deep); }
.input-field, .textarea-field, .picker-field { display: block; width: 100%; min-height: 88rpx; box-sizing: border-box; padding: 22rpx 24rpx; border: 2rpx solid var(--brand-surface-strong); border-radius: 18rpx; background: #ffffff; font-size: 28rpx; line-height: 40rpx; text-align: left; color: #1f2937; transition: border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease; }
.input-field:focus, .textarea-field:focus { border-color: var(--brand-primary-strong); background: #fdfbff; box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12); }
.picker-field { display: flex; align-items: center; justify-content: space-between; }
.placeholder { color: #94a3b8; }
.picker-arrow { color: rgba(var(--brand-primary-rgb), 0.62); font-size: 36rpx; line-height: 1; }
.textarea-field { min-height: 200rpx; padding-top: 24rpx; }
.verify-card { padding: 24rpx; border-radius: 18rpx; background: var(--brand-surface-soft); }
.verify-title { display: block; margin-bottom: 16rpx; font-size: 28rpx; font-weight: 600; color: var(--brand-primary-deep); }
.verify-picker, .verify-input { margin-top: 12rpx; }
.verify-note { display: block; margin-top: 12rpx; font-size: 22rpx; line-height: 1.6; color: #6b7280; }
.verify-btn, .primary-btn, .upload-material-btn { display: flex; align-items: center; justify-content: center; width: 100%; margin-top: 18rpx; padding: 22rpx 24rpx; border-radius: 18rpx; font-size: 28rpx; background: var(--brand-primary-strong); color: #fff; }
.material-input-row { display: flex; align-items: stretch; gap: 12rpx; margin-top: 12rpx; }
.material-input { flex: 1; min-width: 0; }
.add-material-btn, .remove-material-btn { display: flex; align-items: center; justify-content: center; border-radius: 16rpx; font-size: 24rpx; }
.add-material-btn { width: 128rpx; background: var(--brand-primary-strong); color: #ffffff; }
.upload-material-btn { background: #ffffff; color: var(--brand-primary-deep); border: 2rpx solid var(--brand-surface-strong); }
.material-list { display: flex; flex-direction: column; gap: 12rpx; margin-top: 14rpx; }
.material-item { display: flex; align-items: center; gap: 12rpx; padding: 14rpx 16rpx; border-radius: 16rpx; background: #ffffff; }
.material-text { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 24rpx; color: #4b5563; }
.remove-material-btn { flex-shrink: 0; padding: 10rpx 16rpx; background: #fff1f2; color: #be123c; }
.skeleton-line { border-radius: 18rpx; }
.title-line { width: 48%; height: 40rpx; }
.content-line { margin-top: 18rpx; height: 30rpx; }
.content-line.short { width: 70%; }
</style>
