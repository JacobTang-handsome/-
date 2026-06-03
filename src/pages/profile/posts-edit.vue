<template>
  <view class="editor-page">
    <view class="header">
      <text class="title">{{ isEdit ? "编辑帖子" : publishTitle }}</text>
      <text class="subtitle">{{ publishSubtitle }}</text>
    </view>

    <view v-if="isPublishBlocked" class="state-box feedback-card">
      <text class="state-title">请先完善资料后再发布</text>
      <text class="state-subtitle">当前缺少：{{ missingFieldsText || "基础资料" }}</text>
      <button class="ghost-btn feedback-button" @click="goProfile">去完善资料</button>
    </view>

    <view v-else-if="loading" class="state-box feedback-card">
      <text class="state-title">正在加载帖子...</text>
    </view>

    <template v-else>
      <view class="form-card feedback-card" :class="{ 'form-card--editing': focusedField }">
        <view v-if="showPublishOverrideNotice" class="hint-box">
          <text class="hint-title">当前允许资料未完善时先发布</text>
          <text class="hint-text">帖子是否立即公开，仍然会受到平台审核开关控制。</text>
        </view>

        <view class="field">
          <text class="label">当前发布方向</text>
          <view class="readonly-tag">{{ role === "teacher" ? "老师信息" : "找老师信息" }}</view>
        </view>

        <view class="field">
          <text class="label">标题</text>
          <input
            v-model="form.subject"
            :class="['input-field', { 'input-field--focused': focusedField === 'subject' }]"
            placeholder="请输入帖子标题"
            maxlength="100"
            placeholder-style="color:#94a3b8;"
            :cursor-spacing="32"
            :adjust-position="true"
            @focus="setFocusedField('subject')"
            @blur="clearFocusedField"
          />
        </view>

        <view class="field">
          <text class="label">正文</text>
          <textarea
            v-model="form.content"
            :class="['textarea-field', { 'textarea-field--focused': focusedField === 'content' }]"
            placeholder="请输入详细内容"
            maxlength="1000"
            placeholder-style="color:#94a3b8;"
            :cursor-spacing="40"
            :adjust-position="true"
            @focus="setFocusedField('content')"
            @blur="clearFocusedField"
          />
        </view>

        <view class="field">
          <text class="label">发布区域</text>
          <view class="location-card">
            <view class="location-card-head">
              <view>
                <text class="location-card-title">区域选择</text>
                <text class="location-card-desc">使用省 / 市 / 区 / 街道 / 地铁站 / 详细描述，不再依赖实时定位和 POI 搜索。</text>
              </view>
              <text class="location-badge" :class="selectedRegion.district ? 'location-badge--ready' : 'location-badge--idle'">
                {{ selectedRegion.district ? "已选择" : "待选择" }}
              </text>
            </view>

            <view class="selector-grid">
              <view class="selector-field">
                <text class="selector-label">省份</text>
                <picker :range="provinceOptions" :value="provinceIndex" @change="onProvinceChange">
                  <view class="selector-value">{{ selectedRegion.province || "请选择省份" }}</view>
                </picker>
              </view>

              <view class="selector-field">
                <text class="selector-label">城市</text>
                <picker :range="cityOptions" :value="cityIndex" @change="onCityChange">
                  <view class="selector-value">{{ selectedRegion.city || "请选择城市" }}</view>
                </picker>
              </view>

              <view class="selector-field">
                <text class="selector-label">区县</text>
                <picker :range="districtOptions" :value="districtIndex" @change="onDistrictChange">
                  <view class="selector-value">{{ selectedRegion.district || "请选择区县" }}</view>
                </picker>
              </view>

              <view class="selector-field">
                <text class="selector-label">详细地点描述</text>
                <input
                  v-model="selectedRegion.location_text"
                  :class="['selector-input', { 'selector-input--focused': focusedField === 'location_text' }]"
                  placeholder="例如：万象天地附近"
                  placeholder-style="color:#94a3b8;"
                  @focus="setFocusedField('location_text')"
                  @blur="clearFocusedField"
                />
              </view>
            </view>

            <view v-if="regionSummaryText" class="selected-region-shell">
              <text class="selected-region-title">当前展示位置</text>
              <text class="selected-region-text">{{ regionSummaryText }}</text>
            </view>

            <view class="location-sync-row">
              <view class="location-sync-copy">
                <text class="location-sync-title">同步为默认发布区域</text>
                <text class="location-sync-desc">下次发布时自动带出这次选择的区域。</text>
              </view>
              <switch :checked="saveDefaultLocation" color="#7c3aed" @change="toggleSaveDefaultLocation" />
            </view>
          </view>
        </view>

        <view class="field">
          <text class="label">标签预览</text>

          <view class="tag-editor-block">
            <text class="tag-editor-title">系统会自动补充以下标签</text>
            <text class="tag-editor-desc">区域、科目和需求方向会根据资料与当前内容自动生成。</text>

            <view class="auto-tag-card">
              <view class="auto-tag-row">
                <text class="auto-tag-label">区域标签</text>
                <text class="auto-tag-value">{{ autoLocationText || "还未选择区域" }}</text>
              </view>
              <view class="auto-tag-row">
                <text class="auto-tag-label">{{ subjectTagLabel }}</text>
                <text class="auto-tag-value">{{ autoSubjectTag || "暂未识别" }}</text>
              </view>
              <view class="auto-tag-row">
                <text class="auto-tag-label">{{ goalTagLabel }}</text>
                <text class="auto-tag-value">{{ autoGoalText || "会根据内容自动识别" }}</text>
              </view>
            </view>
          </view>

          <view v-if="isTeacher" class="tag-editor-block">
            <view class="switch-row">
              <view class="switch-copy">
                <text class="tag-editor-title">显示邮箱认证标签</text>
                <text class="tag-editor-desc">打开后，已完成学校邮箱认证的老师帖子会展示认证标签。</text>
              </view>
              <switch
                :checked="form.show_verification_tag"
                color="#f97316"
                @change="toggleVerificationTag"
              />
            </view>
            <text v-if="!isTeacherVerified" class="verification-hint">当前账号还没有完成学校邮箱认证，打开后也不会展示认证标签。</text>
          </view>

          <view v-if="editorPreviewTags.length" class="preview-box">
            <text class="preview-title">帖子标签预览</text>
            <view class="preview-tags">
              <text
                v-for="tag in editorPreviewTags"
                :key="`${tag.kind}-${tag.text}`"
                class="preview-tag"
                :class="getTagToneClass(tag)"
              >
                {{ tag.text }}
              </text>
            </view>
          </view>
        </view>

        <view class="field">
          <text class="label">课时费</text>
          <input
            v-model="form.unlock_fee"
            type="number"
            :class="['input-field', { 'input-field--focused': focusedField === 'unlock_fee' }]"
            placeholder="请输入金额"
            placeholder-style="color:#94a3b8;"
            :cursor-spacing="32"
            :adjust-position="true"
            @focus="setFocusedField('unlock_fee')"
            @blur="clearFocusedField"
          />
        </view>

        <button
          class="primary-btn feedback-button"
          :class="{ 'is-pending': submitting, 'is-disabled': submitting }"
          :disabled="submitting"
          @click="submitForm"
        >
          {{ submitting ? "提交中..." : isEdit ? "保存修改" : submitLabel }}
        </button>
        <button v-if="isEdit" class="danger-btn feedback-button" @click="deleteCurrentPost">删除帖子</button>
        <button class="ghost-btn feedback-button" @click="goBack">返回</button>
      </view>
    </template>
  </view>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";

