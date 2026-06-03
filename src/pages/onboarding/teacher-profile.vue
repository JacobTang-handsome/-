<template>
  <view class="page">
    <view class="header">
      <text class="step">第 5 步</text>
      <text class="title">继续补充老师基础资料</text>
      <text class="subtitle">填写基础地址、性别、学历、专业、就读年级和擅长学科，方便家长更快了解你。</text>
    </view>

    <view v-if="loading" class="card feedback-card">
      <text class="hint">正在加载资料...</text>
    </view>

    <view v-else class="card feedback-card" :class="{ 'is-pending': saving }">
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
        <text class="label">性别</text>
        <view class="gender-row">
          <button
            v-for="item in teacherGenderOptions"
            :key="item.value"
            class="gender-btn feedback-button"
            :class="{ active: form.gender === item.value }"
            :disabled="saving"
            @click="selectGender(item.value)"
          >
            {{ item.label }}
          </button>
        </view>
      </view>

      <view class="field">
        <text class="label">学历</text>
        <picker
          :range="educationOptions"
          range-key="label"
          :value="educationIndex"
          :disabled="saving"
          @change="onEducationChange"
        >
          <view class="picker-field" :class="{ placeholder: !educationLabel }">
            <text>{{ educationLabel || "请选择学历" }}</text>
            <text class="picker-arrow">⌄</text>
          </view>
        </picker>
      </view>

      <view class="field">
        <text class="label">专业</text>
        <input
          v-model="form.major"
          class="input-field"
          :disabled="saving"
          placeholder="请输入专业"
          placeholder-style="color:#94a3b8;"
        />
      </view>

      <view class="field">
        <text class="label">就读年级</text>
        <input
          v-model="form.current_grade"
          class="input-field"
          :disabled="saving"
          placeholder="例如：大三 / 研一"
          placeholder-style="color:#94a3b8;"
        />
      </view>

      <view class="field">
        <text class="label">擅长学科</text>
        <input
          v-model="subjectTagsText"
          class="input-field"
          :disabled="saving"
          placeholder="多个学科请用逗号分隔"
          placeholder-style="color:#94a3b8;"
        />
      </view>

      <text class="safety-note">请勿填写手机号、微信号、详细住址等联系方式，确认订单后平台会引导双方安全联系。</text>

      <button class="primary-btn feedback-button" :disabled="saving" @click="saveProfile">
        {{ saving ? "保存中..." : "完成并进入首页" }}
      </button>
      <button class="text-btn feedback-button" :disabled="saving" @click="goBack">上一步</button>
    </view>
  </view>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";

import { getMyResume, upsertMyProfile, upsertMyResume } from "@/api/profiles";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";
import { clearOnboardingState, saveOnboardingState } from "@/utils/onboarding";
import { getCityOptions, getDistrictOptions, getProvinceOptions } from "@/utils/region-picker";

const session = useSessionStore();
const loading = ref(true);
const saving = ref(false);
const subjectTagsText = ref("");
const regionPickerColumns = ref([[], [], []]);
const regionPickerValue = ref([0, 0, 0]);
const teacherGenderOptions = [
  { label: "女", value: "female" },
  { label: "男", value: "male" },
];

const educationOptions = [
  { value: "undergraduate_student", label: "本科在读" },
  { value: "bachelor", label: "本科" },
  { value: "master_student", label: "硕士在读" },
  { value: "master", label: "硕士" },
  { value: "phd_student", label: "博士在读" },
  { value: "phd", label: "博士" },
];

const form = ref({
  location_province: "",
  location_city: "",
  location_district: "",
  gender: "",
  education: "",
  school: "",
  major: "",
  current_grade: "",
});

const educationIndex = computed(() => {
  const index = educationOptions.findIndex((item) => item.value === form.value.education);
  return index >= 0 ? index : 0;
});

const educationLabel = computed(() => (
  educationOptions.find((item) => item.value === form.value.education)?.label || ""
));

const addressText = computed(() => (
  [form.value.location_province, form.value.location_city, form.value.location_district]
    .filter(Boolean)
    .join(" / ")
));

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

function selectGender(value) {
  form.value.gender = value;
}

