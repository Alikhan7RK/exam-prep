"""Read settings from environment variables (and an optional backend/.env file)."""
import os

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

TRUE_VALUES = {'1', 'true', 'yes', 'on'}
FALSE_VALUES = {'0', 'false', 'no', 'off', ''}

# Only for local development with DEBUG on; never used when DEBUG is off.
DEV_SECRET_KEY = 'django-insecure-dev-only-change-me'


def env_bool(name, default, environ=os.environ):
    """``1/true/yes/on`` or ``0/false/no/off`` (any case); anything else is an error."""
    value = environ.get(name)
    if value is None:
        return default
    value = value.strip().lower()
    if value in TRUE_VALUES:
        return True
    if value in FALSE_VALUES:
        return False
    raise ImproperlyConfigured(f'{name} must be 1 or 0 (true or false), not {value!r}.')


def env_list(name, default='', environ=os.environ):
    """A comma-separated list, with blanks and surrounding spaces removed."""
    return [item.strip() for item in environ.get(name, default).split(',') if item.strip()]


def env_origins(name, default='', environ=os.environ):
    """A comma-separated list of origins such as https://exam-prep.vercel.app.

    A trailing slash, easy to paste from the browser's address bar, is removed: an origin
    has none, and django-cors-headers refuses to start with one.
    """
    return [origin.rstrip('/') for origin in env_list(name, default, environ)]


def allowed_hosts(environ=os.environ):
    """DJANGO_ALLOWED_HOSTS, plus the service's own host name on Render.

    Render sets RENDER_EXTERNAL_HOSTNAME (e.g. exam-prep-api.onrender.com) and sends it
    as the Host of its health checks, so it is always allowed there.
    """
    hosts = env_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1', environ)
    render_host = environ.get('RENDER_EXTERNAL_HOSTNAME', '').strip()
    if render_host and render_host not in hosts:
        hosts.append(render_host)
    return hosts


def secret_key(debug, environ=os.environ):
    """DJANGO_SECRET_KEY; required when DEBUG is off, a fixed dev key otherwise."""
    key = environ.get('DJANGO_SECRET_KEY', '').strip()
    if key:
        return key
    if debug:
        return DEV_SECRET_KEY
    raise ImproperlyConfigured(
        'DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is off. Generate one with: '
        'python -c "from django.core.management.utils import get_random_secret_key; '
        'print(get_random_secret_key())"'
    )


def database(base_dir, environ=os.environ):
    """The default database: DATABASE_URL (e.g. PostgreSQL) or else a local SQLite file.

    DJANGO_DB_NAME picks the SQLite file (the E2E tests use a throwaway one).
    """
    url = environ.get('DATABASE_URL', '').strip()
    if not url:
        return {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': environ.get('DJANGO_DB_NAME', base_dir / 'db.sqlite3'),
        }
    config = dj_database_url.parse(
        url,
        # Reuse connections for 10 minutes, checking they are still alive first.
        conn_max_age=600,
        conn_health_checks=True,
    )
    options = config.setdefault('OPTIONS', {})
    # DATABASE_SSL_REQUIRE=1 asks for TLS, but keeps a stricter sslmode from the URL
    # (verify-ca, verify-full). Neon's URLs already carry ?sslmode=require.
    if env_bool('DATABASE_SSL_REQUIRE', False, environ) and options.get('sslmode') not in (
        'verify-ca',
        'verify-full',
    ):
        options['sslmode'] = 'require'
    # Neon's pooled host (ep-...-pooler...) is PgBouncer in transaction mode, where a
    # server-side cursor can't outlive its transaction; Django then needs them off.
    pooled = '-pooler.' in (config.get('HOST') or '')
    config['DISABLE_SERVER_SIDE_CURSORS'] = env_bool(
        'DATABASE_DISABLE_SERVER_SIDE_CURSORS', pooled, environ
    )
    return config


def env_int(name, default, environ=os.environ):
    value = environ.get(name, '').strip()
    if not value:
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ImproperlyConfigured(f'{name} must be a whole number, not {value!r}.') from exc


def security_settings(debug, environ=os.environ):
    """HTTPS-only settings for production (DEBUG off); nothing changes in development.

    The app is expected to run behind a proxy that terminates HTTPS (Render, Railway,
    nginx) and sets X-Forwarded-Proto.
    """
    if debug:
        return {}
    preload = env_bool('DJANGO_SECURE_HSTS_PRELOAD', False, environ)
    return {
        'SECURE_PROXY_SSL_HEADER': ('HTTP_X_FORWARDED_PROTO', 'https'),
        'SECURE_SSL_REDIRECT': env_bool('DJANGO_SECURE_SSL_REDIRECT', True, environ),
        # Health checks from the platform or Docker arrive over plain HTTP.
        'SECURE_REDIRECT_EXEMPT': [r'^api/health/$'],
        'SESSION_COOKIE_SECURE': True,
        'CSRF_COOKIE_SECURE': True,
        # Start with 30 days; raise to a year (31536000) once HTTPS is known to work.
        'SECURE_HSTS_SECONDS': env_int('DJANGO_SECURE_HSTS_SECONDS', 60 * 60 * 24 * 30, environ),
        'SECURE_HSTS_INCLUDE_SUBDOMAINS': env_bool(
            'DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS', True, environ
        ),
        'SECURE_HSTS_PRELOAD': preload,
        # W021 asks for HSTS preload. Preloading is an opt-in for a domain you own (it can't
        # be done for a platform subdomain such as *.onrender.com) and is hard to undo, so the
        # warning is silenced until DJANGO_SECURE_HSTS_PRELOAD=1 turns preload on.
        'SILENCED_SYSTEM_CHECKS': [] if preload else ['security.W021'],
    }