import { createPost, deactivatePost, getPost, updatePost } from "@/api/posts";
import { SUBSCRIBE_TEMPLATE_KEYS } from "@/config/subscribe-message";
import { getMyProfile, getMyResume } from "@/api/profiles";
import { useSessionStore } from "@/store/session";
import { getEmployerRoleLabel } from "@/utils/employer-identity";
import { triggerHaptic } from "@/utils/haptics";
import { requestSceneSubscribeMessage } from "@/utils/subscribe-message";
import { buildPostTags } from "@/utils/tags";
import {
  buildRegionText,
  createEmptyLocation,
  getCityOptions,
  getDistrictOptions,
  getProvinceOptions,
} from "@/utils/region-picker";

const session = useSessionStore();
const role = computed(() => session.state.role);
const isTeacher = computed(() => role.value === "teacher");
const isProfileComplete = computed(() => session.state.isProfileComplete);
const platformSettings = computed(() => session.state.platformSettings || {});
const canPublishWithoutCompleteProfile = computed(() => (
  isTeacher.value
    ? !!platformSettings.value.allow_teacher_publish_without_complete_profile
    : !!platformSettings.value.allow_employer_publish_without_complete_profile
));
const isPublishBlocked = computed(() => !isProfileComplete.value && !canPublishWithoutCompleteProfile.value);
const showPublishOverrideNotice = computed(() => !isProfileComplete.value && canPublishWithoutCompleteProfile.value);
const isTeacherVerified = computed(() => {
  const me = session.state.me || {};
  const studentVerification = me.student_verification || {};
  return !!(
    me.is_student_verified
    || me.student_verified
    || studentVerification.is_verified
    || profileSource.value?.is_student_verified
    || profileSource.value?.student_verified
    || profileSource.value?.student_verification?.is_verified
  );
});
const missingFieldsText = computed(() => (session.state.missingProfileFields || []).join("、"));
const publishTitle = computed(() => (role.value === "teacher" ? "发布老师信息" : "发布找老师信息"));
const publishSubtitle = computed(() => (
  role.value === "teacher"
    ? "老师身份会发布老师介绍与可合作信息。"
    : `${getEmployerRoleLabel(session.state.me?.employer_identity, "家长/学生身份")}会发布找老师需求说明。`
));
const submitLabel = computed(() => (
  platformSettings.value.require_post_review ? "确认发布并进入审核" : "确认发布并直接生效"
));
const subjectTagLabel = computed(() => (isTeacher.value ? "擅长科目标签" : "目标科目标签"));
const goalTagLabel = computed(() => (isTeacher.value ? "辅导方向标签" : "需求方向标签"));

