<template>
  <AppLoadingScreen
    v-if="!sessionReady"
    message="加载中..."
    subtitle="把温暖先唱给你听"
  />

  <view v-else class="page">
    <view class="hero feedback-card">
      <view class="avatar">{{ userName.slice(0, 1) }}</view>
      <view class="hero-copy">
        <text class="username">{{ userName }}</text>
        <text class="subtitle">{{ isAuthenticated ? roleLabel : "游客模式" }}</text>
      </view>
      <view v-if="isAuthenticated && isEmployer" class="identity-switch">
        <button
          v-for="item in employerIdentityOptions"
          :key="item.value"
          class="identity-option feedback-button"
          :class="{ 'identity-option--active': editForm.employer_identity === item.value }"
          :disabled="saving"
          hover-class="none"
          @click="selectEmployerIdentity(item.value)"
        >
          {{ item.label }}
        </button>
      </view>
    </view>

    <view v-if="!isAuthenticated" class="card feedback-card">
      <text class="card-title">游客视角</text>
      <text class="hint-text">
        未登录时可以查看平台说明，但不能查看真实信息、搜索结果、收藏、合作记录或消息。
      </text>
      <button class="primary-btn feedback-button" @click="goLogin">选择身份并登录</button>
    </view>

    <template v-else>
      <view
        class="card profile-card feedback-card"
        :class="{ 'is-pending': saving || profileRefreshing, 'is-disabled': saving, 'profile-card--editing': focusedField }"
      >
        <view class="card-head">
          <text class="card-title">{{ isTeacher ? "老师基础资料" : `${employerDisplayLabel}基础资料` }}</text>
          <view class="card-head-actions">
            <text v-if="saving" class="save-status">资料保存中...</text>
            <text v-else-if="profileRefreshing" class="save-status subtle">正在同步最新资料...</text>
            <button
              v-if="isTeacher"
              class="refresh-btn feedback-button"
              :class="{ 'is-loading': profileRefreshing, 'is-disabled': saving || profileRefreshing }"
              :disabled="saving || profileRefreshing"
              @click="refreshProfileFields"
            >
              ↻
            </button>
          </view>
        </view>

        <view class="field">
          <text class="label">真实姓名</text>
          <view class="name-row">
            <input
              v-model="editForm.real_name_family"
              :class="['input', 'name-input', { 'input--focused': focusedField === 'real_name_family' }]"
              :disabled="saving"
              :placeholder="profileRefreshing ? '' : '姓'"
              placeholder-style="color:#94a3b8;"
              :cursor-spacing="32"
              :adjust-position="true"
              @input="syncRealName"
              @focus="setFocusedField('real_name_family')"
              @blur="clearFocusedField"
            />
            <input
              v-model="editForm.real_name_given"
              :class="['input', 'name-input', { 'input--focused': focusedField === 'real_name_given' }]"
              :disabled="saving"
              :placeholder="profileRefreshing ? '' : '名'"
              placeholder-style="color:#94a3b8;"
              :cursor-spacing="32"
              :adjust-position="true"
              @input="syncRealName"
              @focus="setFocusedField('real_name_given')"
              @blur="clearFocusedField"
            />
          </view>
        </view>

        <view class="field">
          <text class="label">地址</text>
          <picker
            mode="multiSelector"
            :range="regionPickerColumns"
            :value="regionPickerValue"
            :disabled="saving"
            @columnchange="onRegionColumnChange"
            @change="onRegionChange"
            @cancel="clearFocusedField"
          >
            <view
              :class="[
                'input',
                'region-picker-input',
                { 'input-placeholder': !addressText, 'input--focused': focusedField === 'location' },
              ]"
              @tap="setFocusedField('location')"
            >
              <text>{{ addressText || (profileRefreshing ? "" : "请选择省 / 市 / 区县") }}</text>
              <text class="region-picker-arrow">⌄</text>
            </view>
          </picker>
          <input
            v-model="editForm.location_street"
            :class="['input', 'region-input', { 'input--focused': focusedField === 'location_street' }]"
            :disabled="saving"
            placeholder="补充详细地址，例如：万象天地附近"
            placeholder-style="color:#94a3b8;"
            :cursor-spacing="32"
            :adjust-position="true"
            @input="syncLocationText"
            @focus="setFocusedField('location_street')"
            @blur="clearFocusedField"
          />
        </view>

        <template v-if="isEmployer">
          <view class="field">
            <text class="label">学生年级</text>
            <picker
              :range="studentGradeOptions"
              :value="studentGradeIndex"
              :disabled="saving"
              @change="onStudentGradeChange"
              @cancel="clearFocusedField"
            >
              <view
                :class="[
                  'input',
                  'region-picker-input',
                  { 'input-placeholder': !editForm.employer_student_grade, 'input--focused': focusedField === 'employer_student_grade' },
                ]"
                @tap="setFocusedField('employer_student_grade')"
              >
                <text>{{ editForm.employer_student_grade || "请选择学生年级" }}</text>
                <text class="region-picker-arrow">⌄</text>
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
              @cancel="clearFocusedField"
            >
              <view
                :class="[
                  'input',
                  'region-picker-input',
                  { 'input-placeholder': !editForm.employer_target_subject, 'input--focused': focusedField === 'employer_target_subject' },
                ]"
                @tap="setFocusedField('employer_target_subject')"
              >
                <text>{{ editForm.employer_target_subject || "请选择目标学科" }}</text>
                <text class="region-picker-arrow">⌄</text>
              </view>
            </picker>
            <input
              v-else
              v-model="editForm.employer_target_subject"
              :class="['input', { 'input--focused': focusedField === 'employer_target_subject' }]"
              :disabled="saving"
              placeholder="请填写目标学科"
              placeholder-style="color:#94a3b8;"
              :cursor-spacing="32"
              :adjust-position="true"
              @focus="setFocusedField('employer_target_subject')"
              @blur="clearFocusedField"
            />
          </view>

          <view class="field">
            <text class="label">需求说明</text>
            <textarea
              v-model="editForm.employer_requirements"
              :class="['input', 'textarea', { 'input--focused': focusedField === 'employer_requirements' }]"
              :disabled="saving"
              placeholder="请补充目标、时间安排、上课方式等"
              placeholder-style="color:#94a3b8;"
              :cursor-spacing="40"
              :adjust-position="true"
              @focus="setFocusedField('employer_requirements')"
              @blur="clearFocusedField"
            />
          </view>
        </template>

        <button
          class="primary-btn feedback-button save-btn"
          :class="{ 'is-pending': saving, 'is-disabled': saving }"
          :disabled="saving"
          @click="saveProfile"
        >
          {{ saving ? "保存中..." : "保存资料" }}
        </button>
      </view>

      <view v-if="summaryLoading" class="summary-grid">
        <view v-for="n in 4" :key="`summary-${n}`" class="summary-card feedback-card feedback-skeleton">
          <view class="summary-skeleton-value feedback-skeleton-block"></view>
          <view class="summary-skeleton-label feedback-skeleton-block"></view>
        </view>
      </view>

      <view v-else class="summary-grid">
        <view class="summary-card feedback-card">
          <text class="summary-value">{{ completedOrderText }}</text>
          <text class="summary-label">完成订单</text>
        </view>
        <view class="summary-card feedback-card">
          <text class="summary-value">{{ failedOrderText }}</text>
          <text class="summary-label">失败订单</text>
        </view>
        <view class="summary-card feedback-card">
          <text class="summary-value small">{{ successRateText }}</text>
          <text class="summary-label">成交率</text>
        </view>
        <view class="summary-card summary-card--link feedback-card feedback-button" @click="openMyReviews">
          <text class="summary-value small">{{ verifiedReviewText }}</text>
          <text class="summary-label">有效评价</text>
        </view>
      </view>

      <view v-if="missingFieldsText" class="hint-card feedback-card">
        <text class="hint-title">发布前还需要完善资料</text>
        <text class="hint-text">{{ missingFieldsText }}</text>
      </view>

      <view v-if="showFreezeCard" class="risk-card feedback-card">
        <text class="risk-title">{{ isTemporarilyFrozen ? "老师账号冻结中" : "老师风控提醒" }}</text>
        <text class="risk-text">当前连续失败次数：{{ teacherFailureStreak }} 次</text>
        <text v-if="isTemporarilyFrozen" class="risk-text">冻结截止时间：{{ freezeUntilText }}</text>
        <text class="risk-text">{{ freezeReasonText }}</text>
        <text class="risk-text">完成一单即可清零，不影响你继续处理已有订单。</text>
      </view>

      <view class="card menu-card feedback-card">
        <button
          v-for="item in menuItems"
          :key="item.label"
          class="menu-item feedback-button"
          hover-class="none"
          @click="onMenu(item.url)"
        >
          <view class="menu-copy">
            <text class="menu-label">{{ item.label }}</text>
            <text class="menu-desc">{{ item.desc }}</text>
          </view>
          <view v-if="item.showDot" class="menu-dot"></view>
          <text class="menu-arrow">›</text>
        </button>
      </view>

      <button class="danger-btn feedback-button" @click="logout">退出登录</button>
    </template>
  </view>
