<<<<<<< HEAD
# 家教平台小程序

这是一个使用 UniApp Vue 3 + Tailwind CSS 开发的家教平台微信小程序，旨在连接大学生家教和家长，双方可以发布和浏览图文信息。

## 功能特点

- 📱 微信小程序端，跨平台支持
- 🎨 现代化 UI 设计，使用 Tailwind CSS
- 🔐 手机号验证码登录/注册
- 🏠 首页帖子列表，展示家教信息
- 🔍 搜索功能，支持热门搜索标签
- 👤 个人中心，管理个人信息
- 📝 发布功能，分享家教信息

## 技术栈

- **前端框架**: UniApp Vue 3
- **样式方案**: Tailwind CSS
- **构建工具**: Vite
- **小程序平台**: 微信小程序

## 项目结构

```
my-tutor-app/
├── src/
│   ├── pages/            # 页面目录
│   │   ├── index/        # 首页
│   │   ├── login/        # 登录页
│   │   ├── register/     # 注册页
│   │   ├── search/       # 搜索页
│   │   └── profile/      # 个人中心
│   ├── static/           # 静态资源
│   ├── App.vue           # 应用入口
│   ├── main.js           # 主文件
│   ├── manifest.json     # 应用配置
│   └── pages.json        # 页面配置
├── .gitignore            # Git 忽略文件
├── index.html            # HTML 模板
├── package.json          # 项目依赖
├── postcss.config.cjs    # PostCSS 配置
├── tailwind.config.js    # Tailwind CSS 配置
└── vite.config.js        # Vite 配置
```

## 安装与运行

### 环境要求

- Node.js 14+
- npm 6+
- 微信开发者工具

### 安装步骤

1. **克隆项目**

```bash
git clone https://github.com/JacobTang-handsome/-.git
cd my-tutor-app
```

2. **安装依赖**

```bash
npm install
```

3. **运行开发服务器**

```bash
# 微信小程序开发模式
npm run dev:mp-weixin

# H5 开发模式
npm run dev:h5
```

4. **在微信开发者工具中导入**

打开微信开发者工具，选择「导入项目」，导入 `dist/dev/mp-weixin` 目录。

### 构建生产版本

```bash
# 构建微信小程序
npm run build:mp-weixin

# 构建 H5
npm run build:h5
```

## 功能说明

### 首页
- 展示家教帖子列表
- 支持下拉刷新
- 点击帖子查看详情

### 登录/注册
- 手机号验证码登录
- 新用户注册
- 忘记密码功能

### 搜索
- 支持关键词搜索
- 热门搜索标签
- 搜索结果展示

### 个人中心
- 个人信息展示
- 我的帖子管理
- 我的收藏
- 个人设置

## 注意事项

- 本项目使用 Tailwind CSS v3，已配置 weapp-tailwindcss 插件确保在微信小程序中正常运行
- 开发环境下，使用 `npm run dev:mp-weixin` 命令启动开发服务器
- 生产环境下，使用 `npm run build:mp-weixin` 命令构建生产版本

## 贡献

欢迎提交 Issue 和 Pull Request 来改进这个项目！

## 许可证

MIT
=======
# -
>>>>>>> 9721dbcaecc3aa28930beadbe00247b1bfd6b8da
