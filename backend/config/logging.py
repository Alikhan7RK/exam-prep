"""Logging to the console, as plain text or one JSON object per line."""
import json
import logging
import os
from datetime import UTC, datetime

# Attributes every LogRecord has; anything else was passed with ``extra=``.
STANDARD_ATTRS = set(vars(logging.makeLogRecord({}))) | {'message', 'asctime'}


class JsonFormatter(logging.Formatter):
    """One JSON object per line, easy for log platforms to search and filter."""

    def format(self, record):
        entry = {
            'time': datetime.fromtimestamp(record.created, UTC).isoformat(timespec='milliseconds'),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        for key, value in vars(record).items():
            # Django adds the request object to some records; keep plain values only.
            plain = isinstance(value, str | int | float | bool) or value is None
            if plain and key not in STANDARD_ATTRS and not key.startswith('_'):
                entry[key] = value
        if record.exc_info:
            entry['exception'] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


def logging_config(debug, environ=os.environ):
    """LOGGING for settings.py.

    DJANGO_LOG_LEVEL sets the level (INFO by default). DJANGO_LOG_FORMAT is ``json``
    or ``plain``; it defaults to plain text with DEBUG on and JSON with DEBUG off.
    """
    level = environ.get('DJANGO_LOG_LEVEL', 'INFO').strip().upper() or 'INFO'
    fmt = environ.get('DJANGO_LOG_FORMAT', 'plain' if debug else 'json').strip().lower()
    return {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'plain': {'format': '{asctime} {levelname} {name}: {message}', 'style': '{'},
            'json': {'()': JsonFormatter},
        },
        'handlers': {
            'console': {
                'class': 'logging.StreamHandler',
                'formatter': 'json' if fmt == 'json' else 'plain',
            },
        },
        'root': {'handlers': ['console'], 'level': level},
        'loggers': {
            # Django logs through the root handler; don't print its records twice.
            'django': {'handlers': [], 'level': level, 'propagate': True},
        },
    }
