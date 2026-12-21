from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Profile
from decks.management.commands.seed_demo import DEFAULT_PASSWORD, DEMO_DECKS
from decks.models import Card, CardProgress, Deck, DeckStudyDay, StudySession


def seed(**options):
    out = StringIO()
    call_command('seed_demo', stdout=out, **options)
    return out.getvalue()


class SeedDemoTests(TestCase):
    def test_creates_the_demo_user_and_decks(self):
        output = seed()

        user = User.objects.get(username='demo')
        self.assertTrue(user.check_password(DEFAULT_PASSWORD))
        titles = set(Deck.objects.filter(owner=user).values_list('title', flat=True))
        self.assertEqual(titles, {'Networking basics', 'Databases', 'Python basics'})
        expected_cards = sum(len(cards) for *_, cards in DEMO_DECKS)
        self.assertEqual(Card.objects.filter(deck__owner=user).count(), expected_cards)
        self.assertIn('Demo user "demo" is ready with 3 decks', output)

    def test_every_deck_has_cards_and_tags(self):
        seed()
        for deck in Deck.objects.all():
            self.assertGreaterEqual(deck.cards.count(), 5, deck.title)
            self.assertTrue(deck.tags.exists(), deck.title)

    def test_some_cards_are_due_some_are_new_and_there_is_a_streak(self):
        seed()
        user = User.objects.get(username='demo')
        today = Profile.for_user(user).today()

        boxes = set(CardProgress.objects.filter(user=user).values_list('box', flat=True))
        self.assertEqual(boxes, {1, 2, 3, 4, 5})
        self.assertTrue(CardProgress.objects.filter(user=user, next_review__lte=today).exists())
        python = Deck.objects.get(owner=user, title='Python basics')
        self.assertFalse(CardProgress.objects.filter(card__deck=python).exists())
        self.assertTrue(StudySession.objects.filter(user=user, date=today).exists())

    def test_the_reviewed_decks_have_a_daily_history_that_adds_up(self):
        seed()
        user = User.objects.get(username='demo')
        for session in StudySession.objects.filter(user=user):
            days = DeckStudyDay.objects.filter(user=user, date=session.date)
            self.assertEqual(days.count(), 2)
            self.assertEqual(sum(d.cards_reviewed for d in days), session.cards_reviewed)
            self.assertTrue(all(0 <= d.correct <= d.cards_reviewed for d in days))
        client = APIClient()
        client.force_authenticate(user)
        stats = client.get(f'/api/decks/{days.first().deck_id}/stats/').json()
        self.assertIsNotNone(stats['accuracy_30d'])

    def test_the_demo_user_can_log_in_and_see_the_decks(self):
        seed()
        client = APIClient()
        response = client.post(
            '/api/auth/login/', {'username': 'demo', 'password': DEFAULT_PASSWORD}
        )
        self.assertEqual(response.status_code, 200)
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {response.data["access"]}')
        self.assertEqual(client.get('/api/decks/').data['count'], 3)

    def test_running_again_resets_the_demo_data(self):
        seed()
        user = User.objects.get(username='demo')
        Deck.objects.create(owner=user, title='Made by a visitor')
        user.set_password('changed')
        user.save()

        seed()

        self.assertEqual(User.objects.filter(username='demo').count(), 1)
        self.assertEqual(Deck.objects.filter(owner=user).count(), 3)
        self.assertFalse(Deck.objects.filter(title='Made by a visitor').exists())
        user.refresh_from_db()
        self.assertTrue(user.check_password(DEFAULT_PASSWORD))

    def test_username_and_password_can_be_chosen(self):
        seed(username='guest', password='another-pass')
        self.assertTrue(User.objects.get(username='guest').check_password('another-pass'))

    def test_other_users_are_left_alone(self):
        other = User.objects.create_user('alice', password='pw-123456')
        Deck.objects.create(owner=other, title='Alice deck')
        seed()
        self.assertTrue(Deck.objects.filter(owner=other, title='Alice deck').exists())

    def test_refuses_to_overwrite_a_staff_account(self):
        User.objects.create_superuser('admin', password='pw-123456')
        Deck.objects.create(owner=User.objects.get(username='admin'), title='Keep me')
        with self.assertRaises(CommandError):
            seed(username='admin')
        self.assertTrue(Deck.objects.filter(title='Keep me').exists())
