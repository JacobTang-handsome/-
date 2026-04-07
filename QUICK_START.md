# 🚀 快速开始 - 功能开发指南

## 当前状态

✅ **已完成**
- 项目架构初始化
- 后端核心模型创建 (CustomUser, Post, UserProfile 等)
- 前端页面框架搭建 (posts.vue, favorites.vue, messages.vue, resume.vue)
- API 路由设计完成

🚧 **进行中**
- 各功能模块的完整实现

---

## 📚 文档导航

1. **[ARCHITECTURE.md](ARCHITECTURE.md)** - 项目整体架构（必读！）
2. **[DEVELOPMENT_PLAN.md](DEVELOPMENT_PLAN.md)** - 详细的功能规划（优先级/任务分解）
3. **[IMPLEMENTATION_CHECKLIST.md](IMPLEMENTATION_CHECKLIST.md)** - 快速参考清单

---

## 🎯 开发第一步：了解现状

### 检查后端模型
```bash
# 查看已创建的模型
cat backend/tutors/models.py      # 看 Post, UserProfile, Favorite 等
cat backend/users/models.py       # 看 CustomUser
cat backend/wallet/models.py      # 看 Wallet 相关
```

### 检查前端页面
```bash
# 查看已有页面框架
ls -la src/pages/profile/         # 看 posts.vue, favorites.vue 等
cat src/config.js                 # 看 API 基地址配置
```

### 查看 API 设计
```bash
# 后端路由
cat backend/config/urls.py        # 看 API 前缀设计
cat backend/tutors/urls.py        # 看业务路由
```

---

## 🔧 环境准备

### 后端环境

```bash
# 1. 进入后端目录
cd backend

# 2. 创建虚拟环境（如果还没有）
python -m venv venv

# 3. 激活虚拟环境
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 运行数据库迁移
python manage.py migrate

# 6. 启动开发服务器
python manage.py runserver 0.0.0.0:8000
```

### 前端环境

```bash
# 1. 回到项目根目录
cd ..

# 2. 安装依赖
npm install

# 3. 启动开发服务器
npm run dev:h5              # H5 版本（快速预览）
# 或
npm run dev:mp-weixin       # 微信小程序（需配置开发者工具）
```

---

## 📋 Phase 1 开发任务：帖子管理 & 收藏

### 🎯 目标
让用户能够查看、编辑、删除自己发布的帖子，以及收藏/取消收藏他人的帖子。

### 后端实现步骤

#### 第 1 步：查看现有框架
```bash
# 查看 Post 模型
cat backend/tutors/models.py | grep -A 30 "class Post"

# 查看 ViewSet
cat backend/tutors/views.py | grep -A 20 "class.*ViewSet"
```

#### 第 2 步：补充 Post 的 admin 管理
编辑 `backend/tutors/admin.py`，添加：

```python
@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['id', 'author', 'post_type', 'subject', 'is_active', 'created_at']
    list_filter = ['post_type', 'is_active', 'created_at']
    search_fields = ['subject', 'content', 'author__nickname']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('基本信息', {'fields': ('author', 'post_type', 'subject', 'content')}),
        ('状态', {'fields': ('is_active', 'unlock_fee')}),
        ('地理信息', {'fields': ('location',)}),
        ('时间戳', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )
```

#### 第 3 步：创建 FavoriteViewSet
编辑 `backend/tutors/views.py`，参考示例：

```python
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Favorite
from .serializers import FavoriteSerializer

class FavoriteViewSet(viewsets.ModelViewSet):
    """用户收藏管理"""
    serializer_class = FavoriteSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # 只返回当前用户的收藏
        return Favorite.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        # 自动设置当前用户
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['GET'])
    def count(self, request):
        """获取收藏总数"""
        count = self.get_queryset().count()
        return Response({'count': count})
```

#### 第 4 步：注册路由
编辑 `backend/tutors/urls.py`：

```python
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('posts', views.PostViewSet, basename='post')
router.register('favorites', views.FavoriteViewSet, basename='favorite')

urlpatterns = [
    path('', include(router.urls)),
]
```

#### 第 5 步：测试 API
```bash
# 启动 Django
python manage.py runserver 0.0.0.0:8000

# 用 curl 或 Postman 测试
# 获取我的帖子
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/posts/?mine=1

# 获取我的收藏
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/v1/favorites/

# 创建收藏
curl -X POST -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"post_id": 1}' \
  http://localhost:8000/api/v1/favorites/
```

### 前端实现步骤

#### 第 1 步：完成 posts.vue
编辑 `src/pages/profile/posts.vue`：

