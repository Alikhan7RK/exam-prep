import os
import subprocess
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from config.env import DEV_SECRET_KEY, env_bool, env_list, secret_key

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
