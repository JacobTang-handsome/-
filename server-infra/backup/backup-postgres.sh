#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INFRA_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

set -a
if [ -f "${INFRA_DIR}/.env" ]; then
  # shellcheck disable=SC1091
  . "${INFRA_DIR}/.env"
fi
set +a

BACKUP_DIR="${BACKUP_DIR:-${INFRA_DIR}/backups/postgres}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-7}"
TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
FILE_NAME="${POSTGRES_DB:-mytutor_db}-${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"

docker compose --env-file "${INFRA_DIR}/.env" -f "${INFRA_DIR}/docker-compose.yml" exec -T postgres \
  pg_dump -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" --no-owner --no-privileges \
  | gzip > "${BACKUP_DIR}/${FILE_NAME}"

find "${BACKUP_DIR}" -type f -name "*.sql.gz" -mtime +"${BACKUP_RETENTION_DAYS}" -delete

echo "Backup created: ${BACKUP_DIR}/${FILE_NAME}"

# Optional COS upload placeholder. Configure coscli/qcloud cli on the server first.
# coscli cp "${BACKUP_DIR}/${FILE_NAME}" "cos://${COS_BACKUP_BUCKET}/${COS_BACKUP_PREFIX}/${FILE_NAME}"

