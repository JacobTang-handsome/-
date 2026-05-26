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
        class="card profile-card feedback-card feedback-card--static"
        :class="{ 'is-pending': saving || profileRefreshing, 'is-disabled': saving }"
      >
        <view class="card-head">
          <text class="card-title">{{ role === "teacher" ? "老师基础资料" : "家长/学生基础资料" }}</text>
          <view class="card-head-actions">
            <text v-if="saving" class="save-status">资料保存中...</text>
            <text v-else-if="profileRefreshing" class="save-status subtle">正在同步最新资料...</text>
            <button
              v-if="role === 'teacher'"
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
          <input
            v-model="editForm.real_name"
            :class="['input', { 'input--focused': focusedField === 'real_name' }]"
            :disabled="saving"
            :placeholder="profileRefreshing ? '' : '请输入真实姓名'"
            placeholder-style="color:#94a3b8;"
            :cursor-spacing="32"
            :adjust-position="true"
            @focus="setFocusedField('real_name')"
            @blur="clearFocusedField"
          />
        </view>

        <view class="field">
          <text class="label">所在地区</text>
          <input
            v-model="editForm.location_province"
            :class="['input', { 'input--focused': focusedField === 'location_province' }]"
            :disabled="saving"
            :placeholder="profileRefreshing ? '' : '省份，例如：广东省'"
            placeholder-style="color:#94a3b8;"
            @focus="setFocusedField('location_province')"
            @blur="clearFocusedField"
          />
          <input
            v-model="editForm.location_city"
            class="input region-input"
            :disabled="saving"
            placeholder="城市，例如：深圳市"
            placeholder-style="color:#94a3b8;"
          />
          <input
            v-model="editForm.location_district"
            class="input region-input"
            :disabled="saving"
            placeholder="区县，例如：南山区"
            placeholder-style="color:#94a3b8;"
          />
          <input
            v-model="editForm.location_street"
            class="input region-input"
            :disabled="saving"
            placeholder="街道（可选）"
            placeholder-style="color:#94a3b8;"
          />
          <input
            v-model="editForm.location_subway_station"
            class="input region-input"
            :disabled="saving"
            placeholder="地铁站（可选）"
            placeholder-style="color:#94a3b8;"
          />
          <input
            v-model="editForm.location_subway_line"
            class="input region-input"
            :disabled="saving"
            placeholder="地铁线（可选）"
            placeholder-style="color:#94a3b8;"
          />
          <input
            v-model="editForm.location_text"
            class="input region-input"
            :disabled="saving"
            placeholder="详细地点描述，例如：万象天地附近"
            placeholder-style="color:#94a3b8;"
          />
        </view>

        <template v-if="role === 'employer'">
          <view class="field">
            <text class="label">学生年级</text>
            <input
              v-model="editForm.employer_student_grade"
              :class="['input', { 'input--focused': focusedField === 'employer_student_grade' }]"
              :disabled="saving"
              placeholder="例如：初二 / 大一"
              placeholder-style="color:#94a3b8;"
              :cursor-spacing="32"
              :adjust-position="true"
              @focus="setFocusedField('employer_student_grade')"
              @blur="clearFocusedField"
            />
          </view>

          <view class="field">
            <text class="label">目标学科</text>
            <input
              v-model="editForm.employer_target_subject"
              :class="['input', { 'input--focused': focusedField === 'employer_target_subject' }]"
              :disabled="saving"
              placeholder="例如：数学、英语"
              placeholder-style="color:#94a3b8;"
              :cursor-spacing="32"
              :adjust-position="true"
              @focus="setFocusedField('employer_target_subject')"
              @blur="clearFocusedField"
            />
          </view>

          <view class="field">
            <text class="label">预算说明</text>
            <input
              v-model="editForm.employer_budget_note"
              :class="['input', { 'input--focused': focusedField === 'employer_budget_note' }]"
              :disabled="saving"
              placeholder="例如：每小时 150 元"
              placeholder-style="color:#94a3b8;"
              :cursor-spacing="32"
              :adjust-position="true"
              @focus="setFocusedField('employer_budget_note')"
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
        <view v-for="n in 6" :key="`summary-${n}`" class="summary-card feedback-card feedback-skeleton">
          <view class="summary-skeleton-value feedback-skeleton-block"></view>
          <view class="summary-skeleton-label feedback-skeleton-block"></view>
        </view>
      </view>

      <view v-else class="summary-grid">
        <view class="summary-card feedback-card">
          <text class="summary-value">{{ summary.posts }}</text>
          <text class="summary-label">我的帖子</text>
        </view>
        <view class="summary-card feedback-card">
          <text class="summary-value">{{ summary.favorites }}</text>
          <text class="summary-label">我的收藏</text>
        </view>
        <view class="summary-card feedback-card">
          <text class="summary-value">{{ me.completed_order_count || 0 }}</text>
          <text class="summary-label">完成订单</text>
        </view>
        <view class="summary-card feedback-card">
          <text class="summary-value">{{ me.cancel_or_fail_count || 0 }}</text>
          <text class="summary-label">失败订单</text>
        </view>
        <view class="summary-card feedback-card">
          <text class="summary-value small">{{ successRateText }}</text>
          <text class="summary-label">成交率</text>
        </view>
        <view class="summary-card summary-card--link feedback-card feedback-button" @click="openMyReviews">
          <text class="summary-value small">{{ me.verified_review_count || 0 }}</text>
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
          <view>
            <text class="menu-label">{{ item.label }}</text>
            <text class="menu-desc">{{ item.desc }}</text>
          </view>
          <text class="menu-arrow">›</text>
        </button>
      </view>

      <view class="card settings-card feedback-card">
        <view class="setting-row">
          <view class="setting-copy">
            <text class="setting-title">微信振动反馈</text>
            <text class="setting-desc">仅在微信小程序的明确交互中触发，可随时关闭。</text>
          </view>
          <switch
            color="#9d81e0"
            :checked="hapticsEnabled"
            @change="onHapticsChange"
          />
        </view>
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
import { useSessionStore } from "../../store/session";
import { triggerHaptic } from "../../utils/haptics";