const provinceOptions = getProvinceOptions();
const provinceIndex = ref(0);
const cityIndex = ref(0);
const districtIndex = ref(0);

const isEdit = ref(false);
const postId = ref(null);
const loading = ref(false);
const submitting = ref(false);
const focusedField = ref("");
const profileSource = ref(null);
const resumeSource = ref(null);
const saveDefaultLocation = ref(false);
const selectedRegion = ref(createEmptyLocation());

const createEmptyForm = () => ({
  subject: "",
  content: "",
  unlock_fee: "",
  show_verification_tag: false,
});

const form = ref(createEmptyForm());

const cityOptions = computed(() => getCityOptions(selectedRegion.value.province));
const districtOptions = computed(() => getDistrictOptions(selectedRegion.value.province, selectedRegion.value.city));
const regionSummaryText = computed(() => buildRegionText(selectedRegion.value));

const autoLocationText = computed(() => {
  const district = selectedRegion.value?.district || "";
  return [district, selectedRegion.value?.location_text || ""].filter(Boolean).join(" / ");
});

const autoSubjectTag = computed(() => {
  if (isTeacher.value) {
    return (
      (Array.isArray(resumeSource.value?.subject_tags) ? resumeSource.value.subject_tags[0] : "") ||
      ""
    ).trim();
  }

  const subject = (
    profileSource.value?.employer_target_subject ||
    session.state.me?.employer_target_subject ||
    ""
  ).trim();
  const stage = getSchoolStage(profileSource.value?.employer_student_grade || session.state.me?.employer_student_grade || "");
  if (!subject || !stage || subject.startsWith(stage)) {
    return subject;
  }
  return `${stage}${subject}`;
});

const autoGoalText = computed(() => inferGoalLabel([
  form.value.subject,
  form.value.content,
  isTeacher.value ? resumeSource.value?.intro : profileSource.value?.employer_requirements || session.state.me?.employer_requirements,
]));

