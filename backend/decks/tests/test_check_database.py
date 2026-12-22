import tempfile
import unittest
from io import StringIO
from pathlib import Path

import dj_database_url
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from decks.management.commands.check_database import describe
from decks.models import Deck


class CheckDatabaseTests(TestCase):
    def run_command(self, *args):
        out = StringIO()
        call_command('check_database', *args, stdout=out)
        return out.getvalue()

    def test_reports_the_server_migrations_and_row_counts(self):
        alice = User.objects.create_user('alice')
        Deck.objects.create(owner=alice, title='One')
        Deck.objects.create(owner=alice, title='Two')
        output = self.run_command()
        self.assertRegex(output, r'Server:\s+(SQLite|PostgreSQL) \d')
        self.assertIn('Migrations: all applied', output)
        self.assertRegex(output, r'auth_user\s+1\n')
        self.assertRegex(output, r'decks_deck\s+2\n')

    def test_the_description_never_shows_the_password(self):
        config = dj_database_url.parse(
            'postgresql://exam:Very-Secret-1@ep-calm-sky-123.eu-central-1.aws.neon.tech/neondb'
            '?sslmode=require'
        )
        text = describe(config)
        self.assertEqual(
            text,
            'postgresql exam@ep-calm-sky-123.eu-central-1.aws.neon.tech/neondb (sslmode=require)',
        )
        self.assertNotIn('Very-Secret-1', text)
        self.assertEqual(
            describe(dj_database_url.parse('postgres://localhost:5433/db')),
            'postgresql localhost:5433/db',
        )


class CheckOtherDatabaseTests(unittest.TestCase):
    """--url makes its own connection, which Django's test cases would refuse."""

    def run_command(self, *args):
        out = StringIO()
        call_command('check_database', *args, stdout=out)
        return out.getvalue()

    def test_another_database_by_url_shows_missing_tables_and_migrations(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'empty.sqlite3'
            output = self.run_command('--url', f'sqlite:///{path.as_posix()}')
        self.assertIn('SQLite file', output)
        self.assertRegex(output, r'Migrations: \d+ not applied \(.*accounts\.0001_initial')
        self.assertRegex(output, r'decks_card\s+missing\n')

    def test_an_unreachable_database_is_a_clear_error(self):
        with self.assertRaisesRegex(CommandError, 'Could not use the database'):
            self.run_command('--url', 'postgresql://nobody:pw@127.0.0.1:1/none?connect_timeout=1')
