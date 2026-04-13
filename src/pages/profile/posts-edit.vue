<template>
  <view class="editor-page">
    <view class="header">
      <text class="title">{{ isEdit ? "编辑帖子" : publishTitle }}</text>
      <text class="subtitle">{{ publishSubtitle }}</text>
    </view>

    <view v-if="!isProfileComplete" class="state-box">
      <text class="state-title">请先完善资料再发布</text>
      <text class="state-subtitle">当前缺少：{{ missingFieldsText }}</text>
      <button class="ghost-btn" @click="goProfile">去完善资料</button>
    </view>

    <view v-else-if="loading" class="state-box">
      <text class="state-title">正在加载帖子...</text>
    </view>

    <view v-else class="form-card">
      <view class="field">
        <text class="label">当前发帖方向</text>
        <view class="readonly-tag">{{ role === "teacher" ? "老师找雇主方" : "雇主方找老师" }}</view>
      </view>

      <view class="field">
        <text class="label">标题</text>
        <input v-model="form.subject" class="input-field" placeholder="请输入帖子标题" maxlength="100" />
      </view>

      <view class="field">
        <text class="label">正文</text>
        <textarea v-model="form.content" class="textarea-field" placeholder="请输入详细内容" maxlength="1000" />
      </view>

      <view class="field">
        <text class="label">押金 / 信息费</text>
        <input v-model="form.unlock_fee" type="number" class="input-field" placeholder="请输入金额" />
      </view>

      <button class="primary-btn" :disabled="submitting" @click="submitForm">
        {{ submitting ? "提交中..." : isEdit ? "保存修改" : "确认发布" }}
      </button>
      <button v-if="isEdit" class="danger-btn" @click="deleteCurrentPost">删除帖子</button>
      <button class="ghost-btn" @click="goBack">返回</button>
    </view>
  </view>
</template>

<script setup>
import { computed, onMounted, ref } from "vue";

import { createPost, deactivatePost, getPost, updatePost } from "@/api/posts";
import { useSessionStore } from "@/store/session";

const session = useSessionStore();
const role = computed(() => session.state.role);
const isProfileComplete = computed(() => session.state.isProfileComplete);
const missingFieldsText = computed(() => (session.state.missingProfileFields || []).join("、"));
const publishTitle = computed(() => (role.value === "teacher" ? "发布老师帖子" : "发布找老师需求"));
const publishSubtitle = computed(() =>
  role.value === "teacher"
    ? "老师身份只会发布“找雇主方”的帖子。"
    : "雇主方身份只会发布“找老师”的需求帖子。",
);

const isEdit = ref(false);
const postId = ref(null);
const loading = ref(false);
const submitting = ref(false);

const form = ref({
  subject: "",
  content: "",
  unlock_fee: "",
});

onMounted(async () => {
  const pages = getCurrentPages();
  const currentPage = pages[pages.length - 1];
  const query = currentPage?.options || {};
  if (!query.id) return;

  isEdit.value = true;
  postId.value = Number(query.id);
  await loadPost();
});

const loadPost = async () => {
  loading.value = true;
  try {
    const post = await getPost(postId.value);
    form.value = {
      subject: post.subject || "",
      content: post.content || "",
      unlock_fee: post.unlock_fee || "",
    };
  } catch (error) {
    uni.showToast({ title: "加载帖子失败", icon: "none" });
  } finally {
    loading.value = false;
  }
};

const submitForm = async () => {
  if (!form.value.subject.trim()) {
    uni.showToast({ title: "请输入标题", icon: "none" });
    return;
  }
  if (!form.value.content.trim()) {
    uni.showToast({ title: "请输入正文", icon: "none" });
    return;
  }
  if (!form.value.unlock_fee || Number(form.value.unlock_fee) <= 0) {
    uni.showToast({ title: "请输入有效金额", icon: "none" });
    return;
  }

  submitting.value = true;
  try {
    const payload = {
      subject: form.value.subject,
      content: form.value.content,
      unlock_fee: Number(form.value.unlock_fee),
    };

    if (isEdit.value) {
      await updatePost(postId.value, payload);
      uni.showToast({ title: "帖子已更新", icon: "success" });
    } else {
      await createPost(payload);
      uni.showToast({ title: "帖子已发布", icon: "success" });
    }

    setTimeout(() => {
      uni.navigateBack({ delta: 1 });
    }, 400);
  } catch (error) {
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
        await deactivatePost(postId.value);
        uni.showToast({ title: "帖子已删除", icon: "success" });
        setTimeout(() => {
          uni.navigateBack({ delta: 1 });
        }, 400);
      } catch (error) {
        uni.showToast({ title: "删除失败", icon: "none" });
      }
    },
  });
};

const goProfile = () => {
  uni.switchTab({ url: "/pages/profile/index" });
};

const goBack = () => {
  uni.navigateBack({ delta: 1 });
};
</script>

<style scoped>
.editor-page {
  min-height: 100vh;
  padding: 24rpx;
  box-sizing: border-box;
  background: #ffffff;
}

.header {
  margin-bottom: 24rpx;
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
  background: #ffffff;
  box-shadow: 0 10rpx 28rpx rgba(91, 33, 182, 0.08);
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
  background: #f5f3ff;
  color: #6d28d9;
  font-size: 26rpx;
}

.input-field,
.textarea-field {
  width: 100%;
  box-sizing: border-box;
  padding: 22rpx 24rpx;
  border: 2rpx solid #e9d5ff;
  border-radius: 18rpx;
  background: #faf5ff;
  font-size: 28rpx;
  color: #3b0764;
}

.textarea-field {
  min-height: 220rpx;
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
  background: #7c3aed;
  color: #ffffff;
}

.danger-btn {
  background: #fff1f2;
  color: #be123c;
}

.ghost-btn {
  background: #f5f3ff;
  color: #6d28d9;
}
</style>