</template>

<script>
import AppLoadingScreen from "../../components/AppLoadingScreen.vue";
import { listFavorites, getMessageStats } from "../../api/interactions";
import { listMyPosts } from "../../api/posts";
import { getMyProfile, getMyResume, upsertMyProfile } from "../../api/profiles";
import { listMatchOrders } from "../../api/transactions";
import { API_BASE_URL, APP_ENV } from "../../config";
import { useSessionStore } from "../../store/session";
import {
  EMPLOYER_IDENTITY_OPTIONS,
  getEmployerDisplayLabel,
  getEmployerNameSuffix,
  getEmployerRoleLabel,
} from "../../utils/employer-identity";
import { triggerHaptic } from "../../utils/haptics";
import { getOrderNoticeUserKey, hasUnreadOrders as checkHasUnreadOrders } from "../../utils/order-notice";
import { buildRegionText, getCityOptions, getDistrictOptions, getProvinceOptions } from "../../utils/region-picker";

const session = useSessionStore();
const COMPOUND_SURNAMES = ["欧阳", "司马", "诸葛", "上官", "夏侯", "慕容"];
const EVENT_TOKEN_RE = /^e[0-9a-f]+_[0-9a-f]+$/i;
const STUDENT_GRADE_OPTIONS = [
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
const PRIMARY_SUBJECT_OPTIONS = ["语文", "数学", "英语", "科学"];
const JUNIOR_SUBJECT_OPTIONS = ["语文", "数学", "英语", "物理", "化学", "生物", "历史", "政治", "地理"];
const SENIOR_SUBJECT_OPTIONS = [...JUNIOR_SUBJECT_OPTIONS, "技术"];

function cleanText(value) {
  const text = String(value ?? "").trim();
  if (!text || text === "false" || text === "true" || EVENT_TOKEN_RE.test(text)) return "";
  return text;
}

function safeCount(value) {
  const number = Number(value);
  return Number.isFinite(number) && number > 0 ? Math.floor(number) : 0;
}

function getFamilyName(name) {
  const text = cleanText(name);
  if (!text) return "";
  return COMPOUND_SURNAMES.find((item) => text.startsWith(item)) || text.slice(0, 1);
}

export default {
  components: {
    AppLoadingScreen,
  },
  data() {
    return {
      saving: false,
      profileRefreshing: false,
      summaryLoading: false,
      focusedField: "",
      editForm: {
        real_name: "",
        real_name_family: "",
        real_name_given: "",
        gender: "",
        location_province: "",
        location_city: "",
        location_district: "",
        location_street: "",
        location_subway_station: "",
        location_subway_line: "",
        location_text: "",
        employer_identity: "",
        employer_student_grade: "",
        employer_target_subject: "",
        employer_requirements: "",
      },
      summary: {
        posts: 0,
        favorites: 0,
        orders: 0,
        unreadMessages: 0,
      },
      hasUnreadOrders: false,
      regionPickerColumns: [[], [], []],
      regionPickerValue: [0, 0, 0],
      studentGradeOptions: STUDENT_GRADE_OPTIONS,
      employerIdentityOptions: EMPLOYER_IDENTITY_OPTIONS,
    };
  },
  computed: {
    sessionReady() {
      return session.state.initialized;
    },
    isAuthenticated() {
      return session.state.isAuthenticated;
    },
    role() {
      return cleanText(session.state.role || this.me.role);
    },
    isTeacher() {
      return this.role === "teacher";
    },
    isEmployer() {
      return this.role === "employer";
    },
    me() {
      return session.state.me || {};
    },
    roleLabel() {
      return this.isTeacher ? "老师身份" : getEmployerRoleLabel(this.editForm.employer_identity);
    },
    employerDisplayLabel() {
      return getEmployerDisplayLabel(this.editForm.employer_identity);
    },
    userName() {
      const familyName = getFamilyName(this.me.real_name);
      if (this.isTeacher && familyName) {
        return `${familyName}老师`;
      }
      const employerSuffix = getEmployerNameSuffix(this.editForm.employer_identity);
      if (this.isEmployer && familyName && employerSuffix) {
        return `${familyName}${employerSuffix}`;
      }
      return cleanText(this.me.nickname) || cleanText(this.me.username) || cleanText(this.me.phone) || "游客";
    },
    completionStatusText() {
      return session.state.isProfileComplete ? "已完成" : "待完善";
    },
    successRateText() {
      return `${safeCount(this.me.success_rate)}%`;
    },
    summaryPostsText() {
      return safeCount(this.summary.posts);
    },
    summaryFavoritesText() {
      return safeCount(this.summary.favorites);
    },
    completedOrderText() {
      return safeCount(this.me.completed_order_count);
    },
    failedOrderText() {
      return safeCount(this.me.cancel_or_fail_count);
    },
    verifiedReviewText() {
      return safeCount(this.me.verified_review_count);
    },
    addressText() {
      return this.editForm.location_text || this.buildAddressText();
    },
    studentGradeIndex() {
      return Math.max(this.studentGradeOptions.indexOf(this.editForm.employer_student_grade), 0);
    },
    targetSubjectOptions() {
      const grade = this.editForm.employer_student_grade;
      if (["一年级", "二年级", "三年级", "四年级", "五年级", "六年级"].includes(grade)) {
        return PRIMARY_SUBJECT_OPTIONS;
      }
      if (["初一", "初二", "初三"].includes(grade)) {
        return JUNIOR_SUBJECT_OPTIONS;
      }
      if (["高一", "高二", "高三"].includes(grade)) {
        return SENIOR_SUBJECT_OPTIONS;
      }
      return [];
    },
    targetSubjectIndex() {
      return Math.max(this.targetSubjectOptions.indexOf(this.editForm.employer_target_subject), 0);
    },
    missingFieldsText() {
      return (session.state.missingProfileFields || []).join("、");
    },
    teacherFailureStreak() {
      return safeCount(session.state.teacherFailureStreak);
    },
    isTemporarilyFrozen() {
      return !!session.state.isTemporarilyFrozen;
    },
    freezeUntilText() {
      if (!session.state.freezeUntil) return "未知";
      const date = new Date(session.state.freezeUntil);
      if (Number.isNaN(date.getTime())) return "未知";
      return date.toLocaleString("zh-CN");
    },
    freezeReasonText() {
      return session.state.freezeReason || "连续两次解锁联系方式后协商失败，会触发 7 天冻结。";
    },
    hapticsEnabled() {
      return session.state.hapticsEnabled;
    },
    showFreezeCard() {
      return this.isTeacher && (this.teacherFailureStreak > 0 || this.isTemporarilyFrozen);
    },
    menuItems() {
      const common = [
        { label: "我的帖子", desc: "管理自己发布的帖子", url: "/packageProfile/posts" },
        { label: "我的订单", desc: "管理联系记录、合作流程、评价和反馈", url: "/packageProfile/matches", showDot: this.hasUnreadOrders },
        { label: "我的收藏", desc: "查看收藏的帖子", url: "/packageProfile/favorites" },
        { label: "我的消息", desc: "查看系统消息和用户消息", url: "/packageProfile/messages" },
        { label: "邀请有奖", desc: "生成专属小程序码，查看推荐奖励", url: "/packageProfile/referrals" },
        { label: "我的优惠券", desc: "查看可用于信息服务费的优惠券", url: "/packageProfile/coupons" },
        { label: "设置与帮助", desc: "账号安全、通知管理、协议规则与客服", url: "/packageProfile/settings-help" },
      ];
      if (this.isTeacher) {
        common.splice(2, 0, { label: "我的简历", desc: "维护老师简历与学历认证", url: "/packageProfile/resume" });
      }
      return common;
    },
  },
  watch: {
    sessionReady(value) {
      if (value) {
        this.loadData();
      }
    },
  },
  created() {
    this.syncRegionPickerColumns();
  },
  onShow() {
    if (!this.sessionReady) return;
    this.loadData();
  },
  methods: {
    setFocusedField(field) {
      this.focusedField = field;
    },
    clearFocusedField() {
      this.focusedField = "";
    },
    syncFormFromSession() {
      this.editForm.real_name = cleanText(this.me.real_name);
      this.syncNamePartsFromRealName(this.editForm.real_name);
      this.editForm.gender = cleanText(this.me.gender);
      this.editForm.location_province = cleanText(this.me.location_province);
      this.editForm.location_city = cleanText(this.me.location_city);
      this.editForm.location_district = cleanText(this.me.location_district);
      this.editForm.location_street = cleanText(this.me.location_street);
      this.editForm.location_subway_station = cleanText(this.me.location_subway_station);
      this.editForm.location_subway_line = cleanText(this.me.location_subway_line);
      this.editForm.location_text = cleanText(this.me.location_text) || this.buildAddressText();
      this.editForm.employer_identity = cleanText(this.me.employer_identity);
      this.syncRegionPickerColumns(
        this.editForm.location_province,
        this.editForm.location_city,
        this.editForm.location_district,
      );
      this.editForm.employer_student_grade = cleanText(this.me.employer_student_grade);
      this.editForm.employer_target_subject = cleanText(this.me.employer_target_subject);
      this.editForm.employer_requirements = cleanText(this.me.employer_requirements);
      this.syncTargetSubjectForGrade();
    },
    syncRegionPickerColumns(provinceName = "", cityName = "", districtName = "") {
      const provinces = getProvinceOptions();
      const provinceIndex = Math.max(provinces.indexOf(provinceName), 0);
      const province = provinces[provinceIndex] || "";
      const cities = getCityOptions(province);
      const cityIndex = Math.max(cities.indexOf(cityName), 0);
      const city = cities[cityIndex] || "";
      const districts = getDistrictOptions(province, city);
      const districtIndex = Math.max(districts.indexOf(districtName), 0);

      this.regionPickerColumns = [provinces, cities, districts];
      this.regionPickerValue = [provinceIndex, cityIndex, districtIndex];
    },
    onRegionColumnChange(event) {
      const column = Number(event?.detail?.column || 0);
      const row = Number(event?.detail?.value || 0);
      const value = [...this.regionPickerValue];
      value[column] = row;

      if (column === 0) {
        const province = this.regionPickerColumns[0][row] || "";
        const cities = getCityOptions(province);
        const city = cities[0] || "";
        this.regionPickerColumns = [
          this.regionPickerColumns[0],
          cities,
          getDistrictOptions(province, city),
        ];
        this.regionPickerValue = [row, 0, 0];
        return;
      }

      if (column === 1) {
        const province = this.regionPickerColumns[0][value[0]] || "";
        const city = this.regionPickerColumns[1][row] || "";
        this.regionPickerColumns = [
          this.regionPickerColumns[0],
          this.regionPickerColumns[1],
          getDistrictOptions(province, city),
        ];
        this.regionPickerValue = [value[0], row, 0];
        return;
      }

      this.regionPickerValue = value;
    },
    onRegionChange(event) {
      const value = event?.detail?.value || this.regionPickerValue;
      const province = this.regionPickerColumns[0][value[0]] || "";
      const city = this.regionPickerColumns[1][value[1]] || "";
      const district = this.regionPickerColumns[2][value[2]] || "";

      this.regionPickerValue = value;
      this.editForm.location_province = province;
      this.editForm.location_city = city;
      this.editForm.location_district = district;
      this.syncLocationText();
      this.clearFocusedField();
    },
    syncLocationText() {
      this.editForm.location_text = this.buildAddressText();
    },
    buildAddressText() {
      return buildRegionText({
        province: this.editForm.location_province,
        city: this.editForm.location_city,
        district: this.editForm.location_district,
        location_text: this.editForm.location_street,
      });
    },
    syncTargetSubjectForGrade() {
      const options = this.targetSubjectOptions;
      if (options.length && !options.includes(this.editForm.employer_target_subject)) {
        this.editForm.employer_target_subject = options[0] || "";
      }
      if (!options.length && this.editForm.employer_student_grade !== "幼儿园") {
        this.editForm.employer_target_subject = "";
      }
    },
    onStudentGradeChange(event) {
      const index = Number(event?.detail?.value || 0);
      this.editForm.employer_student_grade = this.studentGradeOptions[index] || "";
      if (this.editForm.employer_student_grade === "幼儿园") {
        this.editForm.employer_target_subject = "";
      }
      this.syncTargetSubjectForGrade();
      this.clearFocusedField();
    },
    onTargetSubjectChange(event) {
      const index = Number(event?.detail?.value || 0);
      this.editForm.employer_target_subject = this.targetSubjectOptions[index] || "";
      this.clearFocusedField();
    },
    async selectEmployerIdentity(value) {
      if (this.editForm.employer_identity === value || this.saving) return;
      this.editForm.employer_identity = value;
      this.syncRealName();
      this.syncLocationText();
      triggerHaptic("tap");
      if (!this.isAuthenticated) return;

      this.saving = true;
      try {
        const result = await upsertMyProfile({
          real_name: this.editForm.real_name,
          location_province: this.editForm.location_province,
          location_city: this.editForm.location_city,
          location_district: this.editForm.location_district,
          location_street: this.editForm.location_street,
          location_subway_station: "",
          location_subway_line: "",
          location_text: this.editForm.location_text,
          employer_identity: value,
          employer_student_grade: this.editForm.employer_student_grade,
          employer_target_subject: this.editForm.employer_target_subject,
          employer_budget_note: "",
          employer_requirements: this.editForm.employer_requirements,
        });
        session.patchMe(result);
        await session.refreshMe(true);
        session.patchMe(result);
        this.syncFormFromSession();
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: "身份保存失败", icon: "none" });
      } finally {
        this.saving = false;
      }
    },
    syncNamePartsFromRealName(name) {
      const text = cleanText(name);
      const surname = getFamilyName(text);

      this.editForm.real_name_family = surname;
      this.editForm.real_name_given = text.slice(surname.length);
    },
    syncRealName() {
      this.editForm.real_name = [
        this.editForm.real_name_family,
        this.editForm.real_name_given,
      ].map(cleanText).join("");
    },
    async loadSummary() {
      this.summaryLoading = true;
      try {
        const tasks = [listMyPosts(), listFavorites(), getMessageStats(), listMatchOrders()];
        if (this.isTeacher) {
          tasks.push(getMyResume());
        }

        const [postRes, favoriteRes, messageStats, orderRes] = await Promise.all(tasks);
        const posts = Array.isArray(postRes) ? postRes : postRes.results || [];
        const favorites = Array.isArray(favoriteRes) ? favoriteRes : favoriteRes.results || [];
        const orders = Array.isArray(orderRes) ? orderRes : orderRes.results || [];

        this.summary = {
          posts: safeCount(posts.length),
          favorites: safeCount(favorites.length),
          orders: safeCount(orders.length),
          unreadMessages: safeCount(messageStats?.unread),
        };
        this.hasUnreadOrders = checkHasUnreadOrders(orders, getOrderNoticeUserKey(this.me));
      } catch (error) {
        // Keep the page usable even if one of the requests fails.
      } finally {
        this.summaryLoading = false;
      }
    },
    async loadData() {
      this.syncFormFromSession();
      if (!this.isAuthenticated) {
        this.hasUnreadOrders = false;
        return;
      }
      await this.refreshProfileFields({ silent: true });
      await this.loadSummary();
    },
    async refreshProfileFields({ silent = false } = {}) {
      if (!this.isAuthenticated) return;
      if (this.saving || this.profileRefreshing) return;

      this.profileRefreshing = true;
      try {
        await session.refreshMe(true);
        const profileRes = await getMyProfile();
        const rows = Array.isArray(profileRes) ? profileRes : profileRes.results || [];
        if (rows.length > 0) {
          session.patchMe(rows[0]);
        }
        this.syncFormFromSession();
        if (!silent) {
          uni.showToast({ title: "资料已刷新", icon: "success" });
        }
      } catch (error) {
        if (!silent) {
          uni.showToast({ title: "刷新失败", icon: "none" });
        }
      } finally {
        this.profileRefreshing = false;
      }
    },
    async saveProfile() {
      if (!this.isAuthenticated) {
        uni.showToast({ title: "请先登录", icon: "none" });
        return;
      }
      if (this.saving) return;

      this.saving = true;
      try {
        this.syncRealName();
        if (cleanText(this.editForm.location_street).length > 10) {
          uni.showToast({ title: "详细地址最多 10 个字", icon: "none" });
          return;
        }
        this.syncLocationText();
        const payload = {
          real_name: this.editForm.real_name,
          location_province: this.editForm.location_province,
          location_city: this.editForm.location_city,
          location_district: this.editForm.location_district,
          location_street: this.editForm.location_street,
          location_subway_station: "",
          location_subway_line: "",
          location_text: this.editForm.location_text,
          employer_identity: this.isEmployer ? this.editForm.employer_identity : "",
          employer_student_grade: this.isEmployer ? this.editForm.employer_student_grade : "",
          employer_target_subject: this.isEmployer ? this.editForm.employer_target_subject : "",
          employer_budget_note: "",
          employer_requirements: this.isEmployer ? this.editForm.employer_requirements : "",
        };
        console.log("[profile] saveProfile submit", {
          appEnv: APP_ENV,
          apiBaseUrl: API_BASE_URL,
          url: `${API_BASE_URL}/api/v1/user-profiles/me/`,
          method: "PATCH",
          userId: this.me.id,
          role: this.role,
          payload,
        });
        const result = await upsertMyProfile(payload);
        console.log("[profile] saveProfile success", result);
        session.patchMe(result);
        this.syncFormFromSession();
        this.refreshProfileFields({ silent: true });
        triggerHaptic("success");
        uni.showToast({ title: "保存成功", icon: "success" });
      } catch (error) {
        console.error("[profile] saveProfile failed", error);
        triggerHaptic("error");
        uni.showToast({
          title: error?.message ? `保存失败：${error.message}`.slice(0, 30) : "保存失败",
          icon: "none",
        });
      } finally {
        this.saving = false;
      }
    },
    onMenu(url) {
      triggerHaptic("tap");
      uni.navigateTo({ url });
    },
    openMyReviews() {
      if (!this.me.id) return;
      triggerHaptic("tap");
      uni.navigateTo({
        url: `/packageProfile/reviews?userId=${this.me.id}&title=${encodeURIComponent(this.userName)}`,
      });
    },
    onHapticsChange(event) {
      const enabled = !!event?.detail?.value;
      session.setHapticsEnabled(enabled);
      if (enabled) {
        triggerHaptic("success");
      }
      uni.showToast({
        title: enabled ? "已开启振动反馈" : "已关闭振动反馈",
        icon: "none",
      });
    },
    goLogin() {
      triggerHaptic("tap");
      uni.navigateTo({ url: "/pages/onboarding/identity" });
    },
    logout() {
      triggerHaptic("tap");
      session.logout();
      this.syncFormFromSession();
      uni.reLaunch({ url: "/pages/login/index" });
    },
  },
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background:
    radial-gradient(circle at 88% 0, rgba(var(--brand-primary-rgb), 0.06), rgba(var(--brand-primary-rgb), 0) 24%),
    linear-gradient(180deg, #faf8fe 0%, #f6f4fa 34%, #f6f4fa 100%);
}

