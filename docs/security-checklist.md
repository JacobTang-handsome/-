# Security Checklist

- PostgreSQL is not exposed to public internet.
- Redis is not exposed to public internet and has a password.
- All user APIs require JWT unless explicitly public.
- Admin/audit endpoints require admin or superuser role.
- Users can only update their own profile/resume/orders.
- Payment status is changed only by backend callback after signature verification.
- Payment callback processing is idempotent.
- File uploads use COS direct upload, with MIME, extension, size, and owner prefix validation.
- Backend stores file metadata only, not uploaded file bytes.
- Production logs must not print openid, phone numbers, database passwords, payment keys, or COS secrets.
- Docker logs are limited to `10m` x `3` files.
- Local database backups are retained for 7 days and should be uploaded to COS.
- Run `docker image prune -f` and `journalctl --vacuum-time=7d` regularly on the 40GB server.

