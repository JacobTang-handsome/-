<template>
  <view class="page">
    <view class="header">
      <text class="step">第 4 步</text>
      <text class="title">填写年级、科目和上课区域，系统会帮你推荐合适的大学生老师。</text>
    </view>

    <view class="card feedback-card" :class="{ 'is-pending': saving }">
      <view class="field">
        <text class="label">身份</text>
        <view class="identity-row">
          <button
            v-for="item in employerIdentityOptions"
            :key="item.value"
            class="identity-btn feedback-button"
            :class="{ active: form.employer_identity === item.value }"
            :disabled="saving"
            @click="selectIdentity(item.value)"
          >
            {{ item.label }}
          </button>
        </view>
      </view>

      <view class="field">
        <text class="label">基本地址</text>
        <picker
          mode="multiSelector"
          :range="regionPickerColumns"
          :value="regionPickerValue"
          :disabled="saving"
          @columnchange="onRegionColumnChange"
          @change="onRegionChange"
        >
          <view class="picker-field" :class="{ placeholder: !addressText }">
            <text>{{ addressText || "请选择省 / 市 / 区县" }}</text>
            <text class="picker-arrow">⌄</text>
          </view>
        </picker>
      </view>

      <view class="field">
        <text class="label">学生年级</text>
        <picker
          :range="studentGradeOptions"
          :value="studentGradeIndex"
          :disabled="saving"
          @change="onStudentGradeChange"
        >
          <view class="picker-field" :class="{ placeholder: !form.employer_student_grade }">
            <text>{{ form.employer_student_grade || "请选择学生年级" }}</text>
            <text class="picker-arrow">⌄</text>
          </view>
        </picker>
      </view>

      <view class="field">
        <text class="label">目标学科</text>
        <picker
          v-if="targetSubjectOptions.length"
          :range="targetSubjectOptions"
          :value="targetSubjectIndex"
          :disabled="saving"
          @change="onTargetSubjectChange"
        >
          <view class="picker-field" :class="{ placeholder: !form.employer_target_subject }">
            <text>{{ form.employer_target_subject || "请选择目标学科" }}</text>
            <text class="picker-arrow">⌄</text>
          </view>
        </picker>
        <input
          v-else
          v-model="form.employer_target_subject"
          class="input-field"
          :disabled="saving"
          placeholder="请填写目标学科"
          placeholder-style="color:#94a3b8;"
        />
      </view>

      <view class="field">
        <text class="label">需求说明</text>
        <textarea
          v-model="form.employer_requirements"
          class="textarea-field"
          :disabled="saving"
          :placeholder="requirementsTemplate"
          placeholder-style="color:#94a3b8;"
        />
      </view>

      <text class="safety-note">请勿填写手机号、微信号、详细住址等联系方式，确认订单后平台会引导双方安全联系。</text>

      <button class="primary-btn feedback-button" :disabled="saving" @click="saveProfile">
        {{ saving ? "保存中..." : "保存并进入首页" }}
      </button>
      <button class="skip-btn feedback-button" :disabled="saving" @click="skipStep">跳过</button>
    </view>
  </view>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";

import { upsertMyProfile } from "@/api/profiles";
import { useSessionStore } from "@/store/session";
import { EMPLOYER_IDENTITY_OPTIONS } from "@/utils/employer-identity";
import { triggerHaptic } from "@/utils/haptics";
import { clearOnboardingState, saveOnboardingState } from "@/utils/onboarding";
import { getCityOptions, getDistrictOptions, getProvinceOptions } from "@/utils/region-picker";

const session = useSessionStore();
const saving = ref(false);
const employerIdentityOptions = EMPLOYER_IDENTITY_OPTIONS;
const regionPickerColumns = ref([[], [], []]);
const regionPickerValue = ref([0, 0, 0]);
const studentGradeOptions = [
  "幼儿园",
  "一年级",
  "二年级",
  "三年级",
  "四年级",
  "五年级",
  "六年级",
  "初一",
  "初二",
  "初三",
  "高一",
  "高二",
  "高三",
];
const primarySubjectOptions = ["语文", "数学", "英语", "科学"];
const juniorSubjectOptions = ["语文", "数学", "英语", "物理", "化学", "生物", "历史", "政治", "地理"];
const seniorSubjectOptions = [...juniorSubjectOptions, "技术"];
const requirementsTemplate = `目前主要问题是【基础薄弱 / 作业困难 / 考试提分 / 兴趣培养 / 查漏补缺】。
希望重点提升【具体内容，例如计算、阅读、作文、语法、几何、口语等】。
期望每周上课【次数】，每次【时长】。
上课时间偏好是【周末 / 工作日晚 / 寒暑假 / 可协商】。
希望老师【耐心 / 讲题清楚 / 有经验 / 能带着做题 / 能培养兴趣】。`;

