#!/bin/sh
# Container start: apply database migrations, then run the given command (gunicorn).
set -e

if [ "${DJANGO_MIGRATE_ON_START:-1}" = "1" ]; then
    python manage.py migrate --no-input
fi

exec "$@"