```vue
<template>
  <view class="posts-page">
    <view v-if="loading" class="loading">加载中...</view>
    
    <view v-else-if="posts.length === 0" class="empty">
      <text>还没有发布过帖子</text>
      <button @click="navigateTo('/pages/index/index')">去发布</button>
    </view>
    
    <view v-else class="posts-list">
      <view v-for="post in posts" :key="post.id" class="post-card">
        <view class="post-header">
          <text class="title">{{ post.subject }}</text>
          <text class="type" :class="`type-${post.post_type}`">
            {{ post.post_type === 'parent' ? '家长找家教' : '大学生找兼职' }}
          </text>
        </view>
        
        <text class="content">{{ post.content }}</text>
        
        <view class="post-footer">
          <text class="time">{{ formatDate(post.created_at) }}</text>
          <text v-if="!post.is_active" class="status">已下架</text>
        </view>
        
        <view class="actions">
          <button @click="editPost(post.id)" type="primary" size="mini">编辑</button>
          <button @click="toggleActive(post.id, post.is_active)" type="default" size="mini">
            {{ post.is_active ? '下架' : '上架' }}
          </button>
          <button @click="deletePost(post.id)" type="warn" size="mini">删除</button>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { listMyPosts, deactivatePost } from '@/api/tutors'

const posts = ref([])
const loading = ref(true)

onMounted(async () => {
  try {
    const data = await listMyPosts()
    posts.value = Array.isArray(data) ? data : data.results || []
  } catch (err) {
    console.error('加载帖子失败:', err)
  } finally {
    loading.value = false
  }
})

const editPost = (id) => {
  uni.navigateTo({ url: `/pages/profile/posts-edit?id=${id}` })
}

const deletePost = async (id) => {
  uni.showModal({
    title: '确认删除',
    content: '删除后无法恢复，确定要删除吗？',
    success: async (res) => {
      if (res.confirm) {
        try {
          await deactivatePost(id)
          posts.value = posts.value.filter(p => p.id !== id)
          uni.showToast({ title: '删除成功', icon: 'success' })
        } catch (err) {
          uni.showToast({ title: '删除失败', icon: 'error' })
        }
      }
    }
  })
}

const toggleActive = (id, isActive) => {
  // TODO: 调用后端 API 更新 is_active 状态
  const post = posts.value.find(p => p.id === id)
  if (post) {
    post.is_active = !post.is_active
  }
}

const formatDate = (dateStr) => {
  const date = new Date(dateStr)
  return date.toLocaleDateString()
}
</script>

<style scoped>
.posts-page {
  padding: 10px;
}

.loading, .empty {
  text-align: center;
  padding: 50px 0;
}

.posts-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.post-card {
  border: 1px solid #eee;
  padding: 12px;
  border-radius: 8px;
}

.post-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.title {
  font-weight: bold;
  font-size: 16px;
}

.type {
  font-size: 12px;
  padding: 2px 6px;
  border-radius: 4px;
  background-color: #f0f0f0;
}

.type-parent {
  background-color: #e3f2fd;
}

.type-student {
  background-color: #f3e5f5;
}

.content {
  font-size: 14px;
  color: #666;
  margin-bottom: 8px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.post-footer {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #999;
  margin-bottom: 8px;
}

.status {
  color: #f0ad4e;
}

.actions {
  display: flex;
  gap: 8px;
}

button {
  flex: 1;
}
</style>
```

#### 第 2 步：完成 favorites.vue
类似 posts.vue 的实现，但展示收藏的帖子

#### 第 3 步：完成图片上传和表单验证
在 posts.vue 中添加上传逻辑

---

## 🧪 测试建议

### 后端单元测试
```bash
# 创建测试文件
cat > backend/tutors/tests.py << 'EOF'
from django.test import TestCase
from rest_framework.test import APIClient
from users.models import CustomUser

class PostTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = CustomUser.objects.create(
            wechat_openid='test_openid',
            phone='13800138000'
        )
        self.token = ...  # 获取 JWT token
    
    def test_create_post(self):
        """测试创建帖子"""
        response = self.client.post(
            '/api/v1/posts/',
            {
                'subject': '测试帖子',
                'content': '测试内容',
                'post_type': 'student',
                'unlock_fee': 50
            },
            HTTP_AUTHORIZATION=f'Bearer {self.token}'
        )
        self.assertEqual(response.status_code, 201)
EOF
```

### 前端组件测试
手动测试场景：
- [ ] 列表加载
- [ ] 编辑帖子
- [ ] 删除帖子（需确认）
- [ ] 收藏/取消收藏
- [ ] 网络错误处理

---

## 💡 常见问题解决

### Q: 后端 JWT 认证不工作？
A: 检查 `backend/config/settings.py` 中的 JWT 配置：
```python
INSTALLED_APPS += ['rest_framework_simplejwt']
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
}
```

### Q: 前端 API 请求失败？
A: 检查：
1. API 基地址 (`src/config.js`)
2. CORS 配置 (`backend/config/settings.py`)
3. Token 是否正确传递

### Q: 数据库迁移冲突？
A: 清空并重新创建：
```bash
# 删除 db.sqlite3
rm backend/db.sqlite3

# 重新迁移
python manage.py migrate

# 创建超级用户
python manage.py createsuperuser
```

---

## 📞 需要帮助？

- 查看 [完整开发规划](DEVELOPMENT_PLAN.md)
- 查看 [实施清单](IMPLEMENTATION_CHECKLIST.md)
- 参考 [架构文档](ARCHITECTURE.md)

---

**准备开始了吗？🚀**

下一步：选择后端或前端，按上述步骤开始实现第一个功能模块！

**版本**: v1.0  
**更新**: 2026-04-07
