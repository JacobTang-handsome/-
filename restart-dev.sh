#!/usr/bin/env bash
set -e

cd /home/ubuntu/my-tutor-platform-app-dev

docker compose -f docker-compose.dev.yml -p my_tutor_dev restart backend

docker compose -f docker-compose.dev.yml -p my_tutor_dev ps

echo "dev backend 已重启。"
