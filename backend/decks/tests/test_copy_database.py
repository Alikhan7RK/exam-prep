import shutil
import tempfile
import unittest
from datetime import date
from io import StringIO
from pathlib import Path

from django.contrib.auth.models import Group, Permission, User
from django.core.management import call_command
from django.core.management.base import CommandError

from accounts.models import Profile
from decks.dbtools import add_database, remove_database
from decks.models import Card, CardProgress, Deck, DeckStudyDay, StarredCard, StudySession, Tag

SOURCE = 'test_copy_source'
TARGET = 'test_copy_target'


def sqlite_url(path):
    return f'sqlite:///{Path(path).as_posix()}'


class CopyDatabaseTests(unittest.TestCase):
    """Copies between throwaway SQLite files (on PostgreSQL the command also moves the id
    sequences on). A plain unittest TestCase: Django's test cases only allow the test
    databases, and these connections are made by the command itself."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = Path(tempfile.mkdtemp())
        cls.source_url = sqlite_url(cls.tmp / 'source.sqlite3')
        # A migrated empty database to start each target from, so tests stay quick.
        cls.empty = cls.tmp / 'empty.sqlite3'
        add_database(TARGET, sqlite_url(cls.empty))
        call_command('migrate', database=TARGET, verbosity=0)
        remove_database(TARGET)
        shutil.copy(cls.empty, cls.tmp / 'source.sqlite3')
        add_database(SOURCE, cls.source_url)
        cls.make_data(SOURCE)
        remove_database(SOURCE)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)
        super().tearDownClass()

    @classmethod
    def make_data(cls, db):
        # Gaps in the ids, so the test sees ids kept rather than renumbered.
        User.objects.db_manager(db).create_user('placeholder').delete()
        alice = User.objects.db_manager(db).create_user('alice', password='s3cret-pass')
        alice.user_permissions.add(
            Permission.objects.using(db).get(codename='change_deck')
        )
        group = Group.objects.using(db).create(name='teachers')
        alice.groups.add(group)
        Profile.objects.using(db).create(
            user=alice, daily_goal=35, timezone='Asia/Qyzylorda', language='kk'
        )
        tag = Tag.objects.using(db).create(owner=alice, name='biology')
        deck = Deck.objects.using(db).create(owner=alice, title='Cells')
        deck.tags.add(tag)
        card = Card.objects.using(db).create(deck=deck, question='Cell', answer='unit of life')
        CardProgress.objects.using(db).create(
            user=alice, card=card, box=3, next_review=date(2026, 12, 25), correct_count=2
        )
        StarredCard.objects.using(db).create(user=alice, card=card)
        StudySession.objects.using(db).create(
            user=alice, date=date(2026, 12, 20), cards_reviewed=12, correct=9
        )
        DeckStudyDay.objects.using(db).create(
            user=alice, deck=deck, date=date(2026, 12, 20), cards_reviewed=12, correct=9
        )

    def new_target(self, name, migrated=True):
        path = self.tmp / name
        if migrated:
            shutil.copy(self.empty, path)
        return sqlite_url(path)

    def copy(self, target_url, *args):
        out = StringIO()
        call_command(
            'copy_database', '--from', self.source_url, '--to', target_url, *args, stdout=out
        )
        return out.getvalue()

    def open(self, alias, url):
        add_database(alias, url)
        self.addCleanup(remove_database, alias)
        return alias

    def test_copies_every_table_keeping_ids_and_passwords(self):
        # A brand-new file: the command runs the migrations itself.
        target = self.new_target('fresh.sqlite3', migrated=False)
        output = self.copy(target)
        self.assertIn('Copied', output)
        db = self.open(TARGET, target)
        source = self.open(SOURCE, self.source_url)

        alice = User.objects.using(db).get(username='alice')
        self.assertEqual(alice.pk, User.objects.using(source).get(username='alice').pk)
        self.assertEqual(alice.pk, 2)
        self.assertTrue(alice.check_password('s3cret-pass'))
        self.assertEqual(list(alice.groups.values_list('name', flat=True)), ['teachers'])
        self.assertEqual(
            list(alice.user_permissions.values_list('codename', flat=True)), ['change_deck']
        )
        profile = Profile.objects.using(db).get(user=alice)
        self.assertEqual(
            (profile.daily_goal, profile.timezone, profile.language),
            (35, 'Asia/Qyzylorda', 'kk'),
        )
        deck = Deck.objects.using(db).get(owner=alice)
        self.assertEqual(list(deck.tags.values_list('name', flat=True)), ['biology'])
        card = Card.objects.using(db).get(deck=deck)
        progress = CardProgress.objects.using(db).get(card=card)
        self.assertEqual((progress.box, progress.next_review), (3, date(2026, 12, 25)))
        self.assertTrue(StarredCard.objects.using(db).filter(user=alice, card=card).exists())
        self.assertEqual(StudySession.objects.using(db).get(user=alice).cards_reviewed, 12)
        self.assertEqual(DeckStudyDay.objects.using(db).get(deck=deck).correct, 9)

        # New rows on the target get fresh ids after the copied ones.
        bob = User.objects.db_manager(db).create_user('bob')
        self.assertGreater(bob.pk, alice.pk)

    def test_refuses_a_target_with_data_unless_forced(self):
        target = self.new_target('busy.sqlite3')
        db = self.open(TARGET, target)
        User.objects.db_manager(db).create_user('someone-else')
        remove_database(TARGET)

        with self.assertRaisesRegex(CommandError, 'already has data'):
            self.copy(target)
        db = self.open(TARGET, target)
        self.assertEqual(list(User.objects.using(db).values_list('username', flat=True)),
                         ['someone-else'])
        remove_database(TARGET)

        self.copy(target, '--force')
        db = self.open(TARGET, target)
        self.assertEqual(list(User.objects.using(db).values_list('username', flat=True)),
                         ['alice'])

    def test_copying_into_itself_is_refused(self):
        with self.assertRaisesRegex(CommandError, 'same database'):
            self.copy(self.source_url)

    def test_dry_run_prints_row_counts_and_writes_nothing(self):
        target = self.new_target('dry.sqlite3', migrated=False)
        output = self.copy(target, '--dry-run')
        self.assertRegex(output, r'auth_user\s+1\n')
        self.assertRegex(output, r'decks_card\s+1\n')
        self.assertRegex(output, r'decks_deck_tags\s+1\n')
        self.assertIn('Nothing was written.', output)
        self.assertNotIn('Running migrations', output)
        # The target was not even migrated.
        self.assertFalse(Path(target.removeprefix('sqlite:///')).exists())