.hero {
  display: flex;
  align-items: center;
  gap: 24rpx;
  padding: 32rpx;
  border-radius: 28rpx;
  background: #fbf9ff;
  color: #2e1065;
  border: 2rpx solid rgba(var(--brand-primary-rgb), 0.22);
  box-shadow: none !important;
}

.avatar {
  width: 120rpx;
  height: 120rpx;
  border-radius: 9999rpx;
  background: transparent;
  box-shadow: inset 0 0 0 2rpx rgba(var(--brand-primary-rgb), 0.25);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 42rpx;
  font-weight: 700;
}

.hero-copy {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 8rpx;
}

.identity-switch {
  display: flex;
  flex-direction: column;
  gap: 10rpx;
}

.identity-option {
  width: 112rpx;
  min-height: 52rpx;
  padding: 0 18rpx;
  border-radius: 9999rpx;
  border: 2rpx solid rgba(var(--brand-primary-rgb), 0.2);
  background: #ffffff;
  color: var(--brand-primary-deep);
  font-size: 24rpx;
  font-weight: 600;
  line-height: 52rpx;
}

.identity-option::after {
  border: none;
}

.identity-option--active {
  border-color: var(--brand-primary-strong);
  background: rgba(var(--brand-primary-rgb), 0.12);
  color: var(--brand-primary-strong);
}

