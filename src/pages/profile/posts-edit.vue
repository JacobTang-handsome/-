<template>
  <view class="editor-page">
    <view class="header">
      <text class="title">{{ isEdit ? "编辑帖子" : publishTitle }}</text>
      <text class="subtitle">{{ publishSubtitle }}</text>
    </view>

    <view v-if="isPublishBlocked" class="state-box feedback-card">
      <text class="state-title">请先完善资料再发布</text>
      <text class="state-subtitle">当前缺少：{{ missingFieldsText }}</text>
      <button class="ghost-btn feedback-button" @click="goProfile">去完善资料</button>
    </view>

    <view v-else-if="loading" class="state-box feedback-card">
      <text class="state-title">正在加载帖子...</text>
    </view>

    <template v-else>
      <view class="form-card feedback-card">
        <view v-if="showPublishOverrideNotice" class="hint-box">
          <text class="hint-title">当前允许资料未完整时先发布</text>
          <text class="hint-text">
            这个权限来自后台平台开关，帖子是否立刻公开仍然会继续受审核开关控制。
          </text>
        </view>

        <view class="field">
          <text class="label">当前发帖方向</text>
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
          <text class="label">详细位置</text>
          <view class="location-card">
            <view class="location-card-head">
              <view>
                <text class="location-card-title">位置展示系统</text>
                <text class="location-card-desc">
                  发布时可使用当前位置，也可手动搜索地点；详情页会展示完整地址与小地图。
                </text>
              </view>
              <text class="location-badge" :class="locationBadgeClass">{{ locationBadgeText }}</text>
            </view>

            <view v-if="selectedLocation" class="selected-location-shell">
              <view class="selected-location-copy">
                <text class="selected-location-poi">{{ selectedLocation.poi_name || selectedLocation.text }}</text>
                <text class="selected-location-text">{{ selectedLocation.text }}</text>
                <text class="selected-location-address">{{ selectedLocation.address }}</text>
              </view>
              <map
                class="selected-location-map"
                :latitude="selectedLocation.latitude"
                :longitude="selectedLocation.longitude"
                :markers="selectedLocationMarkers"
                :scale="15"
                :show-location="false"
                :enable-scroll="false"
                :enable-zoom="false"
                :enable-rotate="false"
                :enable-overlooking="false"
              />
            </view>

            <view v-else class="selected-location-empty">
              <text class="selected-location-empty-title">还没有精确位置</text>
              <text class="selected-location-empty-text">
                {{ locationHintText }}
              </text>
            </view>

            <view class="location-actions">
              <button
                class="location-action-btn primary feedback-button"
                :class="{ 'is-pending': locatingCurrentPosition }"
                :disabled="locatingCurrentPosition"
                @click="useCurrentLocation"
              >
                {{ locatingCurrentPosition ? "定位中..." : "使用当前位置" }}
              </button>
              <button class="location-action-btn ghost feedback-button" @click="clearSelectedLocation">
                重新选择
              </button>
            </view>

            <view class="location-search-shell">
              <input
                v-model="locationKeyword"
                class="location-search-input"
                placeholder="搜索小区、学校、商场、写字楼等地点"
                placeholder-style="color:#94a3b8;"
                :cursor-spacing="32"
                :adjust-position="true"
                @confirm="searchLocationCandidates"
              />
              <button
                class="location-search-btn feedback-button"
                :class="{ 'is-pending': searchingLocations }"
                :disabled="searchingLocations"
                @click="searchLocationCandidates"
              >
                {{ searchingLocations ? "搜索中..." : "搜索地点" }}
              </button>
            </view>

            <text v-if="locationStatusMessage" class="location-status">{{ locationStatusMessage }}</text>

            <view v-if="locationCandidates.length" class="location-result-list">
              <button
                v-for="(item, index) in locationCandidates"
                :key="`${item.latitude}-${item.longitude}-${index}`"
                class="location-result-item feedback-button"
                @click="selectLocationCandidate(item)"
              >
                <view class="location-result-copy">
                  <text class="location-result-poi">{{ item.poi_name || item.text }}</text>
                  <text class="location-result-text">{{ item.text }}</text>
                  <text class="location-result-address">{{ item.address }}</text>
                </view>
                <text class="location-result-arrow">选择</text>
              </button>
            </view>

            <view class="location-sync-row">
              <view class="location-sync-copy">
                <text class="location-sync-title">同步为默认发帖位置</text>
                <text class="location-sync-desc">下次发布时自动带出这次选中的地点。</text>
              </view>
              <switch :checked="saveDefaultLocation" color="#9d81e0" @change="toggleSaveDefaultLocation" />
            </view>
          </view>
        </view>

        <view class="field">
          <text class="label">标签设置</text>

          <view class="tag-editor-block">
            <text class="tag-editor-title">系统会自动补充以下标签</text>
            <text class="tag-editor-desc">
              地区和科目来自基础资料或所选位置，方向会结合当前帖子标题、正文和已有资料自动识别。
            </text>

            <view class="auto-tag-card">
              <view class="auto-tag-row">
                <text class="auto-tag-label">地区标签</text>
                <text class="auto-tag-value">{{ autoLocationText || "还未选择位置" }}</text>
              </view>
              <view class="auto-tag-row">
                <text class="auto-tag-label">{{ subjectTagLabel }}</text>
                <text class="auto-tag-value">{{ autoSubjectTag || "未从资料识别" }}</text>
              </view>
              <view class="auto-tag-row">
                <text class="auto-tag-label">{{ goalTagLabel }}</text>
                <text class="auto-tag-value">{{ autoGoalText || "会根据当前帖子内容自动识别" }}</text>
              </view>
            </view>
          </view>

          <view v-if="isTeacher" class="tag-editor-block">
            <view class="switch-row">
              <view class="switch-copy">
                <text class="tag-editor-title">显示学历认证标签</text>
                <text class="tag-editor-desc">
                  打开后，已完成学历认证的老师帖子会展示认证标签。
                </text>
              </view>
              <switch
                :checked="form.show_verification_tag"
                color="#f97316"
                @change="toggleVerificationTag"
              />
            </view>
            <text v-if="!isTeacherVerified" class="verification-hint">
              当前账号还没有学历认证，打开后也不会在帖子里真实显示认证标签。
            </text>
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
          <text class="label">课时费 / 信息费</text>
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
import { computed, onMounted, onUnmounted, ref } from "vue";

