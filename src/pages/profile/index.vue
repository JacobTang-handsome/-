<template>
  <view class="page safe-bottom pb-6">
    <view class="hero relative overflow-hidden bg-gradient-to-br from-brand-600 to-brand-700 px-4 pb-10 pt-6 text-white">
      <view class="absolute -right-8 -top-8 h-32 w-32 rounded-full bg-white/10" />
      <view class="absolute -bottom-4 left-1/4 h-24 w-24 rounded-full bg-white/5" />
      <view class="relative flex items-start">
        <image
          class="h-20 w-20 shrink-0 rounded-full ring-4 ring-white/40"
          :src="user.avatar"
          mode="aspectFill"
        />
        <view class="ml-4 min-w-0 flex-1 pt-1">
          <text class="block text-xl font-bold">{{ user.username }}</text>
          <text class="mt-1 block text-sm text-white/85">{{ user.role }}</text>
          <view class="mt-3 flex flex-wrap gap-2">
            <button
              class="rounded-full bg-white/20 px-4 py-1.5 text-xs font-medium text-white ring-1 ring-white/30"
              @click="onEdit"
            >
              编辑资料
            </button>
            <button
              class="rounded-full bg-white/10 px-4 py-1.5 text-xs font-medium text-white ring-1 ring-white/25"
              @click="onSettings"
            >
              设置
            </button>
          </view>
        </view>
      </view>
    </view>

    <view class="content relative -mt-6 px-4">
      <view class="rounded-2xl bg-white p-4 shadow-card ring-1 ring-slate-100">
        <text class="mb-4 block text-base font-semibold text-slate-900">个人信息</text>
        <view class="divide-y divide-slate-100">
          <view v-for="row in infoRows" :key="row.label" class="flex items-center justify-between py-3 first:pt-0 last:pb-0">
            <text class="text-sm text-slate-500">{{ row.label }}</text>
            <text class="max-w-[60%] truncate text-right text-sm font-medium text-slate-800">{{ row.value }}</text>
          </view>
        </view>
      </view>

      <view class="mt-4 rounded-2xl bg-white py-2 shadow-card ring-1 ring-slate-100">
        <text class="block px-4 pb-2 pt-2 text-base font-semibold text-slate-900">我的功能</text>
        <button
          v-for="item in menuItems"
          :key="item"
          class="flex w-full items-center justify-between px-4 py-3.5 text-left active:bg-slate-50"
          @click="onMenu(item)"
        >
          <text class="text-sm text-slate-800">{{ item }}</text>
          <text class="text-slate-300">›</text>
        </button>
      </view>

      <button
        class="mt-6 w-full rounded-xl border border-red-200 bg-white py-3 text-center text-sm font-semibold text-red-600"
        @click="logout"
      >
        退出登录
      </button>
    </view>
  </view>
</template>

<script>
import { getMe } from '../../api/user';
import { getMyTutorProfile, upsertMyProfile } from '../../api/tutors';

export default {
  data() {
    return {
      user: {
        username: '张老师',
        role: '数学家教',
        name: '张三',
        phone: '138****8888',
        email: 'zhangsan@example.com',
        location: '北京市海淀区',
        avatar:
          'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=professional%20teacher%20avatar&image_size=square',
      },
      profileId: null,
      editing: false,
      editForm: {
        real_name: '',
        location_text: '',
      },
      menuItems: ['我的帖子', '我的收藏', '我的消息', '我的简历'],
    };
  },
  computed: {
    infoRows() {
      const u = this.user;
      return [
        { label: '姓名', value: u.name },
        { label: '手机号', value: u.phone },
        { label: '邮箱', value: u.email },
        { label: '所在地区', value: u.location },
      ];
    },
  },
  onShow() {
    this.loadData();
  },
  methods: {
    async loadData() {
      try {
        const me = await getMe();
        this.user.username = me.nickname || this.user.username;
        this.user.name = me.real_name || this.user.name;
        this.user.phone = me.phone || this.user.phone;
        this.user.email = me.email || this.user.email;

        const profileRes = await getMyTutorProfile();
        const rows = Array.isArray(profileRes) ? profileRes : profileRes.results || [];
        if (rows.length > 0) {
          const p = rows[0];
          this.profileId = p.id;
          this.user.name = p.real_name || this.user.name;
          this.user.location = p.location_text || this.user.location;
        }
      } catch (e) {
        // 未登录或接口异常时，不阻塞页面
        console.warn('load profile failed', e);
      }
    },
    onEdit() {
      this.editForm.real_name = this.user.name || '';
      this.editForm.location_text = this.user.location || '';
      this.editing = true;
    },
    onSettings() {
      uni.showToast({ title: '设置开发中', icon: 'none' });
    },
    onMenu(name) {
      const map = {
        我的帖子: '/pages/profile/posts',
        我的收藏: '/pages/profile/favorites',
        我的消息: '/pages/profile/messages',
        我的简历: '/pages/profile/resume',
      };
      const url = map[name];
      if (url) {
        uni.navigateTo({ url });
      } else {
        uni.showToast({ title: `${name}开发中`, icon: 'none' });
      }
    },
    async saveProfile() {
      try {
        const payload = {
          real_name: this.editForm.real_name,
          // 暂时只按文本保存地点，后续可映射为 Point
        };
        const res = await upsertMyProfile(payload);
        this.profileId = res.id;
        this.user.name = res.real_name || this.editForm.real_name;
        this.user.location = this.editForm.location_text || this.user.location;
        this.editing = false;
        uni.showToast({ title: '已保存', icon: 'success' });
      } catch (e) {
        uni.showToast({ title: '保存失败', icon: 'none' });
      }
    },
    cancelEdit() {
      this.editing = false;
    },
    logout() {
      uni.showModal({
        title: '退出登录',
        content: '确定要退出登录吗？',
        success: (res) => {
          if (res.confirm) {
            uni.showToast({ title: '已退出登录', icon: 'success' });
            uni.navigateTo({ url: '/pages/login/index' });
          }
        },
      });
    },
  },
};
</script>

<style scoped>
.page {
  min-height: 100vh;
  box-sizing: border-box;
  background-color: #f1f5f9;
}
</style>
