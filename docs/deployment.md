# Deployment

## Local Frontend

```bash
npm install
npm run dev:mp-weixin
npm run build:mp-weixin
```

## Local Backend

```bash
cd backend
copy .env.example .env
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

## WeChat Cloud Hosting Backend

1. Build using the repository root `Dockerfile`.
2. Set environment variables from `backend/.env.example`.
3. Use `DJANGO_ENV=production`, `DJANGO_DEBUG=False`, `MEDIA_FILE_STORAGE=cos`, `GUNICORN_WORKERS=2`.
4. Configure `DATABASE_URL` and `REDIS_URL` to private server addresses.
5. Set callback URL to `/api/payments/wechat/callback/`.
6. Deploy and verify `GET /health`.

## Lightweight Server

```bash
cd server-infra
cp .env.example .env
chmod 600 .env
docker compose up -d
docker compose ps
```

Run backups:

```bash
chmod +x backup/backup-postgres.sh
backup/backup-postgres.sh
```

Restore:

```bash
gunzip -c /path/to/backup.sql.gz | docker compose exec -T postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
```