import { searchLocations, reverseGeocodeLocation } from "@/api/locations";
import { createPost, deactivatePost, getPost, updatePost } from "@/api/posts";
import { getMyProfile, getMyResume } from "@/api/profiles";
import { useSessionStore } from "@/store/session";
import { triggerHaptic } from "@/utils/haptics";
import { ensurePrivacyConsent } from "@/utils/privacy-consent";
import { buildPostTags } from "@/utils/tags";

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
const isTeacherVerified = computed(() => !!session.state.me?.is_chsi_verified);
const missingFieldsText = computed(() => (session.state.missingProfileFields || []).join("、"));
const publishTitle = computed(() => (role.value === "teacher" ? "发布老师信息" : "发布找老师信息"));
const publishSubtitle = computed(() => (
  role.value === "teacher"
    ? "老师身份会发布老师介绍与可合作信息。"
    : "家长/学生身份会发布寻找老师的需求说明。"
));
const submitLabel = computed(() => (
  platformSettings.value.require_post_review ? "确认发布并进入审核" : "确认发布并直接生效"
));
const subjectTagLabel = computed(() => (isTeacher.value ? "擅长科目标签" : "目标科目标签"));
const goalTagLabel = computed(() => (isTeacher.value ? "辅导方向标签" : "需求方向标签"));

const isEdit = ref(false);
const postId = ref(null);
const loading = ref(false);
const submitting = ref(false);
const focusedField = ref("");
const profileSource = ref(null);
const resumeSource = ref(null);
const selectedLocation = ref(null);
const saveDefaultLocation = ref(false);
const locatingCurrentPosition = ref(false);
const searchingLocations = ref(false);
const locationCandidates = ref([]);
const locationKeyword = ref("");
const locationStatusMessage = ref("");
let searchCooldownTimer = null;

const createEmptyForm = () => ({
  subject: "",
  content: "",
  unlock_fee: "",
  show_verification_tag: false,
});

const form = ref(createEmptyForm());

const autoLocationText = computed(() => (selectedLocation.value?.text || "").trim());
const autoSubjectTag = computed(() => {
  if (isTeacher.value) {
    return (
      resumeSource.value?.expected_subject ||
      (Array.isArray(resumeSource.value?.subject_tags) ? resumeSource.value.subject_tags[0] : "") ||
      ""
    ).trim();
  }

  return (
    profileSource.value?.employer_target_subject ||
    session.state.me?.employer_target_subject ||
    ""
  ).trim();
});
const autoGoalText = computed(() => inferGoalLabel([
  form.value.subject,
  form.value.content,
  isTeacher.value
    ? resumeSource.value?.intro
    : profileSource.value?.employer_requirements || session.state.me?.employer_requirements,
]));

