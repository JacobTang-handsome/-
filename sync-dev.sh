#!/usr/bin/env bash
set -e

SERVER="ubuntu@101.34.242.245"
REMOTE="/home/ubuntu/my-tutor-platform-app-dev/"

EXCLUDES=(
  --exclude='.git/'
  --exclude='.env'
  --exclude='.env.*'
  --exclude='*.env'

  # 服务器本地配置/脚本，不用本地覆盖
  --exclude='docker-compose.dev.yml'
  --exclude='restart-dev.sh'

  # 前端/后端依赖
  --exclude='node_modules/'
  --exclude='venv/'
  --exclude='.venv/'
  --exclude='backend/.vendor/'

  # Python 缓存/测试缓存
  --exclude='__pycache__/'
  --exclude='*.pyc'
  --exclude='.pytest_cache/'
  --exclude='.mypy_cache/'
  --exclude='.ruff_cache/'
  --exclude='.coverage'
  --exclude='htmlcov/'

  # 构建产物
  --exclude='dist/'
  --exclude='build/'

  # 日志、备份、临时文件
  --exclude='logs/'
  --exclude='backups/'
  --exclude='tmp/'

  # Celery 本地运行时文件
  --exclude='backend/celerybeat-schedule'
  --exclude='backend/media/'
)

echo "========== DRY RUN：预览同步 =========="

rsync -azn --delete --itemize-changes \
  "${EXCLUDES[@]}" \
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
  "${EXCLUDES[@]}" \
  ./ \
  "$SERVER:$REMOTE"

echo "========== 远程重启 dev backend =========="

ssh "$SERVER" "cd /home/ubuntu/my-tutor-platform-app-dev && ./restart-dev.sh"

echo "========== 完成 =========="
echo "dev 后端已同步并重启。"