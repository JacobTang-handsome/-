# 家教平台小程序 - 项目架构分析

## 项目概述
这是一个**微信小程序家教平台**，旨在连接大学生家教和家长。采用**前后端分离**架构，前端基于 UniApp Vue 3，后端基于 Django REST Framework。

---

## 整体架构图

```
┌─────────────────────────────────────────────┐
│         微信小程序客户端                      │
│    (UniApp Vue 3 + Tailwind CSS)            │
│  - 首页/搜索/个人中心/发布等页面               │
└──────────────────────┬──────────────────────┘
                       │ HTTP/HTTPS
                       │ (JWT 认证)
                       ▼
┌─────────────────────────────────────────────┐
│     Django REST Framework 后端               │
│  - RESTful API (DRF)                        │
│  - JWT 认证                                  │
│  - CORS 跨域配置                             │
└──────────────────┬──────────────┬───────────┘
                   │              │
                   ▼              ▼
         ┌──────────────┐  ┌─────────────┐
         │ PostgreSQL   │  │ SQLite      │
         │ (生产环境)    │  │ (开发环境)   │
         └──────────────┘  └─────────────┘
```

---

## 前端架构

### 技术栈
- **框架**: UniApp 3.0 + Vue 3
- **样式**: Tailwind CSS
- **构建工具**: Vite
- **HTTP 客户端**: 自封装 `request` 工具
- **身份认证**: JWT Token (本地存储)

### 项目结构

```
src/
├── pages/                      # 路由页面
│   ├── index/                  # 首页 - 帖子列表
│   ├── login/                  # 登录页 - 手机号+验证码
│   ├── register/               # 注册页
│   ├── search/                 # 搜索页
│   └── profile/                # 个人中心
│       ├── index.vue           # 基本信息
│       ├── posts.vue           # 我的帖子
│       ├── resume.vue          # 简历/认证
│       ├── favorites.vue       # 收藏
│       └── messages.vue        # 消息
├── api/                        # API 调用模块
│   ├── auth.js                 # 认证相关 (登录/注册)
│   ├── tutors.js               # 家教业务接口
│   └── user.js                 # 用户相关接口
├── utils/                      # 工具函数
│   ├── request.js              # HTTP 请求封装 (自动 JWT 注入)
│   └── token.js                # Token 管理
├── config.js                   # 全局配置 (API_BASE_URL)
├── App.vue                     # 应用根组件
├── main.js                     # 应用入口
├── manifest.json               # 小程序配置
└── pages.json                  # 路由配置
```

### 关键特性
- **API 基地址**: `http://10.32.21.70:8000` (开发环境)
- **HTTP 请求拦截**: 自动注入 JWT Token 到 Authorization 请求头
- **多平台支持**: 虽配置可编译多端，实际主要针对微信小程序

---

## 后端架构

### 技术栈
- **框架**: Django 4.2+ + Django REST Framework
- **认证**: Simple JWT (JWT Token)
- **数据库**: PostgreSQL (生产) / SQLite (开发)
- **ORM**: Django ORM + GeoDjango (地理位置查询)
- **CORS**: django-cors-headers
- **文件处理**: Pillow (图片)

### 项目结构

```
backend/
├── config/                     # Django 项目配置
│   ├── settings.py             # 主配置 (数据库、应用、中间件)
│   ├── urls.py                 # 全局路由
│   ├── asgi.py                 # ASGI 配置
│   └── wsgi.py                 # WSGI 配置
├── users/                      # 用户应用
│   ├── models.py               # CustomUser (微信 openid 主键)
│   ├── serializers.py          # API 序列化器
│   ├── views.py                # API 视图 (JWT 认证)
│   ├── urls.py                 # 路由 (/api/...)
│   └── migrations/             # 数据库迁移
├── tutors/                     # 家教业务应用
│   ├── models.py               # UserProfile、Post、Favorite 等
│   ├── serializers.py          # DRF 序列化器
│   ├── views.py                # ViewSet (PostViewSet 等)
│   ├── urls.py                 # 路由 (/api/v1/...)
│   └── migrations/             # 数据库迁移
├── wallet/                     # 钱包/支付应用
│   ├── models.py               # 余额、交易记录
│   ├── services.py             # 业务逻辑
│   ├── urls.py                 # 路由
│   └── migrations/             # 数据库迁移
├── db.sqlite3                  # 开发环境数据库
├── manage.py                   # Django CLI
└── requirements.txt            # Python 依赖
```