const form = ref({
  employer_identity: "",
  location_province: "",
  location_city: "",
  location_district: "",
  employer_student_grade: "",
  employer_target_subject: "",
  employer_requirements: "",
});

const addressText = computed(() => (
  [form.value.location_province, form.value.location_city, form.value.location_district]
    .filter(Boolean)
    .join(" / ")
));

const studentGradeIndex = computed(() => Math.max(studentGradeOptions.indexOf(form.value.employer_student_grade), 0));

const targetSubjectOptions = computed(() => {
  const grade = form.value.employer_student_grade;
  if (["一年级", "二年级", "三年级", "四年级", "五年级", "六年级"].includes(grade)) return primarySubjectOptions;
  if (["初一", "初二", "初三"].includes(grade)) return juniorSubjectOptions;
  if (["高一", "高二", "高三"].includes(grade)) return seniorSubjectOptions;
  return [];
});

const targetSubjectIndex = computed(() => Math.max(targetSubjectOptions.value.indexOf(form.value.employer_target_subject), 0));

function syncRegionPickerColumns(provinceName = "", cityName = "", districtName = "") {
  const provinces = getProvinceOptions();
  const provinceIndex = Math.max(provinces.indexOf(provinceName), 0);
  const province = provinces[provinceIndex] || "";
  const cities = getCityOptions(province);
  const cityIndex = Math.max(cities.indexOf(cityName), 0);
  const city = cities[cityIndex] || "";
  const districts = getDistrictOptions(province, city);
  const districtIndex = Math.max(districts.indexOf(districtName), 0);

  regionPickerColumns.value = [provinces, cities, districts];
  regionPickerValue.value = [provinceIndex, cityIndex, districtIndex];
}

function onRegionColumnChange(event) {
  const column = Number(event?.detail?.column || 0);
  const row = Number(event?.detail?.value || 0);
  const value = [...regionPickerValue.value];
  value[column] = row;

  if (column === 0) {
    const province = regionPickerColumns.value[0][row] || "";
    const cities = getCityOptions(province);
    const city = cities[0] || "";
    regionPickerColumns.value = [
      regionPickerColumns.value[0],
      cities,
      getDistrictOptions(province, city),
    ];
    regionPickerValue.value = [row, 0, 0];
    return;
  }

  if (column === 1) {
    const province = regionPickerColumns.value[0][value[0]] || "";
    const city = regionPickerColumns.value[1][row] || "";
    regionPickerColumns.value = [
      regionPickerColumns.value[0],
      regionPickerColumns.value[1],
      getDistrictOptions(province, city),
    ];
    regionPickerValue.value = [value[0], row, 0];
    return;
  }

  regionPickerValue.value = value;
}

function onRegionChange(event) {
  const value = event?.detail?.value || regionPickerValue.value;
  form.value.location_province = regionPickerColumns.value[0][value[0]] || "";
  form.value.location_city = regionPickerColumns.value[1][value[1]] || "";
  form.value.location_district = regionPickerColumns.value[2][value[2]] || "";
  regionPickerValue.value = value;
}

function syncTargetSubjectForGrade() {
  const options = targetSubjectOptions.value;
  if (options.length && !options.includes(form.value.employer_target_subject)) {
    form.value.employer_target_subject = options[0] || "";
  }
  if (!options.length && form.value.employer_student_grade !== "幼儿园") {
    form.value.employer_target_subject = "";
  }
}

function selectIdentity(value) {
  form.value.employer_identity = value;
  saveOnboardingState({ employerIdentity: value, currentStep: "employer-profile" });
}

function onStudentGradeChange(event) {
  const index = Number(event?.detail?.value || 0);
  form.value.employer_student_grade = studentGradeOptions[index] || "";
  if (form.value.employer_student_grade === "幼儿园") {
    form.value.employer_target_subject = "";
  }
  syncTargetSubjectForGrade();
}

function onTargetSubjectChange(event) {
  const index = Number(event?.detail?.value || 0);
  form.value.employer_target_subject = targetSubjectOptions.value[index] || "";
}

function finishOnboarding() {
  clearOnboardingState();
  uni.switchTab({ url: "/pages/index/index" });
}

