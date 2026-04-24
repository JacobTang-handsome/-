# Backend Runtime Notes

后端生产镜像入口已迁移到仓库根目录 `Dockerfile`。

## 生产服务命令

```bash
./scripts/run-production-service.sh web
./scripts/run-production-service.sh worker
./scripts/run-production-service.sh beat
```

## 生产要求

- `DJANGO_ENV=production`
- `DJANGO_DEBUG=False`
- 外部 PostgreSQL
- 外部 Redis
- `MEDIA_FILE_STORAGE=cos`
- COS 变量完整可用

## 本地开发

如果仍在 `backend/` 目录单独启动 Django，继续使用：

```bash
python manage.py migrate
python manage.py runserver
```

本地开发默认允许：

- 本地文件存储
- locmem cache
- 没有 Redis 时不启用异步任务
