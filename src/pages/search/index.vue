<template>
  <view class="container">
    <view class="search-header bg-white p-4 shadow-sm">
      <view class="search-bar flex items-center bg-gray-100 rounded-full px-4 py-2">
        <text class="text-gray-400 mr-2">🔍</text>
        <input 
          type="text" 
          class="flex-1 bg-transparent outline-none" 
          placeholder="搜索家教、学科、地区..."
          v-model="searchQuery"
          @confirm="search"
        />
        <button v-if="searchQuery" class="text-gray-400" @click="clearSearch">✕</button>
      </view>
    </view>
    
    <view class="search-content p-4">
      <view v-if="!searchQuery" class="hot-search">
        <text class="text-lg font-medium text-gray-800 mb-3 block">热门搜索</text>
        <view class="flex flex-wrap">
          <button 
            v-for="(tag, index) in hotTags" 
            :key="index"
            class="bg-gray-100 text-gray-700 rounded-full px-4 py-1 m-1"
            @click="selectHotTag(tag)"
          >
            {{ tag }}
          </button>
        </view>
      </view>
      
      <view v-else class="search-results">
        <text class="text-lg font-medium text-gray-800 mb-3 block">搜索结果</text>
        <view v-for="(result, index) in searchResults" :key="index" class="result-item bg-white rounded-lg shadow-sm p-4 mb-4">
          <view class="flex items-center mb-3">
            <image class="w-12 h-12 rounded-full mr-3" :src="result.avatar" alt="用户头像"></image>
            <view>
              <text class="font-medium text-gray-800">{{ result.username }}</text>
              <text class="text-xs text-gray-500">{{ result.subject }} | {{ result.experience }}</text>
            </view>
          </view>
          <text class="text-gray-700 mb-3">{{ result.description }}</text>
          <view class="flex justify-between items-center text-sm">
            <text class="text-blue-500 font-medium">{{ result.price }}/小时</text>
            <button class="bg-blue-500 text-white rounded-full px-4 py-1">联系TA</button>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script>
export default {
  data() {
    return {
      searchQuery: '',
      hotTags: ['小学数学', '初中英语', '高中物理', '钢琴', '美术', '编程'],
      searchResults: []
    };
  },
  methods: {
    search() {
      if (!this.searchQuery) return;
      
      // 模拟搜索结果
      this.searchResults = [
        {
          id: 1,
          username: '张老师',
          avatar: 'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=professional%20teacher%20avatar&image_size=square',
          subject: '小学数学',
          experience: '3年经验',
          description: '本人是XX大学数学系研究生，有3年家教经验，擅长小学数学，能够帮助学生建立数学思维，提高学习兴趣。',
          price: '80元'
        },
        {
          id: 2,
          username: '李老师',
          avatar: 'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=friendly%20female%20teacher%20avatar&image_size=square',
          subject: '初中英语',
          experience: '5年经验',
          description: '英语专业八级，有5年家教经验，擅长初中英语教学，特别是语法和阅读，能够帮助学生快速提高成绩。',
          price: '100元'
        }
      ];
    },
    clearSearch() {
      this.searchQuery = '';
      this.searchResults = [];
    },
    selectHotTag(tag) {
      this.searchQuery = tag;
      this.search();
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