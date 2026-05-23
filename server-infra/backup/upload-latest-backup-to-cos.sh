#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INFRA_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$INFRA_DIR"

set -a
source .env
set +a

BACKUP_DIR="${BACKUP_DIR:-/home/ubuntu/backups/postgres}"
COS_BACKUP_PREFIX="${COS_BACKUP_PREFIX:-backups/postgres}"

LATEST_FILE="$(ls -t "$BACKUP_DIR"/"${POSTGRES_DB}"-*.sql.gz 2>/dev/null | head -n 1)"

if [ -z "${LATEST_FILE:-}" ]; then
  echo "No backup file found in $BACKUP_DIR" >&2
  exit 1
fi

if [ -z "${COS_SECRET_ID:-}" ] || [ -z "${COS_SECRET_KEY:-}" ] || [ -z "${COS_BACKUP_BUCKET:-}" ] || [ -z "${COS_BACKUP_REGION:-}" ]; then
  echo "COS backup variables are not configured." >&2
  exit 1
fi

OBJECT_KEY="${COS_BACKUP_PREFIX%/}/$(basename "$LATEST_FILE")"
ENDPOINT_URL="https://cos.${COS_BACKUP_REGION}.myqcloud.com"
AWS_CONFIG_DIR="$(mktemp -d)"

cat > "$AWS_CONFIG_DIR/config" <<CONFIG
[default]
region = ${COS_BACKUP_REGION}
s3 =
    addressing_style = virtual
    signature_version = s3v4
CONFIG

echo "Uploading $LATEST_FILE to cos://${COS_BACKUP_BUCKET}/${OBJECT_KEY}"

sudo docker run --rm \
  -e AWS_ACCESS_KEY_ID="$COS_SECRET_ID" \
  -e AWS_SECRET_ACCESS_KEY="$COS_SECRET_KEY" \
  -e AWS_CONFIG_FILE=/aws/config \
  -v "$AWS_CONFIG_DIR:/aws:ro" \
  -v "$BACKUP_DIR:/backup:ro" \
  amazon/aws-cli \
  --endpoint-url "$ENDPOINT_URL" \
  s3 cp "/backup/$(basename "$LATEST_FILE")" "s3://${COS_BACKUP_BUCKET}/${OBJECT_KEY}"

rm -rf "$AWS_CONFIG_DIR"

echo "COS upload complete."
