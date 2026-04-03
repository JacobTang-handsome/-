<template>
  <view class="page safe-bottom">
    <view class="header flex items-center justify-between border-b border-slate-100 bg-white px-4 py-3">
      <view>
        <text class="block text-lg font-semibold text-slate-900">动态</text>
        <text class="mt-0.5 block text-xs text-slate-500">发现周边优质家教</text>
      </view>
      <view class="flex items-center gap-2">
        <button
          class="rounded-full bg-brand-50 px-3 py-1.5 text-sm font-medium text-brand-700 ring-1 ring-brand-100"
          @click="onPublish"
        >
          发布
        </button>
        <button
          class="rounded-full bg-slate-50 px-3 py-1.5 text-sm font-medium text-slate-700 ring-1 ring-slate-200"
          @click="onMessages"
        >
          消息
        </button>
      </view>
    </view>

    <view class="posts-container px-4 py-4">
      <view
        v-for="(post, index) in posts"
        :key="post.id || index"
        class="post-card mb-4 overflow-hidden rounded-2xl bg-white p-4 shadow-card"
      >
        <view class="mb-3 flex items-start">
          <image class="h-12 w-12 shrink-0 rounded-full ring-2 ring-slate-100" :src="post.avatar" mode="aspectFill" />
          <view class="ml-3 min-w-0 flex-1">
            <text class="block font-semibold text-slate-900">{{ post.username }}</text>
            <text class="mt-0.5 block text-xs text-slate-400">{{ post.time }}</text>
          </view>
        </view>
        <text class="mb-3 block text-[15px] leading-relaxed text-slate-700">{{ post.content }}</text>
        <view v-if="post.images.length > 0" class="mb-3 flex flex-wrap gap-2">
          <image
            v-for="(img, imgIndex) in post.images"
            :key="imgIndex"
            class="post-img h-40 rounded-xl bg-slate-100"
            :class="post.images.length === 1 ? 'post-img--single' : 'post-img--grid'"
            :src="img"
            mode="aspectFill"
          />
        </view>
        <view class="flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-slate-100 pt-3 text-sm">
          <button class="py-1 font-medium text-brand-600 underline" @click="onGetTeacherInfo(post)">
            获取老师信息
          </button>
          <text class="text-slate-200">|</text>
          <button class="py-1 font-medium text-brand-600 underline" @click="onGetStudentInfo(post)">
            获取学生信息
          </button>
        </view>
      </view>
    </view>
  </view>
</template>

<script>
export default {
  data() {
    return {
      posts: [
        {
          id: 1,
          username: '张老师',
          avatar:
            'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=professional%20teacher%20avatar&image_size=square',
          time: '2小时前',
          content:
            '本人是XX大学数学系研究生，有3年家教经验，擅长小学数学和初中数学，价格合理，有需要的家长请联系我。',
          images: [
            'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=mathematics%20tutoring%20classroom&image_size=landscape_4_3',
            'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=student%20learning%20math&image_size=landscape_4_3',
          ],
        },
        {
          id: 2,
          username: '李老师',
          avatar:
            'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=friendly%20female%20teacher%20avatar&image_size=square',
          time: '5小时前',
          content: '英语专业八级，有5年家教经验，擅长小学到高中英语教学，特别是口语和写作，欢迎咨询。',
          images: [
            'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=english%20tutoring%20session&image_size=landscape_4_3',
          ],
        },
        {
          id: 3,
          username: '王老师',
          avatar:
            'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=young%20male%20teacher%20avatar&image_size=square',
          time: '1天前',
          content: '物理专业本科，擅长初中和高中物理教学，有2年家教经验，能够帮助学生快速提高成绩。',
          images: [],
        },
      ],
    };
  },
  methods: {
    onPublish() {
      uni.showToast({ title: '发布功能开发中', icon: 'none' });
    },
    onMessages() {
      uni.showToast({ title: '消息功能开发中', icon: 'none' });
    },
    onGetTeacherInfo(post) {
      uni.showToast({ title: `获取老师信息：${post.username}`, icon: 'none' });
    },
    onGetStudentInfo(post) {
      uni.showToast({ title: `获取学生信息：${post.username}`, icon: 'none' });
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

.post-img--single {
  width: 100%;
}

.post-img--grid {
  width: 48%;
}
</style>
