#!/usr/bin/env bash
set -euo pipefail

# 直接写死你现在的项目主目录，绝不迷路
PROJECT_DIR="/home/ubuntu/my-tutor-platform-app"

set -a
if [ -f "${PROJECT_DIR}/.env" ]; then
  # shellcheck disable=SC1091
  . "${PROJECT_DIR}/.env"
fi
set +a

# 备份存放位置也统一放到主目录下
BACKUP_DIR="${PROJECT_DIR}/backups/postgres"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-7}"
TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
FILE_NAME="${POSTGRES_DB:-postgres}-${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"

# 【关键修改】这里的服务名从 postgres 改成了 db
docker compose --env-file "${PROJECT_DIR}/.env" -f "${PROJECT_DIR}/docker-compose.yml" exec -T db \
  pg_dump -U "${POSTGRES_USER:-postgres}" -d "${POSTGRES_DB:-postgres}" --no-owner --no-privileges \
  | gzip > "${BACKUP_DIR}/${FILE_NAME}"

find "${BACKUP_DIR}" -type f -name "*.sql.gz" -mtime +"${BACKUP_RETENTION_DAYS}" -delete

echo "Backup created: ${BACKUP_DIR}/${FILE_NAME}"
