#!/bin/sh
set -eu

ROLE="${1:-${SERVICE_ROLE:-web}}"

case "$ROLE" in
  web)
    if [ "${MIGRATE_ON_STARTUP:-False}" = "True" ]; then
      echo "Running Django migrations before starting web service..."
      python manage.py migrate --noinput
    fi
    exec gunicorn config.wsgi:application \
      --bind "${GUNICORN_HOST:-0.0.0.0}:${PORT:-80}" \
      --workers "${GUNICORN_WORKERS:-3}" \
      --timeout "${GUNICORN_TIMEOUT:-60}" \
      --log-level "${GUNICORN_LOG_LEVEL:-info}"
    ;;
  worker)
    exec celery -A config worker --loglevel "${CELERY_LOG_LEVEL:-info}"
    ;;
  beat)
    exec celery -A config beat --loglevel "${CELERY_LOG_LEVEL:-info}"
    ;;
  *)
    echo "Unknown service role: $ROLE" >&2
    exit 1
    ;;
esac
