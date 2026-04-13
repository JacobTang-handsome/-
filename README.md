# My Tutor Platform

一个围绕家教交易闭环构建的微信小程序项目，采用前后端同仓结构：

- 前端：`uni-app + Vue 3`
- 后端：`Django + Django REST Framework + PostGIS`
- 核心业务：发帖、招聘申请、订单、押金与信息费、评价、举报、曝光排序

## 当前架构

后端运行时只保留这些领域应用：

- `users`
- `profiles`
- `posts`
- `interactions`
- `transactions`
- `wallet`

历史上的 `tutors` 目录仅保留迁移文件，不再参与运行时装配。

## 快速开始

### 方式一：Docker 推荐

1. 在项目根目录执行：

```bash
docker compose up --build
```

2. 首次启动后，在另一个终端执行迁移：

```bash
docker compose exec backend python manage.py migrate
```

3. 后端服务地址：

```text
http://127.0.0.1:8000
```

### 方式二：本机 Windows 开发

1. 在 `backend/.env` 中配置数据库连接
2. 在项目根目录执行：

```powershell
npm run dev:all
```

这条命令会：

- 检查并启动 PostgreSQL 服务
- 执行 `python manage.py migrate`
- 启动 Django 开发服务器
- 启动微信小程序编译

## 微信小程序预览

微信开发者工具导入以下目录：

```text
dist/dev/mp-weixin
```

如果页面没有刷新到最新内容，先重新编译，再在微信开发者工具里执行“清缓存”和“重新预览”。

## 常用命令

```bash
# 后端检查
cd backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test transactions

# 本机前端编译
npm run dev:mp-weixin

# Docker 迁移
docker compose exec backend python manage.py migrate
```

## 环境变量

参考模板：

```text
backend/.env.example
```

本地开发建议复制为：

```text
backend/.env
```

## 说明

- Docker 主要负责后端和 PostGIS
- 微信小程序编译仍建议在本机或 HBuilderX / 微信开发者工具中完成
- 生产部署相关的 Nginx、HTTPS、CI/CD 不在当前仓库内置范围
