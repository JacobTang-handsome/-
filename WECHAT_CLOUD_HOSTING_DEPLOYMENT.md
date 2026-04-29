# WeChat Cloud Hosting Deployment Notes

## Runtime startup

- Web containers start Gunicorn directly.
- `MIGRATE_ON_STARTUP` defaults to `False`; run migrations as an explicit release step instead of during instance startup.
- The application does not generate RSA keys during startup. Configure secrets such as `DJANGO_SECRET_KEY`, `WECHAT_MINI_SECRET`, and COS credentials through cloud environment variables.

## Release steps

Run database migrations once from a one-off backend task or an operator shell in the same VPC:

```bash
cd /app
python manage.py migrate --noinput
```

Then deploy or restart the web service.

## Service scaling

Set the WeChat Cloud Hosting web service minimum instance count to `1`.

This is a cloud service setting, not an application environment variable. In the console, set:

```text
Minimum instances: 1
```

Keep maximum instances and CPU/memory settings aligned with traffic needs.
