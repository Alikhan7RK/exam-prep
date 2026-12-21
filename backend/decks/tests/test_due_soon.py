from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from decks.models import Card, CardProgress, Deck

User = get_user_model()


class DueSoonTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Deck')
        self.today = timezone.localdate()

    def card_due_in(self, days, user=None):
        card = Card.objects.create(deck=self.deck, question=f'q{days}', answer='a')
        CardProgress.objects.create(
            user=user or self.user, card=card, next_review=self.today + timedelta(days=days)
        )

    def test_due_tomorrow_and_this_week(self):
        Card.objects.create(deck=self.deck, question='new', answer='a')  # due today
        for days in (-2, 0, 1, 1, 3, 7, 8, 30):
            self.card_due_in(days)
        stats = self.client.get('/api/stats/').json()
        self.assertEqual(stats['due_today'], 3)
        self.assertEqual(stats['due_tomorrow'], 2)
        self.assertEqual(stats['due_this_week'], 4)

    def test_nothing_coming_up(self):
        stats = self.client.get('/api/stats/').json()
        self.assertEqual((stats['due_tomorrow'], stats['due_this_week']), (0, 0))
