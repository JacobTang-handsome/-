# My Tutor Platform

[![CI](https://github.com/JacobTang-handsome/-/actions/workflows/ci.yml/badge.svg)](https://github.com/JacobTang-handsome/-/actions/workflows/ci.yml)

CI currently includes:
- backend smoke tests for auth and `/api/health/`
- full Django backend test suite
- WeChat mini program build validation via `npm run build:mp-weixin`
- deployment image validation via `docker build`

## Cloud Hosting Architecture

The early production architecture is:

```text
WeChat mini program (src/)
  -> WeChat Cloud Hosting backend (backend/)
  -> self-owned lightweight server PostgreSQL/PostGIS + Redis (server-infra/)
  -> Tencent COS object storage
```

Start here for deployment and operations:

- [Architecture](docs/architecture.md)
- [Environment variables](docs/env.md)
- [Database mapping and migrations](docs/database.md)
- [Deployment steps](docs/deployment.md)
- [Security checklist](docs/security-checklist.md)
- [Server infrastructure](server-infra/README.md)

一个面向微信小程序场景的家教信息平台，前端使用 `uni-app + Vue 3`，后端使用 `Django + DRF + PostGIS`。当前仓库已经演进为前后端一体项目，支持内容发布、个人资料管理、地理位置能力、交易相关流程，以及面向微信云托管/容器平台的生产部署。

## 项目定位

`my-tutor-app` 主要服务两类角色：

- 需要寻找家教、发布需求的用户
- 提供授课服务、维护个人资料与认证材料的教师/陪练类用户

项目目标不是单纯的信息展示，而是围绕“发布需求、完善资料、基于位置筛选、建立互动、沉淀交易能力”搭建完整业务闭环。

## 当前技术栈

### 前端

- `uni-app`
- `Vue 3`
- `Vite`
- `Tailwind CSS`
- 目标平台以微信小程序为主，保留多端构建能力

### 后端

- `Django`
- `Django REST Framework`
- `PostgreSQL + PostGIS`
- `Redis + Celery`
- `WhiteNoise`
- `django-storages + 腾讯云 COS`

## 当前功能模块

### 前端页面

当前小程序端页面主要包括：

- 首页与启动页
- 登录与注册
- 帖子发布与浏览
- 搜索与筛选
- 个人中心与资料页

### 后端应用

当前实际启用的 Django 业务模块包括：

- `users`：登录、鉴权、基础用户信息
- `profiles`：用户资料、简历、教师认证材料
- `posts`：需求/供给类内容发布与管理
- `locations`：地理位置与附近能力
- `interactions`：互动行为、收藏/关系类能力
- `transactions`：交易流程相关接口
- `wallet`：钱包与余额相关接口

## API 结构

项目当前对外接口以如下路径组织：

- `/api/health/`：健康检查
- `/api/`：用户、钱包等基础接口
- `/api/v1/`：位置、资料、帖子、互动、交易等业务接口

## 生产部署架构

仓库已经完成面向代码仓自动构建平台的生产容器化改造，默认采用同一镜像复用多服务的方式部署：

- `web`：Django + Gunicorn，对外提供 HTTP 服务
- `worker`：Celery Worker，处理异步任务
- `beat`：Celery Beat，处理定时任务

生产环境默认依赖：

- 外部托管 `PostgreSQL/PostGIS`
- 外部托管 `Redis`
- 腾讯云 `COS` 作为媒体文件存储

仓库根目录提供生产用 [Dockerfile](C:/Users/28574/Documents/trae_projects/espanol%20words/my-tutor-app/Dockerfile)，适配微信云托管这类直接从代码仓构建镜像的平台。

## 本地开发

### 前端

安装依赖：

```bash
npm install
```

启动微信小程序开发：

```bash
npm run dev:mp-weixin
```

构建微信小程序：

```bash
npm run build:mp-weixin
```

### 后端

进入后端目录并安装依赖：

```bash
cd backend
pip install -r requirements.txt
```

执行迁移并启动开发服务：

```bash
python manage.py migrate
python manage.py runserver
```

### 使用 Docker Compose 联调

根目录的 `docker-compose.yml` 现在仅用于本地开发联调，不作为生产部署入口：

```bash
docker compose up --build
docker compose exec backend python manage.py migrate
```

## 生产环境变量

生产环境至少需要配置以下几组变量：

### Django

- `DJANGO_ENV=production`
- `DJANGO_DEBUG=False`
- `DJANGO_SECRET_KEY`
- `DJANGO_ALLOWED_HOSTS`
- `DJANGO_CSRF_TRUSTED_ORIGINS`

### PostgreSQL / PostGIS

- `POSTGRES_HOST`
- `POSTGRES_PORT`
- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`

### Redis / Celery

- `REDIS_URL`
- `CACHE_URL`
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `ASYNC_TASKS_ENABLED=True`

### COS

- `MEDIA_FILE_STORAGE=cos`
- `COS_SECRET_ID`
- `COS_SECRET_KEY`
- `COS_BUCKET`
- `COS_REGION`
- `COS_BASE_URL`

完整示例见 [backend/.env.example](C:/Users/28574/Documents/trae_projects/espanol%20words/my-tutor-app/backend/.env.example)。

## 小程序内网访问

当前小程序前端已适配微信云托管 `wx.cloud.callContainer` 内网调用模式，适用于只在微信小程序内访问后端服务的场景。

前端构建时请在 `.env.local` 中至少配置：

```bash
VITE_USE_WECHAT_CLOUD_CONTAINER=true
VITE_WECHAT_CLOUD_SERVICE_NAME=django-1j7i
```

如需显式指定云开发环境 ID，再追加：

```bash
VITE_WECHAT_CLOUD_ENV_ID=your-env-id
```

启动时会在 [src/App.vue](C:/Users/28574/Documents/trae_projects/espanol%20words/my-tutor-app/src/App.vue) 初始化 `wx.cloud`，统一请求层通过 [src/utils/request.js](C:/Users/28574/Documents/trae_projects/espanol%20words/my-tutor-app/src/utils/request.js) 调用云托管服务。根据 CloudBase 文档，小程序使用 `wx.cloud.callContainer` 访问服务时无需配置服务器域名，且如果仅小程序调用，建议在服务设置中关闭公网访问。

## 仓库结构

```text
my-tutor-app/
├─ src/                 # uni-app 前端源码
├─ backend/             # Django 后端源码
├─ Dockerfile           # 生产镜像入口
├─ docker-compose.yml   # 本地联调用编排
├─ README.md
└─ PROJECT_SUMMARY.md   # 项目介绍
```

## 文档

- [PROJECT_SUMMARY.md](C:/Users/28574/Documents/trae_projects/espanol%20words/my-tutor-app/PROJECT_SUMMARY.md)：项目介绍与当前能力概览
- [backend/README.md](C:/Users/28574/Documents/trae_projects/espanol%20words/my-tutor-app/backend/README.md)：后端部署与运行说明

## 当前状态

项目目前更接近“可持续迭代中的业务原型 + 可部署后端平台”，已经具备：

- 面向微信小程序的前后端基础框架
- 基于 `PostGIS` 的位置能力接入基础
- 面向生产环境的容器化部署入口
- 基于 `Redis/Celery` 的异步任务支撑
- 基于 `COS` 的媒体文件外部化存储

如果你准备部署到微信云托管，建议优先阅读本仓库根目录 `README` 与 [backend/README.md](C:/Users/28574/Documents/trae_projects/espanol%20words/my-tutor-app/backend/README.md)，并使用外部托管的 PostgreSQL(PostGIS)、Redis 与 COS。