.username {
  font-size: 36rpx;
  font-weight: 700;
}

.subtitle {
  font-size: 24rpx;
  color: rgba(46, 16, 101, 0.68);
}

.card,
.hint-card {
  margin-top: 24rpx;
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
}

.profile-card {
  transition: opacity 160ms ease, box-shadow 160ms ease, border-color 160ms ease;
}

.profile-card--editing {
  border-left: 6rpx solid var(--brand-primary-strong);
  box-shadow:
    inset 0 0 0 1rpx rgba(var(--brand-primary-rgb), 0.14),
    var(--feedback-shadow-rest);
}

.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-bottom: 16rpx;
}

.card-head-actions {
  display: flex;
  align-items: center;
  gap: 12rpx;
}

.save-status {
  padding: 10rpx 16rpx;
  border-radius: 9999rpx;
  background: rgba(var(--brand-primary-rgb), 0.12);
  color: var(--brand-primary-deep);
  font-size: 22rpx;
  font-weight: 600;
}

.save-status.subtle {
  background: rgba(var(--brand-primary-rgb), 0.06);
  color: #8a7ca5;
}

.risk-card {
  margin-top: 24rpx;
  padding: 28rpx;
  border-radius: 24rpx;
  background: #fff7ed;
}

.card-title {
  display: block;
  font-size: 30rpx;
  font-weight: 600;
  color: #2e1065;
}

