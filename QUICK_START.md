# Quick Start

## 1. 准备环境

你可以选择两条开发路径：

- Docker 推荐路径：后端和数据库都跑在容器里
- Windows 本机兼容路径：继续使用本地 PostgreSQL 和微信开发者工具

## 2. Docker 路径

在项目根目录执行：

```bash
docker compose up --build
```

首次启动后执行：

```bash
docker compose exec backend python manage.py migrate
```

检查后端：

```bash
docker compose exec backend python manage.py check
```

## 3. Windows 本机路径

先准备好 `backend/.env`，然后在项目根目录执行：

```powershell
npm run dev:all
```

如果只想单独跑后端：

```powershell
cd backend
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

如果只想单独编译微信小程序：

```powershell
npm run dev:mp-weixin
```

## 4. 微信开发者工具

导入目录：

```text
dist/dev/mp-weixin
```

建议勾选本地调试常用选项：

- 不校验合法域名
- 不校验 TLS 版本
- 不校验证书

## 5. 当前有效接口分组

- `/api/`：`users`、`wallet`
- `/api/v1/`：`profiles`、`posts`、`interactions`、`transactions`

仓库已经移除 `tutors` 运行时兼容层，不要再新增 `tutors` 语义的接口或导入。
