"""Docker HEALTHCHECK: exit 0 if GET /api/health/ answers 200, 1 otherwise."""
import os
import sys
import urllib.request


def main():
    port = os.environ.get('PORT', '8000')
    # Django only answers to its allowed hosts (see config.env.allowed_hosts), so send one:
    # Render's host name if there is one, else the first of DJANGO_ALLOWED_HOSTS.
    hosts = [os.environ.get('RENDER_EXTERNAL_HOSTNAME', '').strip()]
    hosts += [h.strip() for h in os.environ.get('DJANGO_ALLOWED_HOSTS', '').split(',')]
    host = next((h.lstrip('.') for h in hosts if h and h != '*'), 'localhost')
    request = urllib.request.Request(
        f'http://127.0.0.1:{port}/api/health/',
        headers={'Host': host, 'X-Forwarded-Proto': 'https'},
    )
    try:
        with urllib.request.urlopen(request, timeout=4) as response:
            return 0 if response.status == 200 else 1
    except OSError as exc:
        print(f'Health check failed: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
