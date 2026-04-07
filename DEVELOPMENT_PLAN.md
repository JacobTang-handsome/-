# 家教平台功能开发任务规划

## 📅 开发周期规划

**当前版本**: v1.0 - 项目架构初始化完成  
**目标版本**: v1.1 - 功能完整版  
**预期周期**: 2-3 周

---

## 🎯 功能清单

### 1️⃣ 帖子管理模块 (Posts)

**需求**: 管理用户发布的帖子（CURD 操作）

#### 后端任务
- [ ] **API 增强**
  - [ ] 创建帖子 `POST /api/v1/posts/`（已有框架，需验证）
  - [ ] 获取我的帖子 `GET /api/v1/posts/?mine=1`（已有框架）
  - [ ] 编辑帖子 `PATCH /api/v1/posts/{id}/`
  - [ ] 删除帖子 `DELETE /api/v1/posts/{id}/`
  - [ ] 上下架帖子 `PATCH /api/v1/posts/{id}/activate/`

- [ ] **权限验证**
  - [ ] 只有帖子作者可编辑/删除自己的帖子
  - [ ] 软删除实现（is_active 字段）

#### 前端任务
- [ ] **posts.vue 完整页面**
  - [ ] 显示"我的帖子"列表（分页）
  - [ ] 帖子卡片：显示标题、内容、发布时间、状态（上架/下架）
  - [ ] 编辑功能：跳转到编辑页面修改帖子
  - [ ] 删除功能：确认后删除帖子
  - [ ] 上下架切换：快速改变帖子状态
  - [ ] 发布新帖子：按钮跳转到 index 页面发布流程

- [ ] **帖子编辑页面**（待创建 `edit.vue`）
  - [ ] 表单预填充已有帖子数据
  - [ ] 编辑提交逻辑

#### 数据库
- [ ] 确保 Post 模型包含所有需要字段

---

### 2️⃣ 收藏管理模块 (Favorites)

**需求**: 用户收藏帖子，在收藏页面管理

#### 后端任务
- [ ] **API 实现**
  - [ ] 获取我的收藏 `GET /api/v1/favorites/`（分页列表）
  - [ ] 收藏帖子 `POST /api/v1/favorites/`（body: post_id）
  - [ ] 取消收藏 `DELETE /api/v1/favorites/{post_id}/`
  - [ ] 检查是否已收藏 `GET /api/v1/posts/{id}/is-favorite/`

- [ ] **FavoriteViewSet 创建**
  - [ ] ListCreateDestroyViewSet （列表/创建/删除）
  - [ ] 只能查看自己的收藏
  - [ ] 创建后返回相关帖子详情

#### 前端任务
- [ ] **favorites.vue 完整页面**
  - [ ] 显示收藏的帖子列表（分页）
  - [ ] 帖子卡片：显示标题、内容、发布人信息、收藏时间
  - [ ] 取消收藏按钮
  - [ ] 点击帖子进入详情页
  - [ ] 空状态提示

- [ ] **首页帖子卡片增强**
  - [ ] 显示"收藏"图标（已收藏则显示已填充图标）
  - [ ] 点击收藏/取消收藏（无需跳转）

#### 数据库
- [ ] Favorite 模型需字段：user_id, post_id, created_at

---

### 3️⃣ 消息系统模块 (Messages)

**需求**: 系统消息 + 用户间私信交互

#### 后端任务
- [ ] **模型设计**
  - [ ] UserMessage（系统消息）
    - [ ] sender_id (系统消息可为 null)
    - [ ] recipient_id
    - [ ] message_type (system | user_to_user)
    - [ ] title, content
    - [ ] is_read, read_at
    - [ ] created_at
  
  - [ ] PrivateMessage（用户私信）- **待创建新模型**
    - [ ] sender_id
    - [ ] recipient_id
    - [ ] content
    - [ ] is_read, read_at
    - [ ] related_post_id (可选，关联帖子)
    - [ ] created_at

- [ ] **API 实现**
  - [ ] 获取我的消息 `GET /api/v1/messages/` (系统消息+私信)
  - [ ] 获取未读消息数 `GET /api/v1/messages/unread-count/`
  - [ ] 标记为已读 `PATCH /api/v1/messages/{id}/mark-read/`
  - [ ] 删除消息 `DELETE /api/v1/messages/{id}/`
  - [ ] 发送私信 `POST /api/v1/messages/send-private/`
  - [ ] 获取与某用户的对话 `GET /api/v1/messages/conversation/{user_id}/`

