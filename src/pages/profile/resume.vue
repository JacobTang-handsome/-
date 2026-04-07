<template>
  <view class="page p-4">
    <view class="card">
      <text class="title mb-3 block">我的简历</text>
      <input class="input mb-2" v-model="form.education" placeholder="学历，如：本科" />
      <input class="input mb-2" v-model="form.school" placeholder="学校" />
      <input class="input mb-2" v-model="form.major" placeholder="专业" />
      <input class="input mb-2" v-model="form.graduation_year" placeholder="毕业年份，如：2027" />
      <input class="input mb-2" v-model="form.expected_subject" placeholder="期望科目，如：初中数学" />
      <textarea class="input mb-2" v-model="form.intro" placeholder="自我介绍" />
      <textarea class="input mb-3" v-model="form.experience" placeholder="教学/实习经验" />
      <button class="primary-btn" @click="save">保存简历</button>
    </view>
  </view>
</template>

<script>
import { getMyResume, upsertMyResume } from '../../api/tutors';

export default {
  data() {
    return {
      form: {
        education: '',
        school: '',
        major: '',
        graduation_year: '',
        expected_subject: '',
        intro: '',
        experience: '',
      },
    };
  },
  onShow() {
    this.load();
  },
  methods: {
    async load() {
      try {
        const res = await getMyResume();
        const rows = Array.isArray(res) ? res : res.results || [];
        if (rows.length > 0) {
          Object.assign(this.form, rows[0]);
        }
      } catch (e) {
        uni.showToast({ title: '加载失败', icon: 'none' });
      }
    },
    async save() {
      try {
        const payload = {
          ...this.form,
          graduation_year: this.form.graduation_year ? Number(this.form.graduation_year) : null,
        };
        await upsertMyResume(payload);
        uni.showToast({ title: '已保存', icon: 'success' });
      } catch (e) {
        uni.showToast({ title: '保存失败', icon: 'none' });
      }
    },
  },
};
</script>

<style scoped>
.page { min-height: 100vh; background: #f1f5f9; }
.card { background: #fff; border-radius: 20rpx; padding: 24rpx; }
.title { font-size: 32rpx; font-weight: 600; color: #0f172a; }
.input { width: 100%; box-sizing: border-box; border: 2rpx solid #e2e8f0; border-radius: 16rpx; padding: 16rpx; background: #fff; }
.primary-btn { background: #4f46e5; color: #fff; border-radius: 16rpx; padding: 16rpx 0; font-size: 28rpx; }
</style>

