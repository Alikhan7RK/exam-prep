FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# The SQLite database lives on a volume so data survives restarts.
ENV DJANGO_DB_NAME=/data/db.sqlite3
RUN mkdir -p /data

EXPOSE 8000

# Development server: fine for trying the app locally, not for production.
CMD ["sh", "-c", "python manage.py migrate --no-input && python manage.py runserver 0.0.0.0:8000"]
