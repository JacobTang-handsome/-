<template>
  <view class="page">
    <view class="hero">
      <view class="avatar">{{ userName.slice(0, 1) }}</view>
      <view class="hero-copy">
        <text class="username">{{ userName }}</text>
        <text class="subtitle">{{ isAuthenticated ? roleLabel : "游客模式" }}</text>
      </view>
    </view>

    <view v-if="!isAuthenticated" class="card">
      <text class="card-title">游客视角</text>
      <text class="hint-text">
        未登录时可以查看平台说明，但不能查看真实信息、搜索结果、收藏、合作记录或消息。
      </text>
      <button class="primary-btn" @click="goLogin">选择身份并登录</button>
    </view>

    <template v-else>
      <view class="card">
        <text class="card-title">{{ role === "teacher" ? "老师基础资料" : "家长/学生基础资料" }}</text>

        <view class="field">
          <text class="label">真实姓名</text>
          <input v-model="editForm.real_name" class="input" placeholder="请输入真实姓名" />
        </view>

        <view class="field">
          <text class="label">所在地区</text>
          <input v-model="editForm.location_text" class="input" placeholder="请输入城市或地区" />
        </view>

        <template v-if="role === 'employer'">
          <view class="field">
            <text class="label">学生年级</text>
            <input v-model="editForm.employer_student_grade" class="input" placeholder="例如：初二 / 大一" />
          </view>

          <view class="field">
            <text class="label">目标学科</text>
            <input v-model="editForm.employer_target_subject" class="input" placeholder="例如：数学、英语" />
          </view>

          <view class="field">
            <text class="label">预算说明</text>
            <input v-model="editForm.employer_budget_note" class="input" placeholder="例如：每小时 150 元" />
          </view>

          <view class="field">
            <text class="label">需求说明</text>
            <textarea
              v-model="editForm.employer_requirements"
              class="input textarea"
              placeholder="请补充目标、时间安排、上课方式等"
            />
          </view>
        </template>

        <button class="primary-btn" :disabled="saving" @click="saveProfile">
          {{ saving ? "保存中..." : "保存资料" }}
        </button>
      </view>

      <view class="summary-grid">
        <view class="summary-card">
          <text class="summary-value">{{ summary.posts }}</text>
          <text class="summary-label">我的帖子</text>
        </view>
        <view class="summary-card">
          <text class="summary-value">{{ summary.favorites }}</text>
          <text class="summary-label">我的收藏</text>
        </view>
        <view class="summary-card">
          <text class="summary-value">{{ me.completed_order_count || 0 }}</text>
          <text class="summary-label">完成订单</text>
        </view>
        <view class="summary-card">
          <text class="summary-value">{{ me.cancel_or_fail_count || 0 }}</text>
          <text class="summary-label">失败订单</text>
        </view>
        <view class="summary-card">
          <text class="summary-value small">{{ successRateText }}</text>
          <text class="summary-label">成交率</text>
        </view>
        <view class="summary-card">
          <text class="summary-value small">{{ completionStatusText }}</text>
          <text class="summary-label">资料完成度</text>
        </view>
      </view>

      <view v-if="missingFieldsText" class="hint-card">
        <text class="hint-title">发布前还需要完善资料</text>
        <text class="hint-text">{{ missingFieldsText }}</text>
      </view>

      <view v-if="showFreezeCard" class="risk-card">
        <text class="risk-title">{{ isTemporarilyFrozen ? "老师账号冻结中" : "老师风控提醒" }}</text>
        <text class="risk-text">当前连续失败次数：{{ teacherFailureStreak }} 次</text>
        <text v-if="isTemporarilyFrozen" class="risk-text">
          冻结截止时间：{{ freezeUntilText }}
        </text>
        <text class="risk-text">
          {{ freezeReasonText }}
        </text>
        <text class="risk-text">完成一单即可清零，不影响你继续处理已有订单。</text>
      </view>

      <view class="card menu-card">
        <button v-for="item in menuItems" :key="item.label" class="menu-item" @click="onMenu(item.url)">
          <view>
            <text class="menu-label">{{ item.label }}</text>
            <text class="menu-desc">{{ item.desc }}</text>
          </view>
          <text class="menu-arrow">›</text>
        </button>
      </view>

      <button class="danger-btn" @click="logout">退出登录</button>
    </template>
  </view>
</template>

<script>
import { listFavorites, getMessageStats } from "../../api/interactions";
import { listMyPosts } from "../../api/posts";
import { getMyProfile, getMyResume, upsertMyProfile } from "../../api/profiles";
import { listMatchOrders } from "../../api/transactions";
import { useSessionStore } from "../../store/session";

const session = useSessionStore();

