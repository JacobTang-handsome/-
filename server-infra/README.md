# Server Infrastructure

This directory is for the lightweight Ubuntu 22.04 server only. The server runs PostgreSQL/PostGIS, Redis, backups, and small ops scripts. The Django business backend runs in WeChat Cloud Hosting.

## Deploy PostgreSQL and Redis

```bash
cd server-infra
cp .env.example .env
chmod 600 .env
docker compose up -d
docker compose ps
```

Do not expose PostgreSQL or Redis to the public internet. If temporary admin access is required, use an SSH tunnel or bind ports to `127.0.0.1` only.

## Connection Strings

Use private network/VPN/secure tunnel values in WeChat Cloud Hosting:

```env
DATABASE_URL=postgres://mytutor:<password>@<private-host>:5432/mytutor_db
REDIS_URL=redis://:<password>@<private-host>:6379/0
```

## Backups

```bash
chmod +x server-infra/backup/backup-postgres.sh
server-infra/backup/backup-postgres.sh
```

Crontab example for daily 03:20 backup:

```cron
20 3 * * * /path/to/project/server-infra/backup/backup-postgres.sh >> /var/log/yuntiange-postgres-backup.log 2>&1
```

Local backups are retained for 7 days by default. Add a COS upload command in the marked section after configuring `coscli`.

## Restore

```bash
gunzip -c /backups/postgres/mytutor_db-YYYYMMDD-HHMMSS.sql.gz | \
  docker compose exec -T postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"
```

## 40GB Disk Care

```bash
docker system df
docker image prune -f
docker builder prune -f
journalctl --disk-usage
sudo journalctl --vacuum-time=7d
```

Uploaded user files must go to COS, never to this server.

