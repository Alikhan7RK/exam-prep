import json
import logging
import logging.config
import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ImproperlyConfigured
from django.db import OperationalError
from django.test import Client, SimpleTestCase, TestCase, override_settings

from config.env import (
    DEV_SECRET_KEY,
    allowed_hosts,
    database,
    env_bool,
    env_int,
    env_list,
    env_origins,
    secret_key,
    security_settings,
)
from config.logging import JsonFormatter, logging_config
from config.test_runner import QuietTestRunner

BACKEND_DIR = Path(__file__).resolve().parent.parent


class EnvBoolTests(SimpleTestCase):
    def test_true_and_false_spellings(self):
        for value in ['1', 'true', 'True', 'YES', ' on ']:
            self.assertIs(env_bool('X', False, {'X': value}), True, value)
        for value in ['0', 'false', 'No', 'off', '']:
            self.assertIs(env_bool('X', True, {'X': value}), False, value)

    def test_missing_uses_the_default(self):
        self.assertIs(env_bool('X', True, {}), True)
        self.assertIs(env_bool('X', False, {}), False)

    def test_anything_else_is_an_error(self):
        with self.assertRaisesMessage(ImproperlyConfigured, 'X must be 1 or 0'):
            env_bool('X', False, {'X': 'maybe'})


class EnvListTests(SimpleTestCase):
    def test_splits_on_commas_and_drops_blanks(self):
        environ = {'HOSTS': ' api.example.com, ,localhost,'}
        self.assertEqual(env_list('HOSTS', '', environ), ['api.example.com', 'localhost'])

    def test_default_and_empty(self):
        self.assertEqual(env_list('HOSTS', 'a,b', {}), ['a', 'b'])
        self.assertEqual(env_list('HOSTS', 'a,b', {'HOSTS': ''}), [])


class AllowedHostsTests(SimpleTestCase):
    def test_local_hosts_by_default(self):
        self.assertEqual(allowed_hosts({}), ['localhost', '127.0.0.1'])

    def test_from_the_environment(self):
        environ = {'DJANGO_ALLOWED_HOSTS': 'api.example.com'}
        self.assertEqual(allowed_hosts(environ), ['api.example.com'])

    def test_render_host_name_is_added(self):
        environ = {
            'DJANGO_ALLOWED_HOSTS': 'api.example.com',
            'RENDER_EXTERNAL_HOSTNAME': 'exam-prep-api.onrender.com',
        }
        self.assertEqual(
            allowed_hosts(environ), ['api.example.com', 'exam-prep-api.onrender.com']
        )

    def test_render_host_name_is_not_repeated(self):
        environ = {
            'DJANGO_ALLOWED_HOSTS': 'exam-prep-api.onrender.com',
            'RENDER_EXTERNAL_HOSTNAME': 'exam-prep-api.onrender.com',
        }
        self.assertEqual(allowed_hosts(environ), ['exam-prep-api.onrender.com'])


class EnvOriginsTests(SimpleTestCase):
    def test_trailing_slashes_are_removed(self):
        environ = {'ORIGINS': 'https://exam-prep.vercel.app/, http://localhost:4200'}
        self.assertEqual(
            env_origins('ORIGINS', '', environ),
            ['https://exam-prep.vercel.app', 'http://localhost:4200'],
        )

    def test_default(self):
        self.assertEqual(env_origins('ORIGINS', 'http://localhost:4200/', {}), ['http://localhost:4200'])