### 核心应用说明

#### users 应用
- **CustomUser 模型**: 继承 Django AbstractUser
  - 主键: `wechat_openid` (微信静默登录)
  - 业务唯一标识: `phone` (手机号)
  - 支持微信头像、昵称绑定
  
- **认证方式**: JWT Token (Simple JWT)
- **路由前缀**: `/api/`

#### tutors 应用
- **UserProfile 模型**: 用户画像补充
  - 实名认证字段: `is_chsi_verified` (学信网验证)
  - 地理位置: `location` (PointField - 用于距离计算)
  
- **Post 模型**: 统一信息帖子表
  - 双向发布: `post_type = ['parent' | 'student']`
  - 地理位置支持: 距离筛选
  - 解锁机制: `unlock_fee` (付费查看联系方式)
  - 软删除: `is_active` 标志
  
- **其他模型**: Favorite (收藏), UnlockRecord (解锁记录), UserMessage (消息)
- **路由前缀**: `/api/v1/` (版本化)

#### wallet 应用
- **余额管理**: 用户钱包
- **交易记录**: 充值/消费流水
- **支付集成**: (预留接口)

### API 路由设计

```
POST   /api/users/register/              # 注册
POST   /api/users/login/                 # 登录 (JWT token 获取)
POST   /api/users/refresh/               # 刷新 token
GET    /api/users/me/                    # 获取当前用户信息

GET    /api/v1/posts/                    # 获取帖子列表 (分页)
POST   /api/v1/posts/                    # 创建帖子 (需认证)
GET    /api/v1/posts/{id}/               # 获取帖子详情
PATCH  /api/v1/posts/{id}/               # 更新帖子
DELETE /api/v1/posts/{id}/               # 删除帖子

GET    /api/v1/user-profiles/            # 获取用户画像 (当前用户)
PATCH  /api/v1/user-profiles/{id}/       # 更新用户画像

GET    /api/wallet/balance/              # 获取余额
POST   /api/wallet/recharge/             # 充值
```

---

## 前后端通信协议

### 请求格式

```javascript
// 前端发起请求
axios({
  url: 'http://10.32.21.70:8000/api/v1/posts/',
  method: 'GET',
  headers: {
    'Authorization': 'Bearer <jwt_token>',
    'Content-Type': 'application/json'
  }
})
```

### 响应格式

```json
// 成功响应 (200)
{
  "results": [
    {
      "id": 1,
      "author": 1,
      "subject": "高中数学补课",
      "content": "...",
      "post_type": "student",
      "location": null,
      "unlock_fee": "50.00",
      "created_at": "2026-01-15T10:30:00Z"
    }
  ],
  "count": 10,
  "next": "...",
  "previous": null
}

// 错误响应 (400/401/403/500)
{
  "detail": "Authentication credentials were not provided."
}
```

### 认证流程

```
1. 小程序启动 → 获取 wechat_code
           ↓
2. 前端调用 /api/users/register/ 或 /api/users/login/
           ↓
3. 后端返回 JWT Token (access + refresh)
           ↓
4. 前端保存 Token 到本地存储
           ↓
5. 后续请求自动在 Header 中注入 Token
           ↓
6. Token 过期时自动调用 refresh 获取新 Token
```

---

## 数据库设计

### 核心表关系

```
users_customuser (用户表)
├── wechat_openid (PK, 唯一)
├── phone (唯一业务标识)
├── avatar_url
└── nickname

user_profile (用户画像)
├── user_id (FK → users_customuser)
├── real_name
├── is_chsi_verified
└── location (地理位置)

post (信息帖子)
├── id (PK)
├── author_id (FK → users_customuser)
├── post_type (parent | student)
├── subject
├── content
├── location (地理位置)
├── unlock_fee
└── is_active

favorite (收藏)
├── user_id (FK)
└── post_id (FK)

unlock_record (解锁记录)
├── user_id (FK)
├── post_id (FK)
└── unlocked_at
```

### 地理位置查询
- 使用 GeoDjango `PointField(geography=True)`
- 支持按距离排序、距离筛选
- 示例: 找"我周围 5km 内的家教信息"

---

## 安全特性