const editorPreviewTags = computed(() => buildPostTags({
  post_type: isTeacher.value ? "student" : "parent",
  author_role: role.value,
  location_text: autoLocationText.value,
  subject_tag: autoSubjectTag.value,
  goal_text: autoGoalText.value,
  show_verification_tag: form.value.show_verification_tag,
  author_is_chsi_verified: isTeacherVerified.value,
  author_chsi_verification_status: isTeacherVerified.value ? "verified" : "",
  author_school: resumeSource.value?.school || "",
}, { max: 5 }));

const selectedLocationMarkers = computed(() => {
  if (!selectedLocation.value) return [];
  return [{
    id: 1,
    latitude: selectedLocation.value.latitude,
    longitude: selectedLocation.value.longitude,
    width: 28,
    height: 36,
    callout: {
      content: selectedLocation.value.poi_name || selectedLocation.value.text,
      display: "BYCLICK",
      color: "#24104f",
      fontSize: 12,
      borderRadius: 999,
      bgColor: "#ffffff",
      padding: 8,
    },
  }];
});

const locationBadgeText = computed(() => {
  if (!selectedLocation.value) return "待选择";
  return selectedLocation.value.source === "current" ? "当前位置" : "搜索地点";
});

const locationBadgeClass = computed(() => {
  if (!selectedLocation.value) return "location-badge--idle";
  return selectedLocation.value.source === "current"
    ? "location-badge--current"
    : "location-badge--search";
});

const locationHintText = computed(() => {
  if (locationStatusMessage.value) return locationStatusMessage.value;
  if (profileSource.value?.location_text) {
    return "你已有默认发帖位置，也可以重新获取当前位置或搜索新的地点。";
  }
  return "建议先获取当前位置；如果不方便授权定位，也可以直接手动搜索地点。";
});

onMounted(async () => {
  await hydrateTagSources();

  const pages = getCurrentPages();
  const currentPage = pages[pages.length - 1];
  const query = currentPage?.options || {};

  if (!query.id) {
    form.value = createEmptyForm();
    return;
  }

  isEdit.value = true;
  postId.value = Number(query.id);
  await loadPost();
});

onUnmounted(() => {
  if (searchCooldownTimer) {
    clearTimeout(searchCooldownTimer);
    searchCooldownTimer = null;
  }
});

const loadPost = async () => {
  loading.value = true;
  try {
    const post = await getPost(postId.value);
    form.value = {
      subject: post.subject || "",
      content: post.content || "",
      unlock_fee: post.unlock_fee || "",
      show_verification_tag: !!post.show_verification_tag,
    };

    const normalized = normalizeLocationPayload(post);
    if (normalized) {
      selectedLocation.value = normalized;
      locationStatusMessage.value = "已载入当前帖子的详细位置。";
    } else {
      locationStatusMessage.value = "当前帖子还没有精确位置，请重新选择一个地点。";
    }
  } catch (error) {
    uni.showToast({ title: "加载帖子失败", icon: "none" });
  } finally {
    loading.value = false;
  }
};