const session = useSessionStore();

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
        location_province: "",
        location_city: "",
        location_district: "",
        location_street: "",
        location_subway_station: "",
        location_subway_line: "",
        location_text: "",
        employer_student_grade: "",
        employer_target_subject: "",
        employer_budget_note: "",
        employer_requirements: "",
      },
      summary: {
        posts: 0,
        favorites: 0,
        orders: 0,
        unreadMessages: 0,
      },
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
      return session.state.role;
    },
    me() {
      return session.state.me || {};
    },
    roleLabel() {
      return this.role === "teacher" ? "老师身份" : "家长/学生身份";
    },
    userName() {
      return this.me.nickname || this.me.username || this.me.phone || "游客";
    },
    completionStatusText() {
      return session.state.isProfileComplete ? "已完成" : "待完善";
    },
    successRateText() {
      return `${Number(this.me.success_rate || 0).toFixed(0)}%`;
    },
    missingFieldsText() {
      return (session.state.missingProfileFields || []).join("、");
    },
    teacherFailureStreak() {
      return Number(session.state.teacherFailureStreak || 0);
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
      return this.role === "teacher" && (this.teacherFailureStreak > 0 || this.isTemporarilyFrozen);
    },
    menuItems() {
      const common = [
        { label: "我的帖子", desc: "管理自己发布的帖子", url: "/packageProfile/posts" },
        { label: "我的收藏", desc: "查看收藏的帖子", url: "/packageProfile/favorites" },
        { label: "我的消息", desc: "查看系统消息和用户消息", url: "/packageProfile/messages" },
        { label: "合作进度", desc: "管理联系记录、合作流程、评价和反馈", url: "/packageProfile/matches" },
        { label: "邀请有奖", desc: "生成专属小程序码，查看推荐奖励", url: "/packageProfile/referrals" },
      ];
      if (this.role === "teacher") {
        common.splice(1, 0, { label: "我的简历", desc: "维护老师简历与学历认证", url: "/packageProfile/resume" });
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
      this.editForm.real_name = this.me.real_name || "";
      this.editForm.location_province = this.me.location_province || "";
      this.editForm.location_city = this.me.location_city || "";
      this.editForm.location_district = this.me.location_district || "";
      this.editForm.location_street = this.me.location_street || "";
      this.editForm.location_subway_station = this.me.location_subway_station || "";
      this.editForm.location_subway_line = this.me.location_subway_line || "";
      this.editForm.location_text = this.me.location_text || "";
      this.editForm.employer_student_grade = this.me.employer_student_grade || "";
      this.editForm.employer_target_subject = this.me.employer_target_subject || "";
      this.editForm.employer_budget_note = this.me.employer_budget_note || "";
      this.editForm.employer_requirements = this.me.employer_requirements || "";
    },
    async loadSummary() {
      this.summaryLoading = true;
      try {
        const tasks = [listMyPosts(), listFavorites(), getMessageStats(), listMatchOrders()];
        if (this.role === "teacher") {
          tasks.push(getMyResume());
        }

        const [postRes, favoriteRes, messageStats, orderRes] = await Promise.all(tasks);
        const posts = Array.isArray(postRes) ? postRes : postRes.results || [];
        const favorites = Array.isArray(favoriteRes) ? favoriteRes : favoriteRes.results || [];
        const orders = Array.isArray(orderRes) ? orderRes : orderRes.results || [];

        this.summary = {
          posts: posts.length,
          favorites: favorites.length,
          orders: orders.length,
          unreadMessages: messageStats?.unread || 0,
        };
      } catch (error) {
        // Keep the page usable even if one of the requests fails.
      } finally {
        this.summaryLoading = false;
      }
    },
    async loadData() {
      this.syncFormFromSession();
      if (!this.isAuthenticated) return;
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
        const result = await upsertMyProfile({
          real_name: this.editForm.real_name,
          location_province: this.editForm.location_province,
          location_city: this.editForm.location_city,
          location_district: this.editForm.location_district,
          location_street: this.editForm.location_street,
          location_subway_station: this.editForm.location_subway_station,
          location_subway_line: this.editForm.location_subway_line,
          location_text: this.editForm.location_text,
          employer_student_grade: this.editForm.employer_student_grade,
          employer_target_subject: this.editForm.employer_target_subject,
          employer_budget_note: this.editForm.employer_budget_note,
          employer_requirements: this.editForm.employer_requirements,
        });
        session.patchMe(result);
        this.syncFormFromSession();
        this.refreshProfileFields({ silent: true });
        triggerHaptic("success");
        uni.showToast({ title: "保存成功", icon: "success" });
      } catch (error) {
        triggerHaptic("error");
        uni.showToast({ title: "保存失败", icon: "none" });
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
      uni.navigateTo({ url: "/pages/login/index" });
    },
    logout() {
      triggerHaptic("tap");
      session.logout();
      this.syncFormFromSession();
      uni.switchTab({ url: "/pages/index/index" });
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
  display: flex;
  flex-direction: column;
  gap: 8rpx;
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
  transition: opacity 160ms ease, transform 160ms ease;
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

.input--focused {
  border-color: var(--brand-primary-strong);
  background: #fdfbff;
  box-shadow: 0 0 0 6rpx rgba(var(--brand-primary-rgb), 0.12);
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

.menu-item::after {
  border: none;
}

.menu-item.feedback-button:active {
  transform: none;
  opacity: 1;
  box-shadow: none;
  background: transparent;
}

.menu-item:last-child {
  border-bottom: none;
}

.menu-item > view:first-child {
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