### 认证与授权
- ✅ JWT Token 认证 (Simple JWT)
- ✅ CORS 跨域配置 (允许特定域名)
- ✅ CSRF 保护 (Django 内置)

### 数据保护
- ✅ 密码字段加密 (Django 默认)
- ✅ 微信 openid 唯一索引 (防重复绑定)
- ✅ 手机号唯一索引 (业务主键)

### API 安全
- ✅ 部分接口需认证 (IsAuthenticated 权限)
- ✅ 用户只能访问自己的资源 (IsOwner 权限)

---

## 开发与部署环境

### 开发环境
- **数据库**: SQLite (`db.sqlite3`)
- **API 地址**: `http://10.32.21.70:8000` (局域网)
- **前端热更新**: Vite dev server
- **后端调试**: Django runserver

### 生产环境
- **数据库**: PostgreSQL (配置在 settings.py)
- **API 地址**: 生产域名 (HTTPS)
- **前端构建**: `npm run build:mp-weixin`
- **后端部署**: Gunicorn + Nginx

### 环境变量配置

```bash
# .env (后端)
DJANGO_SECRET_KEY=xxx
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=tutorapi.example.com
DATABASE_URL=postgresql://user:pass@host:5432/db_name
```

---

## 功能模块对应

| 功能 | 前端页面 | 后端 API | 数据库表 |
|------|---------|---------|---------|
| 用户注册/登录 | login.vue, register.vue | /api/users/register/ | customuser |
| 浏览帖子 | index.vue | GET /api/v1/posts/ | post |
| 发布帖子 | (profile/posts.vue 中) | POST /api/v1/posts/ | post |
| 搜索帖子 | search.vue | GET /api/v1/posts/?search=xxx | post |
| 个人信息 | profile/index.vue | GET /api/users/me/ | customuser, user_profile |
| 我的帖子 | profile/posts.vue | GET /api/v1/posts/?mine=1 | post |
| 我的收藏 | profile/favorites.vue | GET /api/v1/favorites/ | favorite |
| 消息通知 | profile/messages.vue | GET /api/v1/messages/ | user_message |
| 简历/认证 | profile/resume.vue | PATCH /api/v1/user-profiles/ | user_profile |
| 钱包管理 | (待实现) | GET /api/wallet/balance/ | (wallet 模型) |

---

## 扩展点与优化建议

### 已预留的扩展
1. **地理位置查询**: PointField 已配置，可直接使用距离筛选
2. **付费解锁**: unlock_fee + unlock_record 表已建立
3. **学信网认证**: is_chsi_verified + chsi_code 字段已预留
4. **钱包系统**: wallet 应用已创建，支付逻辑待接入

### 优化方向
1. **缓存**: 热门帖子、用户画像可使用 Redis 缓存
2. **异步任务**: Celery + Redis 处理验证码发送、学信网认证
3. **消息推送**: 集成微信服务通知，实时消息提醒
4. **图片上传**: 集成 OSS (阿里云) 或 COS (腾讯云)
5. **全文搜索**: 使用 Elasticsearch 提升搜索性能
6. **监控日志**: Sentry 异常监控，ELK 日志分析

---

## 快速启动指南

### 前端
```bash
# 安装依赖
npm install

# 开发运行 (H5/小程序)
npm run dev:h5              # H5 版本
npm run dev:mp-weixin       # 微信小程序

# 生产构建
npm run build:mp-weixin     # 微信小程序
```

### 后端
```bash
# 安装依赖
pip install -r requirements.txt

# 数据库迁移
python manage.py migrate

# 启动服务
python manage.py runserver 0.0.0.0:8000

# 创建超级用户 (管理后台)
python manage.py createsuperuser
```

---

## 关键配置文件速查

| 文件 | 说明 |
|------|------|
| [package.json](package.json) | 前端依赖、构建脚本 |
| [vite.config.js](vite.config.js) | Vite 构建配置 |
| [tailwind.config.js](tailwind.config.js) | 样式配置 |
| [src/config.js](src/config.js) | 前端 API 地址 |
| [backend/config/settings.py](backend/config/settings.py) | Django 主配置 |
| [backend/config/urls.py](backend/config/urls.py) | 后端路由 |
| [backend/requirements.txt](backend/requirements.txt) | 后端依赖 |

---

**文档生成时间**: 2026-04-07  
**项目名**: 家教平台小程序  
**架构版本**: v1.0