function skipStep() {
  finishOnboarding();
}

async function saveProfile() {
  if (saving.value) return;
  if (!form.value.employer_identity) {
    uni.showToast({ title: "请选择学生或家长身份", icon: "none" });
    return;
  }
  if (!form.value.location_province || !form.value.location_city || !form.value.location_district) {
    uni.showToast({ title: "请选择基本地址", icon: "none" });
    return;
  }
  if (!form.value.employer_student_grade || !form.value.employer_target_subject.trim() || !form.value.employer_requirements.trim()) {
    uni.showToast({ title: "请完整填写资料", icon: "none" });
    return;
  }

  saving.value = true;
  triggerHaptic("tap");
  try {
    const result = await upsertMyProfile({
      real_name: session.state.me?.real_name || "",
      location_province: form.value.location_province,
      location_city: form.value.location_city,
      location_district: form.value.location_district,
      location_street: "",
      location_subway_station: "",
      location_subway_line: "",
      location_text: addressText.value,
      employer_identity: form.value.employer_identity,
      employer_student_grade: form.value.employer_student_grade,
      employer_target_subject: form.value.employer_target_subject.trim(),
      employer_budget_note: "",
      employer_requirements: form.value.employer_requirements.trim(),
    });
    await session.refreshMe(true);
    session.patchMe(result);
    triggerHaptic("success");
    uni.showToast({ title: "保存成功", icon: "success" });
    finishOnboarding();
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error?.message || "保存失败", icon: "none" });
  } finally {
    saving.value = false;
  }
}

onMounted(async () => {
  saveOnboardingState({ currentStep: "employer-profile" });
  syncRegionPickerColumns();
  await session.refreshMe(true);
  form.value.employer_identity = session.state.me?.employer_identity || "";
  form.value.location_province = session.state.me?.location_province || "";
  form.value.location_city = session.state.me?.location_city || "";
  form.value.location_district = session.state.me?.location_district || "";
  form.value.employer_student_grade = session.state.me?.employer_student_grade || "";
  form.value.employer_target_subject = session.state.me?.employer_target_subject || "";
  form.value.employer_requirements = session.state.me?.employer_requirements || "";
  syncRegionPickerColumns(
    form.value.location_province,
    form.value.location_city,
    form.value.location_district,
  );
  syncTargetSubjectForGrade();
});
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background: #ffffff;
}

.header {
  margin-bottom: 24rpx;
}

.step,
.title {
  display: block;
}

.step {
  font-size: 24rpx;
  line-height: 1.6;
  color: #6b7280;
}

.title {
  margin-top: 10rpx;
  font-size: 36rpx;
  font-weight: 700;
  line-height: 1.5;
  color: #2e1065;
}

.card {
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
}

.field {
  margin-bottom: 24rpx;
}

.label {
  display: block;
  margin-bottom: 10rpx;
  font-size: 24rpx;
  color: var(--brand-primary-deep);
}

.identity-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16rpx;
}

.identity-btn {
  padding: 24rpx;
  border-radius: 18rpx;
  background: var(--brand-surface-soft);
  color: var(--brand-primary-deep);
  border: 2rpx solid var(--brand-surface-strong);
  font-size: 28rpx;
  font-weight: 700;
}

.identity-btn.active {
  background: var(--brand-primary-strong);
  color: #ffffff;
  border-color: var(--brand-primary-strong);
}

.picker-field,
.input-field,
.textarea-field {
  display: block;
  width: 100%;
  min-height: 88rpx;
  box-sizing: border-box;
  padding: 22rpx 24rpx;
  border: 2rpx solid var(--brand-surface-strong);
  border-radius: 18rpx;
  background: #ffffff;
  font-size: 28rpx;
  line-height: 40rpx;
  color: #1f2937;
}

.picker-field {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.textarea-field {
  min-height: 240rpx;
}

.placeholder {
  color: #94a3b8;
}

.picker-arrow {
  color: rgba(var(--brand-primary-rgb), 0.62);
  font-size: 36rpx;
  line-height: 1;
}

.safety-note {
  display: block;
  margin-bottom: 18rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: #dc2626;
}

.primary-btn,
.skip-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  padding: 22rpx 24rpx;
  border-radius: 18rpx;
  font-size: 28rpx;
}

.primary-btn {
  color: #ffffff;
  background: var(--brand-primary-strong);
}

.skip-btn {
  margin-top: 18rpx;
  background: transparent;
  color: var(--brand-primary-strong);
}
</style>