- [ ] **权限验证**
  - [ ] 只能查看发给自己的消息
  - [ ] 只能删除自己的消息

#### 前端任务
- [ ] **messages.vue 页面**
  - [ ] 两个 Tab：系统消息 | 私信
  
  - [ ] **系统消息 Tab**
    - [ ] 消息列表（按时间倒序）
    - [ ] 消息卡片：标题、内容摘要、时间、已读/未读状态
    - [ ] 点击进入详情查看完整内容
    - [ ] 删除按钮
  
  - [ ] **私信 Tab**
    - [ ] 对话列表（按最后一条消息时间排序）
    - [ ] 对话卡片：用户名、最后消息预览、未读数、时间
    - [ ] 点击进入对话详情
  
  - [ ] **对话详情页面**（待创建 `chat.vue`）
    - [ ] 显示对话历史（分页）
    - [ ] 输入框和发送按钮
    - [ ] 消息气泡：显示发送者、内容、时间
    - [ ] 自动滚动到最新消息
    - [ ] 返回按钮

- [ ] **未读消息提示**
  - [ ] tabbar 消息图标显示红点（未读数 > 0）
  - [ ] 个人中心显示未读消息数

#### 数据库
- [ ] UserMessage 模型：系统消息
- [ ] PrivateMessage 模型：用户私信

---

### 4️⃣ 个人信息编辑模块 (Settings)

**需求**: 用户编辑基本个人资料

#### 后端任务
- [ ] **API 增强**
  - [ ] 获取当前用户 `GET /api/users/me/`（可能已有）
  - [ ] 更新用户信息 `PATCH /api/users/me/`
    - [ ] 可编辑字段：nickname, avatar_url, phone, bio (待新增字段)
  
  - [ ] 更新用户画像 `PATCH /api/v1/user-profiles/{id}/`
    - [ ] real_name (实名)
    - [ ] location (地理位置)

- [ ] **模型增强**
  - [ ] CustomUser 添加 `bio` 字段（个人简介，max_length=500）
  - [ ] UserProfile 可能需添加更多字段（待与简历模块协调）

#### 前端任务
- [ ] **settings 页面**（待创建 `src/pages/profile/settings.vue`）
  - [ ] 头像编辑：选择/上传头像
  - [ ] 昵称编辑：输入框
  - [ ] 手机号展示（不可编辑）
  - [ ] 个人简介：文本框
  - [ ] 地理位置：选择或手动输入
  - [ ] 保存按钮：提交更新

- [ ] **路由配置**
  - [ ] 在 profile/index.vue 中添加"编辑资料"按钮，跳转到 settings 页面

- [ ] **图片上传**
  - [ ] 集成图片选择和上传逻辑
  - [ ] 支持压缩优化

#### 数据库
- [ ] CustomUser.bio 字段（新增）
- [ ] UserProfile 字段确认

---

### 5️⃣ 简历认证模块 (Resume)

**需求**: 连接学信网 API、编辑教育信息、兴趣爱好、空闲时间等

#### 后端任务
- [ ] **模型创建** - Resume 模型
  ```python
  class Resume(models.Model):
      user = OneToOneField(CustomUser)
      # 学信网认证
      chsi_verified = BooleanField(default=False)
      chsi_code = CharField(max_length=50, blank=True)
      
      # 教育信息
      school = CharField(max_length=200)          # 学校
      major = CharField(max_length=100)            # 专业
      education_level = CharField(choices=[...])  # 学历（本科/硕士/博士）
      enrollment_year = IntegerField()            # 入学年份
      graduation_year = IntegerField()            # 毕业年份
      
      # 能力信息
      specialties = TextField()                   # 擅长领域（JSON 或逗号分隔）
      interests = TextField()                     # 兴趣爱好（JSON 或逗号分隔）
      available_time = CharField(max_length=500)  # 空闲时间描述
      
      # 审核状态
      is_verified = BooleanField(default=False)
      created_at = DateTimeField(auto_now_add=True)
      updated_at = DateTimeField(auto_now=True)
  ```

- [ ] **学信网 API 集成**（待获取 API 文档）
  - [ ] 调用学信网在线验证接口
  - [ ] 保存认证结果到 chsi_verified, chsi_code
  - [ ] 错误处理和重试逻辑