const submitForm = async () => {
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
  if (!form.value.unlock_fee || Number(form.value.unlock_fee) <= 0) {
    triggerHaptic("error");
    uni.showToast({ title: "请输入有效金额", icon: "none" });
    return;
  }
  if (!selectedLocation.value) {
    triggerHaptic("warning");
    uni.showToast({ title: "请先选择详细位置", icon: "none" });
    return;
  }

  if (!(await ensurePrivacyConsent("location"))) {
    triggerHaptic("warning");
    return;
  }

  triggerHaptic("tap");
  submitting.value = true;
  try {
    const payload = {
      subject: form.value.subject,
      content: form.value.content,
      unlock_fee: Number(form.value.unlock_fee),
      selected_location: selectedLocation.value,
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
    uni.showToast({ title: error.message || "提交失败", icon: "none" });
  } finally {
    submitting.value = false;
  }
};

const deleteCurrentPost = () => {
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
};

const goProfile = () => {
  triggerHaptic("tap");
  uni.switchTab({ url: "/pages/profile/index" });
};

const goBack = () => {
  triggerHaptic("tap");
  uni.navigateBack({ delta: 1 });
};

const setFocusedField = (field) => {
  focusedField.value = field;
};

const clearFocusedField = () => {
  focusedField.value = "";
};

const toggleVerificationTag = (event) => {
  form.value.show_verification_tag = !!event?.detail?.value;
};

const toggleSaveDefaultLocation = (event) => {
  saveDefaultLocation.value = !!event?.detail?.value;
};

const getTagToneClass = (tag) => `preview-tag--${tag?.tone || "metric"}`;

async function hydrateTagSources() {
  try {
    const tasks = [getMyProfile()];
    if (isTeacher.value) {
      tasks.push(getMyResume());
    }

    const [profileRes, resumeRes] = await Promise.all(tasks);
    const profileRows = Array.isArray(profileRes) ? profileRes : profileRes?.results || [];
    profileSource.value = profileRows[0] || null;
    selectedLocation.value = normalizeLocationPayload(profileSource.value);

    if (isTeacher.value) {
      const resumeRows = Array.isArray(resumeRes) ? resumeRes : resumeRes?.results || [];
      resumeSource.value = resumeRows[0] || null;
    }

    if (selectedLocation.value) {
      locationStatusMessage.value = "已带出你的默认发帖位置，你也可以重新获取或搜索新地点。";
    }
  } catch (error) {
    profileSource.value = profileSource.value || null;
    resumeSource.value = resumeSource.value || null;
  }
}

async function useCurrentLocation() {
  if (!(await ensurePrivacyConsent("location"))) {
    locationStatusMessage.value = "\u4f60\u672a\u540c\u610f\u4f4d\u7f6e\u6388\u6743\uff0c\u5df2\u53d6\u6d88\u5b9a\u4f4d\u3002";
    triggerHaptic("warning");
    return;
  }

  locatingCurrentPosition.value = true;
  locationStatusMessage.value = "正在请求定位权限并获取当前位置...";

  try {
    await authorizeLocation();
    const coordinates = await getCurrentCoordinates();
    const payload = await reverseGeocodeLocation(coordinates);
    selectedLocation.value = normalizeLocationPayload(payload);
    locationCandidates.value = [];
    locationKeyword.value = "";
    locationStatusMessage.value = "已使用当前位置生成详细地址。";
    triggerHaptic("success");
  } catch (error) {
    locationStatusMessage.value = "定位未完成，请改用手动搜索地点。";
    triggerHaptic("warning");
    uni.showToast({ title: error.message || "获取定位失败", icon: "none" });
  } finally {
    locatingCurrentPosition.value = false;
  }
}

async function searchLocationCandidates() {
  if (!(await ensurePrivacyConsent("location"))) {
    locationStatusMessage.value = "\u4f60\u672a\u540c\u610f\u4f4d\u7f6e\u6388\u6743\uff0c\u5df2\u53d6\u6d88\u5730\u70b9\u641c\u7d22\u3002";
    triggerHaptic("warning");
    return;
  }

  const keyword = locationKeyword.value.trim();
  if (!keyword) {
    uni.showToast({ title: "请输入要搜索的地点", icon: "none" });
    return;
  }

  if (searchCooldownTimer) {
    clearTimeout(searchCooldownTimer);
    searchCooldownTimer = null;
  }

  searchingLocations.value = true;
  locationStatusMessage.value = "正在搜索地点...";
  try {
    const params = {
      keyword,
      latitude: selectedLocation.value?.latitude,
      longitude: selectedLocation.value?.longitude,
    };
    const rows = await searchLocations(params);
    locationCandidates.value = Array.isArray(rows) ? rows.map(normalizeLocationPayload).filter(Boolean) : [];
    locationStatusMessage.value = locationCandidates.value.length
      ? "请选择一个最贴近实际的位置。"
      : "没有找到合适的地点，请尝试更具体的关键词。";
  } catch (error) {
    locationCandidates.value = [];
    locationStatusMessage.value = "";
    uni.showToast({ title: error.message || "地点搜索失败", icon: "none" });
  } finally {
    searchingLocations.value = false;
  }
}

function selectLocationCandidate(item) {
  selectedLocation.value = normalizeLocationPayload(item);
  locationCandidates.value = [];
  locationStatusMessage.value = "已切换到你选择的搜索地点。";
  triggerHaptic("success");
}

function clearSelectedLocation() {
  selectedLocation.value = null;
  locationCandidates.value = [];
  locationStatusMessage.value = "已清空位置，请重新获取当前位置或手动搜索地点。";
}

function normalizeLocationPayload(raw) {
  if (!raw) return null;

  const latitude = Number(raw?.location?.latitude ?? raw?.latitude);
  const longitude = Number(raw?.location?.longitude ?? raw?.longitude);
  if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) return null;

  const text = String(raw.location_text || raw.text || "").trim();
  const poiName = String(raw.location_poi_name || raw.poi_name || "").trim();
  const address = String(raw.location_address || raw.address || "").trim();

  return {
    latitude,
    longitude,
    text: text || poiName || address,
    poi_name: poiName,
    address: address || text || poiName,
    source: String(raw.location_source || raw.source || "search").trim() || "search",
    provider: String(raw.location_provider || raw.provider || "tencent").trim() || "tencent",
  };
}