export default {
  data() {
    return {
      saving: false,
      editForm: {
        real_name: "",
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
    showFreezeCard() {
      return this.role === "teacher" && (this.teacherFailureStreak > 0 || this.isTemporarilyFrozen);
    },
    menuItems() {
      const common = [
        { label: "我的帖子", desc: "管理自己发布的帖子", url: "/pages/profile/posts" },
        { label: "我的收藏", desc: "查看收藏的帖子", url: "/pages/profile/favorites" },
        { label: "我的消息", desc: "查看系统消息和用户消息", url: "/pages/profile/messages" },
        { label: "合作进度", desc: "管理联系记录、合作流程、评价和反馈", url: "/pages/profile/matches" },
      ];
      if (this.role === "teacher") {
        common.splice(1, 0, { label: "我的简历", desc: "维护老师简历与学历认证", url: "/pages/profile/resume" });
      }
      return common;
    },
  },
  onShow() {
    this.loadData();
  },
  methods: {
    syncFormFromSession() {
      this.editForm.real_name = this.me.real_name || "";
      this.editForm.location_text = this.me.location_text || "";
      this.editForm.employer_student_grade = this.me.employer_student_grade || "";
      this.editForm.employer_target_subject = this.me.employer_target_subject || "";
      this.editForm.employer_budget_note = this.me.employer_budget_note || "";
      this.editForm.employer_requirements = this.me.employer_requirements || "";
    },
    async loadSummary() {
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
      }
    },
    async loadData() {
      this.syncFormFromSession();
      if (!this.isAuthenticated) return;

      try {
        await session.refreshMe(true);
        const profileRes = await getMyProfile();
        const rows = Array.isArray(profileRes) ? profileRes : profileRes.results || [];
        if (rows.length > 0) {
          session.patchMe(rows[0]);
        }
      } catch (error) {
        // Ignore and keep the last known profile state.
      } finally {
        this.syncFormFromSession();
      }

      await this.loadSummary();
    },
    async saveProfile() {
      if (!this.isAuthenticated) {
        uni.showToast({ title: "请先登录", icon: "none" });
        return;
      }

      this.saving = true;
      try {
        const result = await upsertMyProfile({
          real_name: this.editForm.real_name,
          location_text: this.editForm.location_text,
          employer_student_grade: this.editForm.employer_student_grade,
          employer_target_subject: this.editForm.employer_target_subject,
          employer_budget_note: this.editForm.employer_budget_note,
          employer_requirements: this.editForm.employer_requirements,
        });
        session.patchMe(result);
        await session.refreshMe(true);
        uni.showToast({ title: "保存成功", icon: "success" });
      } catch (error) {
        uni.showToast({ title: "保存失败", icon: "none" });
      } finally {
        this.saving = false;
      }
    },
    onMenu(url) {
      uni.navigateTo({ url });
    },
    goLogin() {
      uni.navigateTo({ url: "/pages/login/index" });
    },
    logout() {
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
  background: #ffffff;
}

.hero {
  display: flex;
  align-items: center;
  gap: 24rpx;
  padding: 32rpx;
  border-radius: 28rpx;
  background: linear-gradient(135deg, #8b5cf6, #5b21b6);
  color: #fff;
}

.avatar {
  width: 120rpx;
  height: 120rpx;
  border-radius: 9999rpx;
  background: rgba(255, 255, 255, 0.15);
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
  color: rgba(255, 255, 255, 0.86);
}

.card,
.hint-card {
  margin-top: 24rpx;
  padding: 28rpx;
  border-radius: 24rpx;
  background: #ffffff;
  box-shadow: 0 8rpx 24rpx rgba(91, 33, 182, 0.08);
}

.risk-card {
  margin-top: 24rpx;
  padding: 28rpx;
  border-radius: 24rpx;
  background: #fff7ed;
  box-shadow: 0 8rpx 24rpx rgba(234, 88, 12, 0.08);
}

.card-title {
  display: block;
  margin-bottom: 16rpx;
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
  color: #6b21a8;
}

.input {
  width: 100%;
  box-sizing: border-box;
  padding: 22rpx 24rpx;
  border: 2rpx solid #e9d5ff;
  border-radius: 18rpx;
  background: #faf5ff;
  font-size: 28rpx;
  color: #3b0764;
}

.textarea {
  min-height: 180rpx;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16rpx;
  margin-top: 24rpx;
}

.summary-card {
  padding: 28rpx 24rpx;
  border-radius: 24rpx;
  background: #ffffff;
  box-shadow: 0 8rpx 24rpx rgba(91, 33, 182, 0.06);
}

.summary-value {
  display: block;
  font-size: 32rpx;
  font-weight: 700;
  color: #7c3aed;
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

.menu-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 24rpx 0;
  border-bottom: 1rpx solid #f3e8ff;
}

.menu-item:last-child {
  border-bottom: none;
}

.menu-label {
  display: block;
  font-size: 28rpx;
  color: #2e1065;
}

.menu-desc {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #6b7280;
}

.menu-arrow {
  font-size: 34rpx;
  line-height: 1;
  color: #a78bfa;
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
  background: #7c3aed;
  color: #fff;
}

.danger-btn {
  background: #fff1f2;
  color: #be123c;
  border: 2rpx solid #fecdd3;
}
</style>
