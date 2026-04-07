# 开发实施清单 - 快速参考

## 📋 开发任务跟踪

### 🔴 Phase 1: 帖子管理 & 收藏系统 (第 1 周)

#### 帖子管理 (Posts)
- **后端**
  - [ ] 补充 Post 模型验证
  - [ ] PostViewSet 完整 CURD 实现
  - [ ] 权限验证：IsOwner
  - [ ] 测试所有 API 端点
  
- **前端**
  - [ ] posts.vue：列表展示 + 编辑 + 删除
  - [ ] posts-edit.vue：编辑页面
  - [ ] posts-detail.vue：详情页面

#### 收藏系统 (Favorites)
- **后端**
  - [ ] FavoriteViewSet 实现
  - [ ] API：获取收藏列表、添加、删除
  - [ ] 权限验证
  
- **前端**
  - [ ] favorites.vue：收藏列表
  - [ ] 首页帖子卡片添加收藏图标和交互

---

### 🟡 Phase 2: 消息系统 & 个人信息 (第 2 周)

#### 消息系统 (Messages)
- **后端**
  - [ ] PrivateMessage 模型创建 + 迁移
  - [ ] UserMessageViewSet + PrivateMessageViewSet
  - [ ] 对话列表 API
  - [ ] 未读数统计 API
  
- **前端**
  - [ ] messages.vue：双 Tab（系统消息 + 私信）
  - [ ] chat-detail.vue：对话详情
  - [ ] 消息气泡样式
  - [ ] 未读提示（tabbar 红点）

#### 个人信息编辑 (Settings)
- **后端**
  - [ ] CustomUser 添加 bio 字段 + 迁移
  - [ ] UserSerializer 更新，支持编辑
  - [ ] 头像上传 API
  
- **前端**
  - [ ] settings.vue：编辑资料页面
  - [ ] 图片选择和上传
  - [ ] 表单验证

---

### 🟢 Phase 3: 简历认证 (第 2-3 周)

#### 简历系统 (Resume)
- **后端**
  - [ ] Resume 模型创建 + 迁移
  - [ ] ResumeViewSet 实现
  - [ ] 学信网 API 集成
  - [ ] 认证状态管理
  
- **前端**
  - [ ] resume.vue：完整编辑页面
  - [ ] 学信网认证跳转
  - [ ] 表单验证
  - [ ] 标签输入组件

---

## 🛠️ 文件清单 - 需要创建/修改

### 后端新文件

```
backend/tutors/
├── models.py                 # 添加 Resume 模型
├── serializers.py            # 添加 ResumeSerializer, PrivateMessageSerializer
├── views.py                  # 添加 ResumeViewSet, PrivateMessageViewSet
└── urls.py                   # 注册新路由

backend/users/
├── models.py                 # CustomUser 添加 bio 字段
└── serializers.py            # UserSerializer 增强

backend/                       # 新建迁移文件
└── tutors/migrations/
    ├── 0004_*.py             # Resume 模型迁移
    └── 0005_*.py             # PrivateMessage 迁移
```

### 前端新文件

```
src/pages/profile/
├── posts.vue                 # ✓ 已有框架，完成实现
├── posts-edit.vue            # 待创建
├── posts-detail.vue          # 待创建
├── favorites.vue             # ✓ 已有框架，完成实现
├── messages.vue              # ✓ 已有框架，完成实现
├── chat-detail.vue           # 待创建
├── resume.vue                # ✓ 已有框架，完成实现
└── settings.vue              # 待创建

src/api/
├── messages.js               # 新增消息 API 模块
├── favorites.js              # 新增收藏 API 模块
└── resume.js                 # 新增简历 API 模块

src/components/
├── TagInput.vue              # 标签输入组件（简历用）
└── MessageBubble.vue         # 消息气泡组件（聊天用）
```

---

## 📌 关键决策点

### 1. 图片上传方案
- [ ] 本地存储（简单快速，适合开发）
- [ ] 阿里云 OSS（生产推荐）
- [ ] 腾讯云 COS（生产推荐）

**建议**: 先用本地存储，后续集成云存储

### 2. 消息实时更新
- [ ] 轮询（每 5s 刷新一次）
- [ ] WebSocket（实时，需要消息队列支持）
- [ ] Server-Sent Events (SSE)

**建议**: 先用轮询简单实现，优化时升级 WebSocket

### 3. 学信网认证
- [ ] API 文档和 Key 获取途径
- [ ] 测试环境 vs 生产环境
- [ ] 回调处理机制

**待确认**: 需要学信网官方文档

### 4. 消息存档
- [ ] 限制历史消息数量
- [ ] 消息过期自动删除
- [ ] 数据备份策略

**建议**: 开发阶段保留所有消息，生产环境可加限制

---

## 🧪 测试检查清单

### 后端测试
- [ ] 认证用户才能操作自己的数据
- [ ] 其他用户无法编辑/删除他人数据
- [ ] 分页正确工作
- [ ] 空列表正确返回
- [ ] 错误状态码正确（404, 403 等）

### 前端测试
- [ ] 网络超时处理
- [ ] 加载状态显示
- [ ] 错误提示正确
- [ ] 移动端响应式布局
- [ ] 表单验证完整

---

## 🚀 部署前检查

### 代码质量
- [ ] 所有 console.log 移除
- [ ] 注释规范
- [ ] 没有硬编码 URL
- [ ] 敏感信息用环境变量

### 性能
- [ ] 列表加分页（单页不超过 20 条）
- [ ] 图片压缩
- [ ] API 响应时间 < 2s

### 安全
- [ ] SQL 注入防护（DRF 自动）
- [ ] XSS 防护（Vue 自动）
- [ ] CSRF Token 配置
- [ ] 输入验证

### 文档
- [ ] API 文档更新
- [ ] README 更新
- [ ] 环境变量说明

---

## 📞 常见问题

### Q1: 如何测试消息系统？
A: 创建两个测试账户，相互发送消息，检查对话列表和消息内容

### Q2: 图片上传大小限制？
A: 建议 5MB 以内，前端验证，后端也验证

### Q3: 学信网认证如何处理失败？
A: 保存认证状态，允许用户重试，给出清晰的错误提示

### Q4: 删除帖子是物理删除还是软删除？
A: 建议软删除（设置 is_active=False），保留数据用于数据分析

---

## 🔗 相关链接

- [项目架构文档](ARCHITECTURE.md)
- [完整开发规划](DEVELOPMENT_PLAN.md)
- [GitHub 仓库](https://github.com/JacobTang-handsome/my-tutor-platform)

---

**版本**: v1.0  
**更新**: 2026-04-07