.field {
  margin-bottom: 20rpx;
}

.label {
  display: block;
  margin-bottom: 10rpx;
  font-size: 24rpx;
  color: var(--brand-primary-deep);
}

.input {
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
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease,
    background 0.2s ease;
}

.name-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14rpx;
}

.name-input {
  min-width: 0;
}

.input--focused {
  border-color: var(--brand-primary-strong);
  background: #fdfbff;
  box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12);
}

.input-placeholder {
  color: #94a3b8;
}

.region-picker-input {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.region-picker-arrow {
  flex-shrink: 0;
  margin-left: 18rpx;
  color: #94a3b8;
  font-size: 28rpx;
  line-height: 1;
}

.textarea {
  min-height: 180rpx;
  padding-top: 24rpx;
}

.region-input {
  margin-top: 12rpx;
}

.save-btn {
  margin-top: 12rpx;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16rpx;
  margin-top: 24rpx;
}

.summary-card {
  position: relative;
  padding: 28rpx 24rpx;
  border-radius: 24rpx;
  background: #ffffff;
}

.summary-card--link::after {
  content: "";
  position: absolute;
  right: 22rpx;
  top: 28rpx;
  width: 12rpx;
  height: 12rpx;
  border-top: 3rpx solid rgba(var(--brand-primary-rgb), 0.42);
  border-right: 3rpx solid rgba(var(--brand-primary-rgb), 0.42);
  transform: rotate(45deg);
}

.summary-value {
  display: block;
  font-size: 32rpx;
  font-weight: 700;
  color: var(--brand-primary-strong);
}

.summary-value.small {
  font-size: 28rpx;
}

.summary-label {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  color: #6b7280;
}

.summary-skeleton-value {
  width: 48%;
  height: 46rpx;
  border-radius: 18rpx;
  background: transparent !important;
  border: 1rpx solid rgba(var(--brand-primary-rgb), 0.22) !important;
  box-shadow: none !important;
}

.summary-skeleton-label {
  width: 64%;
  height: 28rpx;
  margin-top: 18rpx;
  border-radius: 18rpx;
  background: transparent !important;
  border: 1rpx solid rgba(var(--brand-primary-rgb), 0.22) !important;
  box-shadow: none !important;
}

.hint-title {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
  color: #7c2d12;
}

.hint-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: #9a3412;
}

