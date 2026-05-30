#!/usr/bin/env bash
set -e

SERVER="ubuntu@101.34.242.245"
REMOTE="/home/ubuntu/my-tutor-platform-app-dev/"

echo "========== DRY RUN：预览同步 =========="

rsync -azn --delete --itemize-changes \
  --exclude='.git/' \
  --exclude='.env' \
  --exclude='.env.*' \
  --exclude='*.env' \
  --exclude='docker-compose.dev.yml' \
  --exclude='restart-dev.sh' \
  --exclude='node_modules/' \
  --exclude='venv/' \
  --exclude='.venv/' \
  --exclude='__pycache__/' \
  --exclude='*.pyc' \
  --exclude='logs/' \
  --exclude='dist/' \
  --exclude='build/' \
  --exclude='backups/' \
  ./ \
  "$SERVER:$REMOTE"

echo ""
read -p "确认同步到服务器 dev？输入 yes 继续：" CONFIRM

if [ "$CONFIRM" != "yes" ]; then
  echo "已取消同步。"
  exit 0
fi

echo "========== 正式同步 =========="

rsync -az --delete --itemize-changes \
  --exclude='.git/' \
  --exclude='.env' \
  --exclude='.env.*' \
  --exclude='*.env' \
  --exclude='docker-compose.dev.yml' \
  --exclude='restart-dev.sh' \
  --exclude='node_modules/' \
  --exclude='venv/' \
  --exclude='.venv/' \
  --exclude='__pycache__/' \
  --exclude='*.pyc' \
  --exclude='logs/' \
  --exclude='dist/' \
  --exclude='build/' \
  --exclude='backups/' \
  ./ \
  "$SERVER:$REMOTE"

echo "========== 远程重启 dev backend =========="

ssh "$SERVER" "cd /home/ubuntu/my-tutor-platform-app-dev && ./restart-dev.sh"

echo "========== 完成 =========="
echo "dev 后端已同步并重启。"