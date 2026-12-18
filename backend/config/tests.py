import os
import subprocess
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.env import DEV_SECRET_KEY, database, env_bool, env_list, secret_key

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
