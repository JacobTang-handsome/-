# Environment Variables

## Backend Required

```env
DATABASE_URL=postgres://mytutor:<password>@<private-host>:5432/mytutor_db
REDIS_URL=redis://:<password>@<private-host>:6379/0

WECHAT_APPID=
WECHAT_SECRET=
WECHAT_MCH_ID=
WECHAT_PAY_KEY=
WECHAT_PAY_CERT=

COS_SECRET_ID=
COS_SECRET_KEY=
COS_BUCKET=
COS_REGION=
COS_UPLOAD_PREFIX=yuntiange

JWT_SECRET=
API_INTERNAL_SECRET=

NODE_ENV=production
PORT=80
DJANGO_ENV=production
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=
DJANGO_ALLOWED_HOSTS=
MEDIA_FILE_STORAGE=cos
GUNICORN_WORKERS=2
DB_CONN_MAX_AGE=30
```

`DATABASE_URL` is preferred. `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT` remain supported for local compose.

Never commit real secrets. Fill real values in WeChat Cloud Hosting environment variables, server `server-infra/.env`, and local ignored `.env` files only.