- [ ] **API 实现**
  - [ ] 获取简历 `GET /api/v1/resume/`
  - [ ] 创建/更新简历 `PUT /api/v1/resume/`
  - [ ] 启动学信网认证 `POST /api/v1/resume/verify-chsi/`
  - [ ] 获取认证状态 `GET /api/v1/resume/chsi-status/`

- [ ] **验证与权限**
  - [ ] 简历字段验证（入学年份 < 毕业年份等）
  - [ ] 只能编辑自己的简历

#### 前端任务
- [ ] **resume.vue 完整页面**
  - [ ] **学信网认证区域**
    - [ ] 显示认证状态（已认证/未认证）
    - [ ] "开始认证"按钮 → 跳转学信网
    - [ ] 认证成功提示
  
  - [ ] **教育信息表单**
    - [ ] 学校：输入框（支持下拉搜索）
    - [ ] 专业：输入框
    - [ ] 学历：下拉选择（本科/硕士/博士/其他）
    - [ ] 入学年份：日期选择
    - [ ] 毕业年份：日期选择
  
  - [ ] **能力信息表单**
    - [ ] 擅长领域：标签输入（支持多选/删除）
      - [ ] 预设标签：数学、英语、物理、化学、编程等
    - [ ] 兴趣爱好：标签输入（支持多选/删除）
    - [ ] 空闲时间：文本框或时间段选择
      - [ ] 预设：周末、工作日晚上、假期等
  
  - [ ] **保存按钮**
    - [ ] 表单验证
    - [ ] 提交 API
    - [ ] 成功提示

- [ ] **路由配置**
  - [ ] resume.vue 页面集成到 profile 路由

#### 数据库
- [ ] Resume 模型（新建）
- [ ] 数据库迁移

---

## 📊 开发优先级

### Phase 1: 基础完成 (第 1 周)
1. **帖子管理** - 完整 CURD 操作
2. **收藏系统** - 收藏/取消收藏

### Phase 2: 交互完成 (第 2 周)
3. **消息系统** - 系统消息 + 用户私信
4. **个人信息编辑** - 基本资料修改

### Phase 3: 认证完成 (第 2-3 周)
5. **简历认证** - 学信网接入 + 教育信息编辑

---

## 🔧 技术要点

### 后端
- [ ] DRF ViewSet 最佳实践
- [ ] 权限类 (IsAuthenticated, IsOwner)
- [ ] 序列化器嵌套关系处理
- [ ] 错误处理和状态码规范
- [ ] 学信网 API 集成（待调研）

### 前端
- [ ] Vue 3 Composition API 实践
- [ ] 列表分页加载
- [ ] 表单验证
- [ ] 图片上传和压缩
- [ ] 消息实时更新方案（WebSocket 或轮询）

### 数据库
- [ ] 数据库迁移管理
- [ ] 索引优化（post_type, is_active 等）
- [ ] 地理位置查询（已预留 PointField）

---

## 📝 API 规范确认

### 成功响应 (200/201)
```json
{
  "id": 1,
  "field": "value",
  ...
}
```

### 列表响应 (200) - DRF 分页
```json
{
  "count": 100,
  "next": "http://.../api/v1/posts/?page=2",
  "previous": null,
  "results": [...]
}
```

### 错误响应
```json
{
  "detail": "Error message"
}
或
{
  "field": ["Error for this field"]
}
```

---

## 🚀 启动清单

开发前需要：
- [ ] 确认学信网 API 获取和密钥配置
- [ ] 设计消息系统架构（同步/异步）
- [ ] 确认文件上传存储方案（本地/OSS）
- [ ] 协商 UI/UX 细节
- [ ] 环境变量配置更新

---

## 📌 注意事项

1. **分支管理**: 建议为每个功能创建专用分支（feature/posts, feature/messages 等）
2. **测试覆盖**: 关键 API 需要单元测试
3. **代码审查**: PR 前进行代码审查
4. **文档更新**: 完成功能后更新 API 文档和 ARCHITECTURE.md
5. **性能考虑**:
   - 列表查询需添加过滤、排序、搜索
   - 考虑缓存热门数据
   - 图片上传需优化

---

**文档版本**: v1.0  
**最后更新**: 2026-04-07  
**项目**: 家教平台小程序
