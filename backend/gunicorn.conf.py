"""Gunicorn settings for production: gunicorn config.wsgi (this file is read automatically)."""
import os

# Hosting platforms such as Render and Railway tell the app which port to use in PORT.
bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"

# WEB_CONCURRENCY sets the number of worker processes (gunicorn reads it itself);
# 2 suits a small free-tier instance.
workers = int(os.environ.get('WEB_CONCURRENCY', '2'))

# PDF uploads can take a while to parse.
timeout = int(os.environ.get('GUNICORN_TIMEOUT', '60'))

# Log requests and errors to the console, where the platform collects them.
accesslog = '-'
errorlog = '-'

# Trust X-Forwarded-* headers from the platform's proxy.
forwarded_allow_ips = os.environ.get('FORWARDED_ALLOW_IPS', '*')
