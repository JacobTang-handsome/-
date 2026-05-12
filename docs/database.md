# Database

## Table Mapping

- `users_customuser`: users, roles, openid/unionid, phone, status flags, invite code.
- `resume`: tutor profile fields such as school, major, subject tags, intro, credential material URLs.
- `user_profile`: parent/student demand profile fields such as grade, subject, area, budget note, requirements.
- `post`: public feed for tutor offers and parent demands.
- `transactions_match_order`: matching/order lifecycle.
- `payments_payment_order` and `payments_callback_log`: payment records and idempotent callback logs.
- `transactions_referral_reward` plus user invite fields: invite cashback.
- `transactions_order_report` and `transactions_order_complaint`: reports and complaints.
- `files`: COS file metadata.

## Important Indexes

Indexes were added for high frequency filters: user/openid/phone, post type, subject, area, review status, created time, resume school/subject/status, profile subject/area, orders by participant/post/status/time, referral inviter/status, and file owner/type/time.

## Migrate

```bash
cd backend
python manage.py migrate
```

Run migrations only after PostgreSQL/PostGIS is reachable and environment variables are configured.