const editorPreviewTags = computed(() => buildPostTags({
  post_type: isTeacher.value ? "student" : "parent",
  author_role: role.value,
  location_text: autoLocationText.value,
  subject_tag: autoSubjectTag.value,
  goal_text: autoGoalText.value,
  show_verification_tag: form.value.show_verification_tag,
  author_is_student_verified: isTeacherVerified.value,
  author_school:
    profileSource.value?.verified_school_name
    || profileSource.value?.student_verification?.school_name
    || resumeSource.value?.school
    || "",
}, { max: 5 }));

onMounted(async () => {
  await hydrateTagSources();

  const pages = getCurrentPages();
  const currentPage = pages[pages.length - 1];
  const query = currentPage?.options || {};

  if (!query.id) {
    form.value = createEmptyForm();
    ensureRegionDefaults();
    syncPickerIndexes();
    return;
  }

  isEdit.value = true;
  postId.value = Number(query.id);
  await loadPost();
});

function ensureRegionDefaults() {
  if (!selectedRegion.value.province && provinceOptions.length) {
    selectedRegion.value.province = provinceOptions[0];
  }
  if (!selectedRegion.value.city && cityOptions.value.length) {
    selectedRegion.value.city = cityOptions.value[0];
  }
  if (!selectedRegion.value.district && districtOptions.value.length) {
    selectedRegion.value.district = districtOptions.value[0];
  }
}

async function hydrateTagSources() {
  try {
    const tasks = [getMyProfile()];
    if (isTeacher.value) {
      tasks.push(getMyResume());
    }

    const [profileRes, resumeRes] = await Promise.all(tasks);
    const profileRows = Array.isArray(profileRes) ? profileRes : profileRes?.results || [];
    profileSource.value = profileRows[0] || null;

    if (profileSource.value) {
      selectedRegion.value = {
        ...normalizeRegionPayload(profileSource.value),
        location_text: "",
      };
      saveDefaultLocation.value = true;
    }

    if (isTeacher.value) {
      const resumeRows = Array.isArray(resumeRes) ? resumeRes : resumeRes?.results || [];
      resumeSource.value = resumeRows[0] || null;
    }
  } catch (error) {
    profileSource.value = profileSource.value || null;
    resumeSource.value = resumeSource.value || null;
  } finally {
    ensureRegionDefaults();
    syncPickerIndexes();
  }
}

async function loadPost() {
  loading.value = true;
  try {
    const post = await getPost(postId.value);
    form.value = {
      subject: post.subject || "",
      content: post.content || "",
      unlock_fee: post.unlock_fee || "",
      show_verification_tag: !!post.show_verification_tag,
    };
    selectedRegion.value = normalizeRegionPayload(post);
    ensureRegionDefaults();
    syncPickerIndexes();
  } catch (error) {
    uni.showToast({ title: "加载帖子失败", icon: "none" });
  } finally {
    loading.value = false;
  }
}

function syncPickerIndexes() {
  provinceIndex.value = Math.max(provinceOptions.indexOf(selectedRegion.value.province), 0);
  cityIndex.value = Math.max(cityOptions.value.indexOf(selectedRegion.value.city), 0);
  districtIndex.value = Math.max(districtOptions.value.indexOf(selectedRegion.value.district), 0);
}

function normalizeRegionPayload(raw) {
  return {
    province: String(raw.location_province || raw?.location?.province || "").trim(),
    city: String(raw.location_city || raw?.location?.city || "").trim(),
    district: String(raw.location_district || raw?.location?.district || "").trim(),
    street: "",
    subway_station: "",
    subway_line: "",
    location_text: String(raw.location_text || raw?.location?.location_text || "").trim(),
  };
}

function onProvinceChange(event) {
  const nextProvince = provinceOptions[event.detail.value] || "";
  selectedRegion.value = {
    ...selectedRegion.value,
    province: nextProvince,
    city: "",
    district: "",
    street: "",
    subway_station: "",
    subway_line: "",
  };
  ensureRegionDefaults();
  syncPickerIndexes();
}

