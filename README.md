# My Tutor Platform

微信小程序家教平台，前端使用 `uni-app + Vue 3`，后端使用 `Django + DRF + PostGIS`。

## 生产部署

仓库根目录现在提供了生产用 `Dockerfile`，面向代码仓自动构建的容器平台。

### 默认生产架构

- 一个代码仓，一个镜像
- 三个服务复用同一镜像
- `web`: `./scripts/run-production-service.sh web`
- `worker`: `./scripts/run-production-service.sh worker`
- `beat`: `./scripts/run-production-service.sh beat`
- PostgreSQL、Redis、COS 使用外部托管

### 推荐平台配置

公共环境变量至少需要：

```env
DJANGO_ENV=production
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<strong-random-secret>
DJANGO_ALLOWED_HOSTS=your-api-domain.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://your-api-domain.com

POSTGRES_HOST=<managed-postgres-host>
POSTGRES_PORT=5432
POSTGRES_DB=<db-name>
POSTGRES_USER=<db-user>
POSTGRES_PASSWORD=<db-password>

REDIS_URL=redis://<managed-redis-host>:6379/0
CACHE_URL=${REDIS_URL}
CELERY_BROKER_URL=${REDIS_URL}
CELERY_RESULT_BACKEND=${REDIS_URL}
ASYNC_TASKS_ENABLED=True

MEDIA_FILE_STORAGE=cos
COS_SECRET_ID=<cos-secret-id>
COS_SECRET_KEY=<cos-secret-key>
COS_BUCKET=<bucket-appid>
COS_REGION=<ap-region>
COS_BASE_URL=https://<bucket-appid>.cos.<region>.myqcloud.com
```

### 平台服务建议

- `web` 服务暴露 HTTP 端口 `80`
- `worker` 和 `beat` 不对外暴露端口
- `web` 健康检查使用 `GET /api/health/`
- `worker` / `beat` 使用进程存活检查或平台默认探针

### 初始化步骤

1. 配好外部 PostgreSQL、Redis、COS
2. 在平台上创建 `web`、`worker`、`beat` 三个服务
3. 三个服务都指向同一个仓库和同一个根目录 `Dockerfile`
4. `web`、`worker`、`beat` 分别设置对应启动命令
5. 首次发布后执行一次迁移：

```bash
python manage.py migrate
```

## 本地联调

根目录 `docker-compose.yml` 仅用于本地开发联调，不作为生产部署方案。

```bash
docker compose up --build
docker compose exec backend python manage.py migrate
```

本地默认：

- `DJANGO_ENV=development`
- `MEDIA_FILE_STORAGE=local`
- Postgres / Redis 由 compose 提供
- Celery 默认退回 eager/local 行为，方便开发

## 说明

- Django 静态文件现在通过 WhiteNoise 提供
- 认证材料等上传文件在生产环境默认写入腾讯云 COS
- 如果生产环境缺少关键变量，应用会在启动时直接失败，而不是静默回退到开发默认值
