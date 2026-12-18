"""Read settings from environment variables (and an optional backend/.env file)."""
import os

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