function onCityChange(event) {
  const nextCity = cityOptions.value[event.detail.value] || "";
  selectedRegion.value = {
    ...selectedRegion.value,
    city: nextCity,
    district: "",
    street: "",
    subway_station: "",
    subway_line: "",
  };
  ensureRegionDefaults();
  syncPickerIndexes();
}

function onDistrictChange(event) {
  selectedRegion.value = {
    ...selectedRegion.value,
    district: districtOptions.value[event.detail.value] || "",
  };
  syncPickerIndexes();
}

async function submitForm() {
  if (!form.value.subject.trim()) {
    triggerHaptic("error");
    uni.showToast({ title: "请输入标题", icon: "none" });
    return;
  }
  if (!form.value.content.trim()) {
    triggerHaptic("error");
    uni.showToast({ title: "请输入正文", icon: "none" });
    return;
  }
  const unlockFee = Number(String(form.value.unlock_fee || "").trim());
  if (!Number.isFinite(unlockFee)) {
    triggerHaptic("error");
    uni.showToast({ title: "请输入数字金额", icon: "none" });
    return;
  }
  if (unlockFee <= 0) {
    triggerHaptic("error");
    uni.showToast({ title: "请输入有效金额", icon: "none" });
    return;
  }
  if (!selectedRegion.value.province || !selectedRegion.value.city || !selectedRegion.value.district) {
    triggerHaptic("warning");
    uni.showToast({ title: "请先选择完整区域", icon: "none" });
    return;
  }
  if (!selectedRegion.value.location_text.trim()) {
    triggerHaptic("warning");
    uni.showToast({ title: "请填写详细地点描述", icon: "none" });
    return;
  }
  if (selectedRegion.value.location_text.trim().length > 10) {
    triggerHaptic("warning");
    uni.showToast({ title: "详细地点最多10个字", icon: "none" });
    return;
  }

  triggerHaptic("tap");
  submitting.value = true;
  try {
    const payload = {
      subject: form.value.subject,
      content: form.value.content,
      unlock_fee: unlockFee,
      selected_location: {
        ...selectedRegion.value,
        street: "",
        subway_station: "",
        subway_line: "",
        location_text: selectedRegion.value.location_text.trim(),
      },
      save_default_location: !!saveDefaultLocation.value,
      subject_tag: autoSubjectTag.value,
      goal_text: autoGoalText.value,
      show_verification_tag: isTeacher.value ? !!form.value.show_verification_tag : false,
    };

    if (isEdit.value) {
      await updatePost(postId.value, payload);
      triggerHaptic("success");
      uni.showToast({ title: "帖子已更新", icon: "success" });
    } else {
      await createPost(payload);
      await requestSceneSubscribeMessage({
        scene: "post_publish",
        templateKeys: [SUBSCRIBE_TEMPLATE_KEYS.DEMAND_MATCH],
      });
      triggerHaptic("success");
      uni.showToast({
        title: platformSettings.value.require_post_review ? "帖子已提交审核" : "帖子已发布",
        icon: "success",
      });
    }

    setTimeout(() => {
      uni.navigateBack({ delta: 1 });
    }, 400);
  } catch (error) {
    triggerHaptic("error");
    uni.showToast({ title: error?.message || "提交失败", icon: "none" });
  } finally {
    submitting.value = false;
  }
}

function deleteCurrentPost() {
  uni.showModal({
    title: "删除帖子",
    content: "确认删除这条帖子吗？",
    success: async (res) => {
      if (!res.confirm) return;
      try {
        triggerHaptic("tap");
        await deactivatePost(postId.value);
        triggerHaptic("success");
        uni.showToast({ title: "帖子已删除", icon: "success" });
        setTimeout(() => {
          uni.navigateBack({ delta: 1 });
        }, 400);
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: "删除失败", icon: "none" });
      }
    },
  });
}

function goProfile() {
  triggerHaptic("tap");
  uni.switchTab({ url: "/pages/profile/index" });
}

function goBack() {
  triggerHaptic("tap");
  uni.navigateBack({ delta: 1 });
}

function setFocusedField(field) {
  focusedField.value = field;
}

