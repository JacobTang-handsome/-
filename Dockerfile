FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DJANGO_SETTINGS_MODULE=config.settings
ENV DJANGO_ENV=build
ENV DJANGO_DEBUG=False
ENV MEDIA_FILE_STORAGE=local
ENV PORT=80

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        binutils \
        gcc \
        gdal-bin \
        libgdal-dev \
        libgeos-dev \
        libproj-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY backend/ /app/

RUN chmod +x /app/scripts/run-production-service.sh \
    && python manage.py collectstatic --noinput

EXPOSE 80

CMD ["/app/scripts/run-production-service.sh", "web"]
