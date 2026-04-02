<template>
  <view class="container">
    <view class="header flex justify-between items-center p-4 bg-white shadow-sm">
      <text class="text-xl font-bold text-gray-800">家教平台</text>
      <view class="flex space-x-4">
        <button class="text-blue-500">发布</button>
        <button class="text-blue-500">消息</button>
      </view>
    </view>
    
    <view class="posts-container p-4">
      <view v-for="(post, index) in posts" :key="index" class="post-card bg-white rounded-lg shadow-sm p-4 mb-4">
        <view class="flex items-center mb-3">
          <image class="w-12 h-12 rounded-full mr-3" :src="post.avatar" alt="用户头像"></image>
          <view>
            <text class="font-medium text-gray-800">{{ post.username }}</text>
            <text class="text-xs text-gray-500">{{ post.time }}</text>
          </view>
        </view>
        <text class="text-gray-700 mb-3">{{ post.content }}</text>
        <view v-if="post.images.length > 0" class="flex flex-wrap mb-3">
          <image v-for="(img, imgIndex) in post.images" :key="imgIndex" class="w-1/3 h-32 object-cover p-1" :src="img" alt="帖子图片"></image>
        </view>
        <view class="flex justify-between items-center text-sm text-gray-500">
          <view class="flex space-x-4">
            <button class="flex items-center">
              <text>👍</text>
              <text class="ml-1">{{ post.likes }}</text>
            </button>
            <button class="flex items-center">
              <text>💬</text>
              <text class="ml-1">{{ post.comments }}</text>
            </button>
            <button class="flex items-center">
              <text>🔄</text>
              <text class="ml-1">{{ post.shares }}</text>
            </button>
          </view>
          <button>❤️</button>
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
          avatar: 'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=professional%20teacher%20avatar&image_size=square',
          time: '2小时前',
          content: '本人是XX大学数学系研究生，有3年家教经验，擅长小学数学和初中数学，价格合理，有需要的家长请联系我。',
          images: [
            'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=mathematics%20tutoring%20classroom&image_size=landscape_4_3',
            'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=student%20learning%20math&image_size=landscape_4_3'
          ],
          likes: 23,
          comments: 5,
          shares: 2
        },
        {
          id: 2,
          username: '李老师',
          avatar: 'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=friendly%20female%20teacher%20avatar&image_size=square',
          time: '5小时前',
          content: '英语专业八级，有5年家教经验，擅长小学到高中英语教学，特别是口语和写作，欢迎咨询。',
          images: [
            'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=english%20tutoring%20session&image_size=landscape_4_3'
          ],
          likes: 18,
          comments: 3,
          shares: 1
        },
        {
          id: 3,
          username: '王老师',
          avatar: 'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=young%20male%20teacher%20avatar&image_size=square',
          time: '1天前',
          content: '物理专业本科，擅长初中和高中物理教学，有2年家教经验，能够帮助学生快速提高成绩。',
          images: [],
          likes: 15,
          comments: 2,
          shares: 0
        }
      ]
    };
  }
};
</script>

<style scoped>
.container {
  min-height: 100vh;
}
</style>