function authorizeLocation() {
  return new Promise((resolve, reject) => {
    uni.authorize({
      scope: "scope.userLocation",
      success: () => resolve(),
      fail: () => reject(new Error("定位权限未开启，请改用手动搜索地点")),
    });
  });
}

function getCurrentCoordinates() {
  return new Promise((resolve, reject) => {
    uni.getLocation({
      type: "gcj02",
      success: (res) => {
        resolve({
          latitude: res.latitude,
          longitude: res.longitude,
        });
      },
      fail: () => reject(new Error("没有拿到当前位置")),
    });
  });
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
.location-search-input {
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
.textarea-field--focused {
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
  background:
    linear-gradient(145deg, rgba(245, 241, 253, 0.96), rgba(255, 255, 255, 0.98));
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

.location-badge--current {
  background: var(--brand-surface-strong);
  color: var(--brand-primary-deep);
}

.location-badge--search {
  background: #ecfeff;
  color: #0f766e;
}

.selected-location-shell,
.selected-location-empty {
  margin-top: 20rpx;
  border-radius: 24rpx;
  overflow: hidden;
  background: #ffffff;
  border: 1rpx solid rgba(226, 232, 240, 0.9);
}

.selected-location-copy {
  padding: 22rpx 22rpx 18rpx;
}

.selected-location-poi {
  display: block;
  font-size: 28rpx;
  font-weight: 700;
  color: #24104f;
}

.selected-location-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  color: var(--brand-primary-deep);
}

.selected-location-address {
  display: block;
  margin-top: 10rpx;
  font-size: 23rpx;
  line-height: 1.7;
  color: #64748b;
}

.selected-location-map {
  width: 100%;
  height: 220rpx;
}

.selected-location-empty {
  padding: 24rpx 22rpx;
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.92), rgba(248, 250, 252, 0.98));
}

.selected-location-empty-title {
  display: block;
  font-size: 26rpx;
  font-weight: 700;
  color: #2e1065;
}

.selected-location-empty-text {
  display: block;
  margin-top: 10rpx;
  font-size: 23rpx;
  line-height: 1.7;
  color: #64748b;
}

.location-actions {
  display: flex;
  gap: 14rpx;
  margin-top: 18rpx;
}

.location-action-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 84rpx;
  border-radius: 18rpx;
  font-size: 26rpx;
}

.location-action-btn.primary {
  background: linear-gradient(135deg, var(--brand-primary-strong), var(--brand-primary));
  color: #ffffff;
}

.location-action-btn.ghost {
  background: var(--brand-surface);
  color: var(--brand-primary-deep);
}

.location-search-shell {
  display: flex;
  gap: 12rpx;
  margin-top: 18rpx;
}

.location-search-input {
  flex: 1;
}

.location-search-btn {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 172rpx;
  border-radius: 18rpx;
  background: #24104f;
  color: #ffffff;
  font-size: 24rpx;
}

.location-status {
  display: block;
  margin-top: 16rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #7c6f98;
}

.location-result-list {
  display: flex;
  flex-direction: column;
  gap: 12rpx;
  margin-top: 18rpx;
}

.location-result-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18rpx;
  padding: 20rpx 22rpx;
  border-radius: 20rpx;
  background: rgba(255, 255, 255, 0.94);
  border: 1rpx solid rgba(226, 232, 240, 0.9);
}

.location-result-copy {
  flex: 1;
}

.location-result-poi {
  display: block;
  font-size: 25rpx;
  font-weight: 700;
  color: #24104f;
}

.location-result-text {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: var(--brand-primary-deep);
}

.location-result-address {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #64748b;
}

.location-result-arrow {
  flex-shrink: 0;
  font-size: 23rpx;
  color: var(--brand-primary-strong);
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