.risk-title {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
  color: #9a3412;
}

.risk-text {
  display: block;
  margin-top: 10rpx;
  font-size: 24rpx;
  line-height: 1.6;
  color: #c2410c;
}

.menu-card {
  padding: 8rpx 28rpx;
}

.settings-card {
  margin-top: 24rpx;
}

.setting-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20rpx;
}

.setting-copy {
  flex: 1;
  min-width: 0;
}

.setting-title {
  display: block;
  font-size: 28rpx;
  font-weight: 600;
  color: #2e1065;
}

.setting-desc {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  line-height: 1.6;
  color: #6b7280;
}

.menu-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 24rpx 0;
  border-bottom: 1rpx solid rgba(var(--brand-primary-rgb), 0.14);
  text-align: left;
}

.menu-item:last-child {
  border-bottom: none;
}

.menu-item:active,
.menu-item.button-hover {
  transform: none !important;
  opacity: 1 !important;
  box-shadow: none !important;
  background: transparent !important;
}

.menu-copy {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

.menu-label {
  display: block;
  font-size: 28rpx;
  color: #2e1065;
  text-align: left;
}

.menu-desc {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #6b7280;
  text-align: left;
}

.menu-dot {
  flex-shrink: 0;
  width: 16rpx;
  height: 16rpx;
  margin-right: 12rpx;
  border-radius: 50%;
  background: #ef4444;
  box-shadow: 0 0 0 4rpx rgba(255, 255, 255, 0.92);
}

.menu-arrow {
  flex-shrink: 0;
  width: 40rpx;
  text-align: right;
  font-size: 34rpx;
  line-height: 1;
  color: rgba(var(--brand-primary-rgb), 0.72);
}

.primary-btn,
.danger-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  margin-top: 24rpx;
  padding: 24rpx;
  border-radius: 18rpx;
  font-size: 28rpx;
}

.primary-btn {
  background: var(--brand-gradient);
  color: #fff;
  box-shadow: 0 12rpx 26rpx rgba(126, 105, 171, 0.16);
}

.danger-btn {
  background: #fff1f2;
  color: #be123c;
  border: 2rpx solid #fecdd3;
}
.refresh-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 56rpx;
  height: 56rpx;
  min-width: 56rpx;
  padding: 0;
  border-radius: 9999rpx;
  border: 2rpx solid rgba(var(--brand-primary-rgb), 0.2);
  background: #ffffff;
  color: #4b5563;
  font-size: 34rpx;
  line-height: 1;
  font-weight: 500;
}

.refresh-btn.is-loading {
  opacity: 0.7;
}

.refresh-btn.is-disabled {
  opacity: 0.45;
}
</style>