function clearFocusedField() {
  focusedField.value = "";
}

function toggleVerificationTag(event) {
  form.value.show_verification_tag = !!event?.detail?.value;
}

function toggleSaveDefaultLocation(event) {
  saveDefaultLocation.value = !!event?.detail?.value;
}

function getTagToneClass(tag) {
  return `preview-tag--${tag?.tone || "metric"}`;
}

function inferGoalLabel(texts = []) {
  const goalKeywords = [
    "高考冲刺",
    "中考冲刺",
    "基础提升",
    "查漏补缺",
    "周末上门",
    "线上可接",
    "一对一",
    "长期合作",
    "提分",
    "冲刺",
    "提升",
    "上门",
    "线上",
  ];

  for (const rawText of texts) {
    const text = typeof rawText === "string" ? rawText.trim() : "";
    if (!text) continue;
    const matched = goalKeywords.find((keyword) => text.includes(keyword));
    if (matched) return matched;
  }

  return "";
}

function getSchoolStage(grade) {
  if (["一年级", "二年级", "三年级", "四年级", "五年级", "六年级"].includes(grade)) return "小学";
  if (["初一", "初二", "初三"].includes(grade)) return "初中";
  if (["高一", "高二", "高三"].includes(grade)) return "高中";
  return "";
}
</script>

<style scoped>
.editor-page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background:
    radial-gradient(circle at top right, rgba(167, 139, 250, 0.12), transparent 26%),
    linear-gradient(180deg, #f8f4ff 0%, #ffffff 42%);
}

.header {
  margin-bottom: 24rpx;
}

.hint-box {
  margin-bottom: 24rpx;
  padding: 20rpx 22rpx;
  border-radius: 20rpx;
  background: #fff7ed;
  border: 1rpx solid #fdba74;
}

.hint-title {
  display: block;
  font-size: 26rpx;
  font-weight: 600;
  color: #c2410c;
}

.hint-text {
  display: block;
  margin-top: 8rpx;
  font-size: 23rpx;
  line-height: 1.6;
  color: #9a3412;
}

.title {
  display: block;
  font-size: 36rpx;
  font-weight: 700;
  color: #2e1065;
}

.subtitle {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  color: #6b7280;
}

.state-box,
.form-card {
  padding: 28rpx;
  border-radius: 24rpx;
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(16rpx);
}

.form-card--editing {
  border-left: 6rpx solid var(--brand-primary-strong);
  box-shadow:
    inset 0 0 0 1rpx rgba(var(--brand-primary-rgb), 0.14),
    var(--feedback-shadow-rest);
}

.state-title {
  font-size: 30rpx;
  font-weight: 600;
  color: #2e1065;
}

.state-subtitle {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  color: #6b7280;
  line-height: 1.6;
}

.field {
  margin-bottom: 24rpx;
}

.label {
  display: block;
  margin-bottom: 10rpx;
  font-size: 24rpx;
  color: #6b21a8;
}

.readonly-tag {
  padding: 20rpx 24rpx;
  border-radius: 18rpx;
  background: var(--brand-surface);
  color: var(--brand-primary-deep);
  font-size: 26rpx;
}

.input-field,
.textarea-field,
.selector-input,
.selector-value {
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
  text-align: left;
  color: #1f2937;
}

.input-field--focused,
.textarea-field--focused,
.selector-input--focused {
  border-color: var(--brand-primary-strong);
  background: #fdfbff;
  box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12);
}

.textarea-field {
  min-height: 220rpx;
  padding-top: 24rpx;
}

.location-card {
  padding: 24rpx;
  border-radius: 28rpx;
  background: linear-gradient(145deg, rgba(245, 241, 253, 0.96), rgba(255, 255, 255, 0.98));
  border: 1rpx solid rgba(var(--brand-primary-rgb), 0.34);
  box-shadow: 0 18rpx 42rpx rgba(126, 105, 171, 0.12);
}

.location-card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 18rpx;
}

.location-card-title {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #2e1065;
}

