"""Create (or reset) a demo account with three sample decks and some study history.

    python manage.py seed_demo
    python manage.py seed_demo --username demo --password 'something-else'

Running it again resets the demo account to the same starting point, which is handy
on a public deployment where visitors change the demo data.
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import Profile
from decks.leitner import REVIEW_INTERVAL_DAYS
from decks.models import Card, CardProgress, Deck, DeckStudyDay, StudySession, Tag

DEFAULT_USERNAME = 'demo'
DEFAULT_PASSWORD = 'exam-prep-demo'

# (title, description, tags, [(question, answer, hint), ...])
DEMO_DECKS = [
    (
        'Networking basics',
        'The OSI model, common protocols and the ports they use.',
        ['networking', 'it'],
        [
            ('How many layers does the OSI model have?', '7', 'Fewer than ten'),
            ('Which OSI layer does IP work at?', 'Layer 3, the network layer', ''),
            ('Which port does HTTPS use by default?', '443', ''),
            ('Which port does SSH use by default?', '22', ''),
            ('What does DNS do?', 'Translates domain names into IP addresses', ''),
            (
                'What is the difference between TCP and UDP?',
                'TCP is connection-oriented and reliable; UDP is connectionless and '
                'does not guarantee delivery',
                'Think of a phone call versus a postcard',
            ),
            ('What does DHCP hand out?', 'IP addresses and network settings', ''),
            ('How many bits are in an IPv4 address?', '32', ''),
            ('How many bits are in an IPv6 address?', '128', 'Four times IPv4'),
            ('What does a /24 subnet mask look like?', '255.255.255.0', ''),
        ],
    ),
    (
        'Databases',
        'Relational databases, SQL and transactions.',
        ['databases', 'sql'],
        [
            ('What does SQL stand for?', 'Structured Query Language', ''),
            ('What is a primary key?', 'A column (or columns) that uniquely identifies a row', ''),
            (
                'What is a foreign key?',
                'A column that refers to the primary key of another table',
                '',
            ),
            ('What does ACID stand for?', 'Atomicity, Consistency, Isolation, Durability', ''),
            (
                'Which SQL clause filters groups after GROUP BY?',
                'HAVING',
                'WHERE filters rows before grouping',
            ),
            (
                'What does an INNER JOIN return?',
                'Only the rows that have a match in both tables',
                '',
            ),
            ('What is an index for?', 'Finding rows faster without scanning the whole table', ''),
            (
                'What is normalization?',
                'Organizing tables to reduce duplicated data',
                '1NF, 2NF, 3NF',
            ),
        ],
    ),
    (
        'Python basics',
        'Core Python syntax and built-in types.',
        ['python', 'programming'],
        [
            ('How do you start a comment in Python?', 'With #', ''),
            ('Which built-in type is immutable: list or tuple?', 'tuple', ''),
            ('What does len([1, 2, 3]) return?', '3', ''),
            ('How do you define a function?', 'With the def keyword', ''),
            ('What does range(3) produce?', '0, 1, 2', 'It starts at zero'),
            ('What is a dict?', 'A mapping of keys to values', ''),
            ('What does "is" compare?', 'Whether two names refer to the same object', 'Not =='),
            ('Which keyword handles exceptions?', 'try / except', ''),
        ],
    ),
]

# The days before today (0 = today) with study activity, and how many answers were given.
STUDY_HISTORY = {0: 12, 1: 18, 2: 9, 3: 22, 4: 15, 6: 7, 7: 20, 9: 11, 12: 16, 13: 8}


class Command(BaseCommand):
    help = (
        'Create a demo user with three sample decks (networking, databases, Python basics), '
        'card progress and study history. Re-running it resets that user\'s data.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--username', default=DEFAULT_USERNAME)
        parser.add_argument('--password', default=DEFAULT_PASSWORD)

    @transaction.atomic
    def handle(self, *args, username, password, **options):
        User = get_user_model()
        user = User.objects.filter(username=username).first()
        if user and (user.is_staff or user.is_superuser):
            raise CommandError(
                f'"{username}" is a staff account; seed_demo only replaces demo data. '
                'Pick another --username.'
            )
        if user is None:
            user = User.objects.create_user(username=username)
        user.set_password(password)
        user.save()

        # Start over: everything the demo user had is replaced.
        user.decks.all().delete()
        user.tags.all().delete()
        user.card_progress.all().delete()
        user.study_sessions.all().delete()

        profile = Profile.for_user(user)
        today = profile.today()

        reviewed_decks = []
        for index, (title, description, tag_names, cards) in enumerate(DEMO_DECKS):
            deck = Deck.objects.create(owner=user, title=title, description=description)
            deck.tags.set(Tag.objects.create(owner=user, name=name) for name in tag_names)
            created = Card.objects.bulk_create(
                Card(deck=deck, question=q, answer=a, hint=hint) for q, a, hint in cards
            )
            # The last deck is left untouched, so the demo also shows new cards.
            if index < len(DEMO_DECKS) - 1:
                self._add_progress(user, created, today)
                reviewed_decks.append(deck)

        StudySession.objects.bulk_create(
            StudySession(
                user=user,
                date=today - timedelta(days=days_ago),
                cards_reviewed=answers,
                correct=round(answers * 0.8),
            )
            for days_ago, answers in STUDY_HISTORY.items()
        )
        self._add_deck_days(user, reviewed_decks, today)

        card_count = sum(len(cards) for *_, cards in DEMO_DECKS)
        self.stdout.write(
            self.style.SUCCESS(
                f'Demo user "{username}" is ready with {len(DEMO_DECKS)} decks '
                f'and {card_count} cards.'
            )
        )

    @staticmethod
    def _add_deck_days(user, decks, today):
        """Split each study day's answers over the reviewed decks, so each deck's accuracy
        chart has a history; the decks' days add up to the day's study session."""
        days = []
        for days_ago, answers in STUDY_HISTORY.items():
            correct = round(answers * 0.8)
            first = answers // 2
            # The first deck gets a little more or less right than the day's average.
            first_correct = min(first, round(first * (0.65 + 0.03 * (days_ago % 10))))
            for deck, reviewed, right in (
                (decks[0], first, first_correct),
                (decks[1], answers - first, max(0, min(answers - first, correct - first_correct))),
            ):
                days.append(
                    DeckStudyDay(
                        user=user,
                        deck=deck,
                        date=today - timedelta(days=days_ago),
                        cards_reviewed=reviewed,
                        correct=right,
                    )
                )
        DeckStudyDay.objects.bulk_create(days)

    @staticmethod
    def _add_progress(user, cards, today):
        """Spread the cards over the five boxes; about a third come due today."""
        progress = []
        for i, card in enumerate(cards):
            box = i % 5 + 1
            interval = REVIEW_INTERVAL_DAYS[box]
            # Every third card was last reviewed exactly one interval ago: due today.
            last_review = today - timedelta(days=interval if i % 3 == 0 else i % interval)
            progress.append(
                CardProgress(
                    user=user,
                    card=card,
                    box=box,
                    next_review=last_review + timedelta(days=interval),
                    correct_count=box - 1 + i % 2,
                    wrong_count=i % 2,
                )
            )
        CardProgress.objects.bulk_create(progress)
