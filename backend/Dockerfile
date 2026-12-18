# Production image for the Django API: gunicorn, WhiteNoise, a non-root user.
#   docker build -t exam-prep-backend ./backend
#   docker run -p 8000:8000 -e DJANGO_SECRET_KEY=... -e DATABASE_URL=... exam-prep-backend
# See .env.example for every setting.

# 1. Install the dependencies into a virtualenv that the final image copies.
FROM python:3.12-slim AS build
ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /venv
COPY requirements.txt /tmp/requirements.txt
RUN /venv/bin/pip install -r /tmp/requirements.txt

# 2. The runtime image: no build tools, no pip cache, runs as an unprivileged user.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH=/venv/bin:$PATH \
    DJANGO_DEBUG=0 \
    PORT=8000 \
    # SQLite fallback when DATABASE_URL is not set; mount a volume at /data to keep it.
    DJANGO_DB_NAME=/data/db.sqlite3

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --create-home --home-dir /home/app app \
    && mkdir -p /data \
    && chown app:app /data

WORKDIR /app
COPY --from=build /venv /venv
COPY . .
# Static files (admin, API docs) are collected into the image; WhiteNoise serves them.
# The key is only needed for Django to start and is not kept in the image.
RUN DJANGO_SECRET_KEY=collectstatic-only python manage.py collectstatic --no-input

USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "healthcheck.py"]
# Applies migrations (unless DJANGO_MIGRATE_ON_START=0), then runs the command.
ENTRYPOINT ["sh", "/app/docker-entrypoint.sh"]
# Settings in gunicorn.conf.py: PORT, WEB_CONCURRENCY, GUNICORN_TIMEOUT.
CMD ["gunicorn", "config.wsgi"]