function onEducationChange(event) {
  const index = Number(event.detail.value);
  form.value.education = educationOptions[index]?.value || "";
}

function finishOnboarding() {
  clearOnboardingState();
  uni.switchTab({ url: "/pages/index/index" });
}

function goBack() {
  saveOnboardingState({ currentStep: "teacher-verification" });
  uni.redirectTo({ url: "/pages/onboarding/teacher-verification" });
}

async function loadData() {
  loading.value = true;
  saveOnboardingState({ currentStep: "teacher-profile" });
  syncRegionPickerColumns();
  try {
    await session.refreshMe(true);
    form.value.location_province = session.state.me?.location_province || "";
    form.value.location_city = session.state.me?.location_city || "";
    form.value.location_district = session.state.me?.location_district || "";
    form.value.gender = session.state.me?.gender || "";
    syncRegionPickerColumns(
      form.value.location_province,
      form.value.location_city,
      form.value.location_district,
    );

    const resume = await getMyResume();
    if (resume) {
      form.value.education = resume.education || "";
      form.value.school = resume.school || "";
      form.value.major = resume.major || "";
      form.value.current_grade = resume.current_grade || "";
      subjectTagsText.value = Array.isArray(resume.subject_tags) ? resume.subject_tags.join(", ") : "";
    }
  } catch (error) {
    uni.showToast({ title: error?.message || "资料加载失败", icon: "none" });
  } finally {
    loading.value = false;
  }
}

async function saveProfile() {
  if (saving.value) return;
  if (!form.value.location_province || !form.value.location_city || !form.value.location_district) {
    uni.showToast({ title: "请选择基本地址", icon: "none" });
    return;
  }
  if (!form.value.gender) {
    uni.showToast({ title: "请选择性别", icon: "none" });
    return;
  }
  if (!form.value.education || !form.value.major.trim() || !form.value.current_grade.trim()) {
    uni.showToast({ title: "请完整填写学历、专业和就读年级", icon: "none" });
    return;
  }

  const subjectTags = subjectTagsText.value.split(",").map((item) => item.trim()).filter(Boolean);
  if (!subjectTags.length) {
    uni.showToast({ title: "请填写擅长学科", icon: "none" });
    return;
  }

  saving.value = true;
  triggerHaptic("tap");
  try {
    await Promise.all([
      upsertMyProfile({
        real_name: session.state.me?.real_name || "",
        location_province: form.value.location_province,
        location_city: form.value.location_city,
        location_district: form.value.location_district,
        gender: form.value.gender,
        location_street: "",
        location_subway_station: "",
        location_subway_line: "",
        location_text: addressText.value,
      }),
      upsertMyResume({
        education: form.value.education,
        major: form.value.major.trim(),
        current_grade: form.value.current_grade.trim(),
        school: session.state.me?.student_verification?.school_name || form.value.school || "",
        subject_tags: subjectTags,
        education_verification_method: "school_email",
      }),
    ]);
    await session.refreshMe(true);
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

onMounted(loadData);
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
.subtitle,
.hint {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: #6b7280;
}

.title {
  display: block;
  font-size: 36rpx;
  font-weight: 700;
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

.gender-row {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16rpx;
}

.gender-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 88rpx;
  border-radius: 18rpx;
  border: 2rpx solid var(--brand-surface-strong);
  background: #ffffff;
  color: #1f2937;
  font-size: 28rpx;
}

.gender-btn.active {
  color: var(--brand-primary-strong);
  border-color: rgba(var(--brand-primary-rgb), 0.32);
  background: rgba(var(--brand-primary-rgb), 0.08);
}

.input-field,
.picker-field {
  display: flex;
  align-items: center;
  justify-content: space-between;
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

.input-field {
  display: block;
}

.placeholder {
  color: #94a3b8;
}

.picker-arrow {
  color: rgba(var(--brand-primary-rgb), 0.62);
  font-size: 36rpx;
  line-height: 1;
}

.primary-btn,
.text-btn {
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

.text-btn {
  margin-top: 18rpx;
  background: transparent;
  color: var(--brand-primary-strong);
}

.safety-note {
  display: block;
  margin-bottom: 18rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: #dc2626;
}
</style>
