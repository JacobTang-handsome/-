<template>
  <view class="page safe-bottom">
    <view class="search-header sticky top-0 z-10 border-b border-slate-100 bg-white px-4 py-3">
      <view class="flex items-center gap-2 rounded-full bg-slate-100 px-4 py-2 ring-1 ring-slate-200/80">
        <text class="text-slate-400">⌕</text>
        <input
          type="text"
          class="flex-1 bg-transparent text-sm text-slate-900"
          placeholder="搜索学科、年级、地区…"
          placeholder-class="text-slate-400"
          v-model="searchQuery"
          confirm-type="search"
          @confirm="search"
        />
        <button v-if="searchQuery" class="px-1 text-slate-400" @click="clearSearch">✕</button>
      </view>
    </view>

    <view class="search-content px-4 py-4">
      <view v-if="!queryTrim" class="hot-search">
        <text class="mb-1 block text-base font-semibold text-slate-900">热门搜索</text>
        <text class="mb-4 block text-xs text-slate-500">点击标签快速查找</text>
        <view class="flex flex-wrap gap-2">
          <button
            v-for="(tag, index) in hotTags"
            :key="index"
            class="rounded-full bg-white px-4 py-2 text-sm text-slate-700 shadow-card ring-1 ring-slate-100"
            @click="selectHotTag(tag)"
          >
            {{ tag }}
          </button>
        </view>
      </view>

      <view v-else-if="!hasSearched" class="rounded-2xl bg-white p-6 text-center shadow-card">
        <text class="mb-2 block text-slate-800">准备搜索「{{ queryTrim }}」</text>
        <text class="mb-4 block text-xs text-slate-500">点击按钮或按键盘搜索</text>
        <button class="w-full rounded-xl bg-brand-600 py-3 text-center text-sm font-semibold text-white" @click="search">
          搜索
        </button>
      </view>

      <view v-else>
        <view class="mb-3 flex items-baseline justify-between">
          <text class="text-base font-semibold text-slate-900">搜索结果</text>
          <text class="text-xs text-slate-400">共 {{ searchResults.length }} 位</text>
        </view>

        <view v-if="searchResults.length === 0" class="rounded-2xl bg-white px-6 py-12 text-center shadow-card">
          <text class="mb-2 block text-3xl">📭</text>
          <text class="mb-1 block text-sm font-medium text-slate-700">暂无匹配的老师</text>
          <text class="block text-xs text-slate-500">换个关键词或筛选条件试试</text>
        </view>

        <view v-else class="flex flex-col gap-3">
          <view
            v-for="(result, index) in searchResults"
            :key="result.id || index"
            class="rounded-2xl bg-white p-4 shadow-card ring-1 ring-slate-100"
          >
            <view class="mb-3 flex items-start">
              <image class="h-14 w-14 shrink-0 rounded-full ring-2 ring-slate-100" :src="result.avatar" mode="aspectFill" />
              <view class="ml-3 min-w-0 flex-1">
                <text class="block font-semibold text-slate-900">{{ result.username }}</text>
                <view class="mt-1 flex flex-wrap gap-2">
                  <text class="rounded-md bg-brand-50 px-2 py-0.5 text-xs font-medium text-brand-700">{{ result.subject }}</text>
                  <text class="rounded-md bg-slate-100 px-2 py-0.5 text-xs text-slate-600">{{ result.experience }}</text>
                </view>
              </view>
            </view>
            <text class="mb-4 block text-sm leading-relaxed text-slate-600">{{ result.description }}</text>
            <view class="flex items-center justify-between border-t border-slate-100 pt-3">
              <text class="text-base font-semibold text-brand-600">{{ result.price }}<text class="text-xs font-normal text-slate-400">/小时</text></text>
              <button
                class="rounded-full bg-brand-600 px-5 py-2 text-sm font-medium text-white"
                @click="onContact"
              >
                联系 TA
              </button>
            </view>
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
      hasSearched: false,
      hotTags: ['小学数学', '初中英语', '高中物理', '钢琴', '美术', '编程'],
      searchResults: [],
    };
  },
  computed: {
    queryTrim() {
      return (this.searchQuery || '').trim();
    },
  },
  methods: {
    search() {
      const q = this.queryTrim;
      if (!q) return;
      this.hasSearched = true;

      if (/无|空|null|none/i.test(q)) {
        this.searchResults = [];
        return;
      }

      this.searchResults = [
        {
          id: 1,
          username: '张老师',
          avatar:
            'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=professional%20teacher%20avatar&image_size=square',
          subject: '小学数学',
          experience: '3年经验',
          description:
            '本人是XX大学数学系研究生，有3年家教经验，擅长小学数学，能够帮助学生建立数学思维，提高学习兴趣。',
          price: '¥80',
        },
        {
          id: 2,
          username: '李老师',
          avatar:
            'https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=friendly%20female%20teacher%20avatar&image_size=square',
          subject: '初中英语',
          experience: '5年经验',
          description:
            '英语专业八级，有5年家教经验，擅长初中英语教学，特别是语法和阅读，能够帮助学生快速提高成绩。',
          price: '¥100',
        },
      ];
    },
    clearSearch() {
      this.searchQuery = '';
      this.searchResults = [];
      this.hasSearched = false;
    },
    selectHotTag(tag) {
      this.searchQuery = tag;
      this.search();
    },
    onContact() {
      uni.showToast({ title: '联系功能开发中', icon: 'none' });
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