class SecretKeyTests(SimpleTestCase):
    def test_uses_the_environment(self):
        self.assertEqual(secret_key(False, {'DJANGO_SECRET_KEY': 's3cret'}), 's3cret')

    def test_dev_key_only_in_debug(self):
        self.assertEqual(secret_key(True, {}), DEV_SECRET_KEY)
        with self.assertRaisesMessage(ImproperlyConfigured, 'DJANGO_SECRET_KEY must be set'):
            secret_key(False, {'DJANGO_SECRET_KEY': '  '})

    def test_settings_refuse_to_load_without_a_key_when_debug_is_off(self):
        environ = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith('DJANGO_')
        }
        environ.update({'DJANGO_DEBUG': '0', 'DJANGO_ENV_FILE': os.devnull})
        result = subprocess.run(
            [sys.executable, 'manage.py', 'check'],
            cwd=BACKEND_DIR,
            env=environ,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('DJANGO_SECRET_KEY must be set', result.stderr)


class DatabaseTests(SimpleTestCase):
    def test_sqlite_by_default(self):
        db = database(BACKEND_DIR, {})
        self.assertEqual(db['ENGINE'], 'django.db.backends.sqlite3')
        self.assertEqual(db['NAME'], BACKEND_DIR / 'db.sqlite3')

    def test_sqlite_file_can_be_chosen(self):
        db = database(BACKEND_DIR, {'DJANGO_DB_NAME': 'e2e.sqlite3'})
        self.assertEqual(db['NAME'], 'e2e.sqlite3')

    def test_postgres_from_database_url(self):
        db = database(BACKEND_DIR, {'DATABASE_URL': 'postgres://exam:pw@db.internal:5433/exam_prep'})
        self.assertEqual(db['ENGINE'], 'django.db.backends.postgresql')
        self.assertEqual(
            (db['NAME'], db['USER'], db['PASSWORD'], db['HOST'], db['PORT']),
            ('exam_prep', 'exam', 'pw', 'db.internal', 5433),
        )
        self.assertEqual(db['CONN_MAX_AGE'], 600)
        self.assertTrue(db['CONN_HEALTH_CHECKS'])
        self.assertNotIn('sslmode', db.get('OPTIONS', {}))

    def test_ssl_can_be_required(self):
        environ = {'DATABASE_URL': 'postgres://u:p@h/db', 'DATABASE_SSL_REQUIRE': '1'}
        self.assertEqual(database(BACKEND_DIR, environ)['OPTIONS']['sslmode'], 'require')

    def test_neon_urls_keep_their_ssl_options(self):
        url = (
            'postgresql://neondb_owner:pw@ep-calm-sky-a1b2c3.eu-central-1.aws.neon.tech/neondb'
            '?sslmode=require&channel_binding=require'
        )
        for flag in ('', '0', '1'):
            db = database(BACKEND_DIR, {'DATABASE_URL': url, 'DATABASE_SSL_REQUIRE': flag})
            self.assertEqual(db['OPTIONS'], {'sslmode': 'require', 'channel_binding': 'require'})
            self.assertEqual(db['HOST'], 'ep-calm-sky-a1b2c3.eu-central-1.aws.neon.tech')
            self.assertFalse(db['DISABLE_SERVER_SIDE_CURSORS'])

    def test_ssl_require_keeps_a_stricter_sslmode(self):
        environ = {
            'DATABASE_URL': 'postgres://u:p@h/db?sslmode=verify-full',
            'DATABASE_SSL_REQUIRE': '1',
        }
        self.assertEqual(database(BACKEND_DIR, environ)['OPTIONS']['sslmode'], 'verify-full')

    def test_pooled_neon_host_turns_off_server_side_cursors(self):
        url = 'postgresql://u:p@ep-calm-sky-a1b2c3-pooler.eu-central-1.aws.neon.tech/neondb'
        self.assertTrue(database(BACKEND_DIR, {'DATABASE_URL': url})['DISABLE_SERVER_SIDE_CURSORS'])
        environ = {'DATABASE_URL': url, 'DATABASE_DISABLE_SERVER_SIDE_CURSORS': '0'}
        self.assertFalse(database(BACKEND_DIR, environ)['DISABLE_SERVER_SIDE_CURSORS'])


class EnvIntTests(SimpleTestCase):
    def test_parses_whole_numbers(self):
        self.assertEqual(env_int('N', 5, {'N': ' 42 '}), 42)
        self.assertEqual(env_int('N', 5, {}), 5)
        self.assertEqual(env_int('N', 5, {'N': ''}), 5)

    def test_rejects_other_values(self):
        with self.assertRaisesMessage(ImproperlyConfigured, 'N must be a whole number'):
            env_int('N', 5, {'N': '1.5'})


class SecuritySettingsTests(SimpleTestCase):
    def test_nothing_changes_in_debug(self):
        self.assertEqual(security_settings(True, {}), {})

    def test_production_defaults(self):
        settings = security_settings(False, {})
        self.assertEqual(settings['SECURE_PROXY_SSL_HEADER'], ('HTTP_X_FORWARDED_PROTO', 'https'))
        self.assertTrue(settings['SECURE_SSL_REDIRECT'])
        self.assertTrue(settings['SESSION_COOKIE_SECURE'])
        self.assertTrue(settings['CSRF_COOKIE_SECURE'])
        self.assertEqual(settings['SECURE_HSTS_SECONDS'], 2592000)
        self.assertTrue(settings['SECURE_HSTS_INCLUDE_SUBDOMAINS'])
        self.assertFalse(settings['SECURE_HSTS_PRELOAD'])
        self.assertEqual(settings['SILENCED_SYSTEM_CHECKS'], ['security.W021'])

    def test_can_be_tuned_from_the_environment(self):
        settings = security_settings(
            False,
            {
                'DJANGO_SECURE_SSL_REDIRECT': '0',
                'DJANGO_SECURE_HSTS_SECONDS': '31536000',
                'DJANGO_SECURE_HSTS_PRELOAD': '1',
            },
        )
        self.assertFalse(settings['SECURE_SSL_REDIRECT'])
        self.assertEqual(settings['SECURE_HSTS_SECONDS'], 31536000)
        self.assertTrue(settings['SECURE_HSTS_PRELOAD'])
        self.assertEqual(settings['SILENCED_SYSTEM_CHECKS'], [])

    def test_http_requests_are_redirected_to_https(self):
        with self.settings(**security_settings(False, {})):
            response = self.client.get('/api/schema/')
            self.assertEqual(response.status_code, 301)
            self.assertTrue(response['Location'].startswith('https://'))
            secure = self.client.get('/api/stats/', headers={'x-forwarded-proto': 'https'})
            self.assertEqual(secure.status_code, 401)
            self.assertIn('max-age=2592000', secure['Strict-Transport-Security'])


class HealthTests(TestCase):
    url = '/api/health/'

    def test_healthy(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok', 'database': 'ok'})

    def test_needs_no_login_even_with_a_bad_token(self):
        response = self.client.get(self.url, headers={'authorization': 'Bearer not-a-token'})
        self.assertEqual(response.status_code, 200)

    def test_database_down(self):
        broken = mock.patch(
            'config.health.connection.cursor', side_effect=OperationalError('connection refused')
        )
        with broken, self.assertLogs('config.health', 'ERROR'), self.assertLogs('django.request'):
            response = self.client.get(self.url)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {'status': 'error', 'database': 'unavailable'})
        self.assertNotIn('connection refused', response.content.decode())

    def test_not_redirected_to_https_in_production(self):
        with self.settings(**security_settings(False, {})):
            self.assertEqual(self.client.get(self.url).status_code, 200)
            self.assertEqual(self.client.get('/api/schema/').status_code, 301)


VERCEL_APP = 'https://exam-prep.vercel.app'
VERCEL_PREVIEW = 'https://exam-prep-git-feature-alikhan7rk.vercel.app'


def preflight(client, origin):
    return client.options(
        '/api/auth/login/',
        HTTP_ORIGIN=origin,
        HTTP_ACCESS_CONTROL_REQUEST_METHOD='POST',
        HTTP_ACCESS_CONTROL_REQUEST_HEADERS='content-type',
    )


class CorsTests(TestCase):
    @override_settings(
        CORS_ALLOWED_ORIGINS=[VERCEL_APP],
        CORS_ALLOWED_ORIGIN_REGEXES=[r'^https://exam-prep-[a-z0-9-]+\.vercel\.app$'],
    )
    def test_preview_deployments_match_the_regex(self):
        response = preflight(self.client, VERCEL_PREVIEW)
        self.assertEqual(response.headers.get('Access-Control-Allow-Origin'), VERCEL_PREVIEW)

    @override_settings(
        CORS_ALLOWED_ORIGINS=[VERCEL_APP],
        CORS_ALLOWED_ORIGIN_REGEXES=[r'^https://exam-prep-[a-z0-9-]+\.vercel\.app$'],
    )
    def test_other_vercel_apps_do_not_match(self):
        response = preflight(self.client, 'https://someone-else.vercel.app')
        self.assertNotIn('Access-Control-Allow-Origin', response.headers)


# The admin pages link static files; tests run without collectstatic's manifest.
PLAIN_STATIC_FILES = {
    **settings.STORAGES,
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}


@override_settings(STORAGES=PLAIN_STATIC_FILES)
class VercelDomainTests(TestCase):
    """The API accepts a frontend on Vercel once its URL is set in the environment."""

    def test_settings_read_the_vercel_domain_from_the_environment(self):
        environ = {
            key: value
            for key, value in os.environ.items()
            if not key.startswith(('DJANGO_', 'CORS_', 'RENDER_'))
        }
        environ.update({
            'DJANGO_ENV_FILE': os.devnull,
            'DJANGO_DEBUG': '0',
            'DJANGO_SECRET_KEY': 'test-only-key-for-a-production-settings-check',
            'RENDER_EXTERNAL_HOSTNAME': 'exam-prep-api.onrender.com',
            'CORS_ALLOWED_ORIGINS': f'{VERCEL_APP}/',
            'DJANGO_CSRF_TRUSTED_ORIGINS': VERCEL_APP,
            'CORS_ALLOWED_ORIGIN_REGEXES': r'^https://exam-prep-[a-z0-9-]+\.vercel\.app$',
        })
        script = (
            'import json, django; from django.conf import settings; django.setup(); '
            'print(json.dumps({name: getattr(settings, name) for name in ['
            '"ALLOWED_HOSTS", "CORS_ALLOWED_ORIGINS", "CSRF_TRUSTED_ORIGINS", '
            '"CORS_ALLOWED_ORIGIN_REGEXES"]}))'
        )
        environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
        result = subprocess.run(
            [sys.executable, '-c', script],
            cwd=BACKEND_DIR,
            env=environ,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        loaded = json.loads(result.stdout)
        self.assertEqual(loaded['CORS_ALLOWED_ORIGINS'], [VERCEL_APP])
        self.assertEqual(loaded['CSRF_TRUSTED_ORIGINS'], [VERCEL_APP])
        self.assertEqual(
            loaded['CORS_ALLOWED_ORIGIN_REGEXES'], [r'^https://exam-prep-[a-z0-9-]+\.vercel\.app$']
        )
        self.assertIn('exam-prep-api.onrender.com', loaded['ALLOWED_HOSTS'])

    @override_settings(CORS_ALLOWED_ORIGINS=[VERCEL_APP])
    def test_preflight_from_the_vercel_app_is_allowed(self):
        response = preflight(self.client, VERCEL_APP)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers['Access-Control-Allow-Origin'], VERCEL_APP)
        self.assertIn('authorization', response.headers['Access-Control-Allow-Headers'])

    @override_settings(CORS_ALLOWED_ORIGINS=['http://localhost:4200'])
    def test_the_vercel_app_is_refused_until_it_is_configured(self):
        response = preflight(self.client, VERCEL_APP)
        self.assertNotIn('Access-Control-Allow-Origin', response.headers)

    @override_settings(CORS_ALLOWED_ORIGINS=[VERCEL_APP])
    def test_api_login_from_the_vercel_app_needs_no_csrf_token(self):
        User.objects.create_user('vercel-user', password='a-strong-pass-123')
        client = Client(enforce_csrf_checks=True)
        response = client.post(
            '/api/auth/login/',
            {'username': 'vercel-user', 'password': 'a-strong-pass-123'},
            content_type='application/json',
            HTTP_ORIGIN=VERCEL_APP,
            secure=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.json())
        self.assertEqual(response.headers['Access-Control-Allow-Origin'], VERCEL_APP)

    def admin_login_from_vercel(self):
        client = Client(enforce_csrf_checks=True)
        client.get('/admin/login/', secure=True)
        return client.post(
            '/admin/login/',
            {
                'username': 'nobody',
                'password': 'x',
                'csrfmiddlewaretoken': client.cookies['csrftoken'].value,
            },
            HTTP_ORIGIN=VERCEL_APP,
            secure=True,
        )

    @override_settings(CSRF_TRUSTED_ORIGINS=[VERCEL_APP])
    def test_csrf_trusts_the_vercel_origin_when_configured(self):
        # 200: the form came back with a "wrong password" message, not a CSRF failure.
        self.assertEqual(self.admin_login_from_vercel().status_code, 200)

    @override_settings(CSRF_TRUSTED_ORIGINS=[])
    def test_csrf_refuses_the_vercel_origin_otherwise(self):
        self.assertEqual(self.admin_login_from_vercel().status_code, 403)


class LoggingTests(SimpleTestCase):
    def record(self, msg='Deck %s created', args=(7,), **extra):
        record = logging.makeLogRecord(
            {'name': 'decks', 'levelname': 'WARNING', 'msg': msg, 'args': args, **extra}
        )
        return json.loads(JsonFormatter().format(record))

    def test_json_lines(self):
        entry = self.record(status_code=404, request=object())
        self.assertEqual(entry['level'], 'WARNING')
        self.assertEqual(entry['logger'], 'decks')
        self.assertEqual(entry['message'], 'Deck 7 created')
        self.assertEqual(entry['status_code'], 404)
        self.assertNotIn('request', entry)
        self.assertRegex(entry['time'], r'^\d{4}-\d\d-\d\dT.*\+00:00$')

    def test_exceptions_are_included(self):
        try:
            raise ValueError('boom')
        except ValueError:
            entry = self.record(exc_info=sys.exc_info())
        self.assertIn('ValueError: boom', entry['exception'])

    def test_format_and_level_from_the_environment(self):
        config = logging_config(False, {'DJANGO_LOG_LEVEL': 'warning'})
        self.assertEqual(config['handlers']['console']['formatter'], 'json')
        self.assertEqual(config['root']['level'], 'WARNING')
        self.assertEqual(logging_config(True, {})['handlers']['console']['formatter'], 'plain')
        config = logging_config(True, {'DJANGO_LOG_FORMAT': 'JSON'})
        self.assertEqual(config['handlers']['console']['formatter'], 'json')
        self.assertEqual(config['root']['level'], 'INFO')

    def test_config_is_valid(self):
        # Applying a config replaces the test runner's quieter levels; put them back after.
        self.addCleanup(QuietTestRunner.quiet_expected_logs)
        self.addCleanup(logging.config.dictConfig, settings.LOGGING)
        logging.config.dictConfig(logging_config(False, {}))