.location-card-desc {
  display: block;
  margin-top: 10rpx;
  font-size: 23rpx;
  line-height: 1.7;
  color: #7c6f98;
}

.location-badge {
  flex-shrink: 0;
  padding: 10rpx 18rpx;
  border-radius: 9999rpx;
  font-size: 22rpx;
  font-weight: 600;
}

.location-badge--idle {
  background: var(--brand-surface-strong);
  color: var(--brand-primary-strong);
}

.location-badge--ready {
  background: #ecfeff;
  color: #0f766e;
}

.selector-grid {
  margin-top: 22rpx;
  display: grid;
  grid-template-columns: 1fr;
  gap: 16rpx;
}

.selector-field {
  display: flex;
  flex-direction: column;
  gap: 10rpx;
}

.selector-label {
  font-size: 22rpx;
  font-weight: 600;
  color: #4c1d95;
}

.selector-value {
  color: #334155;
}

.selected-region-shell {
  margin-top: 20rpx;
  padding: 20rpx 22rpx;
  border-radius: 22rpx;
  background: #ffffff;
  border: 1rpx solid rgba(226, 232, 240, 0.9);
}

.selected-region-title {
  display: block;
  font-size: 24rpx;
  font-weight: 700;
  color: #24104f;
}

.selected-region-text {
  display: block;
  margin-top: 10rpx;
  font-size: 23rpx;
  line-height: 1.7;
  color: #64748b;
}

.location-sync-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18rpx;
  margin-top: 20rpx;
  padding-top: 18rpx;
  border-top: 1rpx solid rgba(var(--brand-primary-rgb), 0.28);
}

.location-sync-copy {
  flex: 1;
}

.location-sync-title {
  display: block;
  font-size: 24rpx;
  font-weight: 700;
  color: #24104f;
}

.location-sync-desc {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #7c6f98;
}

.tag-editor-block + .tag-editor-block {
  margin-top: 24rpx;
}

.tag-editor-title {
  display: block;
  font-size: 25rpx;
  font-weight: 600;
  color: #2e1065;
}

.tag-editor-desc {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #6b7280;
}

.auto-tag-card {
  margin-top: 16rpx;
  padding: 18rpx 20rpx;
  border-radius: 18rpx;
  background: #f8fafc;
  border: 1rpx solid #e2e8f0;
}

.auto-tag-row + .auto-tag-row {
  margin-top: 14rpx;
}

.auto-tag-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20rpx;
}

.auto-tag-label {
  font-size: 22rpx;
  font-weight: 600;
  color: #64748b;
}

.auto-tag-value {
  flex: 1;
  text-align: right;
  font-size: 23rpx;
  line-height: 1.6;
  color: #0f172a;
}

.switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
}

.switch-copy {
  flex: 1;
}

.verification-hint {
  display: block;
  margin-top: 12rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #9a3412;
}

.preview-box {
  margin-top: 24rpx;
  padding: 20rpx;
  border-radius: 20rpx;
  background: #f8fafc;
}

.preview-title {
  display: block;
  font-size: 24rpx;
  font-weight: 600;
  color: #334155;
}

.preview-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 14rpx;
}

.preview-tag {
  padding: 10rpx 18rpx;
  border-radius: 9999rpx;
  border: 1rpx solid #e5e7eb;
  background: #f3f4f6;
  color: #374151;
  font-size: 22rpx;
  font-weight: 600;
}

.preview-tag--role,
.preview-tag--location,
.preview-tag--verification,
.preview-tag--subject,
.preview-tag--goal,
.preview-tag--metric {
  background: #f3f4f6;
  border-color: #e5e7eb;
  color: #374151;
}

.primary-btn,
.danger-btn,
.ghost-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  margin-top: 18rpx;
  padding: 22rpx 24rpx;
  border-radius: 18rpx;
  font-size: 28rpx;
}

.primary-btn {
  background: var(--brand-primary-strong);
  color: #ffffff;
}

.danger-btn {
  background: #fff1f2;
  color: #be123c;
}

.ghost-btn {
  background: var(--brand-surface);
  color: var(--brand-primary-deep);
}
</style>
