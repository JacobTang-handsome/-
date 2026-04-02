<template>
  <view class="container">
    <view class="profile-header bg-white p-4 shadow-sm">
      <view class="flex items-center">
        <image class="w-20 h-20 rounded-full mr-4" :src="user.avatar" alt="用户头像"></image>
        <view class="flex-1">
          <text class="text-xl font-bold text-gray-800">{{ user.username }}</text>
          <text class="text-gray-600">{{ user.role }}</text>
          <view class="mt-2 flex space-x-4">
            <button class="bg-blue-500 text-white rounded-full px-4 py-1 text-sm">编辑资料</button>
            <button class="border border-gray-300 text-gray-700 rounded-full px-4 py-1 text-sm">设置</button>
          </view>
        </view>
      </view>
    </view>
    
    <view class="profile-content p-4">
      <view class="bg-white rounded-lg shadow-sm p-4 mb-4">
        <text class="text-lg font-medium text-gray-800 mb-3">个人信息</text>
        <view class="space-y-3">
          <view class="flex justify-between items-center">
            <text class="text-gray-600">姓名</text>
            <text class="text-gray-800">{{ user.name }}</text>
          </view>
          <view class="flex justify-between items-center">
            <text class="text-gray-600">手机号</text>
            <text class="text-gray-800">{{ user.phone }}</text>
          </view>
          <view class="flex justify-between items-center">
            <text class="text-gray-600">邮箱</text>
            <text class="text-gray-800">{{ user.email }}</text>
          </view>
          <view class="flex justify-between items-center">
            <text class="text-gray-600">所在地区</text>
            <text class="text-gray-800">{{ user.location }}</text>
          </view>
        </view>
      </view>
      
      <view class="bg-white rounded-lg shadow-sm p-4 mb-4">
        <text class="text-lg font-medium text-gray-800 mb-3">我的功能</text>
        <view class="space-y-3">
          <button class="flex justify-between items-center w-full text-left py-2">
            <text class="text-gray-800">我的帖子</text>
            <text class="text-gray-400">›</text>
          </button>
          <button class="flex justify-between items-center w-full text-left py-2">
            <text class="text-gray-800">我的收藏</text>
            <text class="text-gray-400">›</text>
          </button>
          <button class="flex justify-between items-center w-full text-left py-2">
            <text class="text-gray-800">我的消息</text>
            <text class="text-gray-400">›</text>
          </button>
          <button class="flex justify-between items-center w-full text-left py-2">
            <text class="text-gray-800">我的简历</text>
            <text class="text-gray-400">›</text>
          </button>
        </view>
      </view>
      
      <button class="w-full py-3 bg-red-500 text-white rounded-lg font-medium text-center" @click="logout">
        退出登录
      </button>
    </view>
  </view>
</template>

<script>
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
        avatar: 'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=professional%20teacher%20avatar&image_size=square'
      }
    };
  },
  methods: {
    logout() {
      uni.showModal({
        title: '退出登录',
        content: '确定要退出登录吗？',
        success: (res) => {
          if (res.confirm) {
            uni.showToast({ title: '已退出登录', icon: 'success' });
            uni.navigateTo({ url: '/pages/login/index' });
          }
        }
      });
    }
  }
};
</script>

<style scoped>
.container {
  min-height: 100vh;
  background-color: #f5f7fa;
}
</style>