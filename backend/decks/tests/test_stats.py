from datetime import date, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, CardProgress, Deck

User = get_user_model()
TODAY = date(2026, 3, 10)


@mock.patch('decks.leitner.timezone.localdate', return_value=TODAY)
class StatsApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        first = Deck.objects.create(owner=self.user, title='First')
        second = Deck.objects.create(owner=self.user, title='Second')
        cards = [
            Card.objects.create(deck=deck, question=str(i), answer='a')
            for i, deck in enumerate([first, first, first, second, second])
        ]
        # cards[0], cards[1]: never reviewed (due); cards[2..4]: in boxes.
        CardProgress.objects.create(user=self.user, card=cards[2], box=1, next_review=TODAY)
        CardProgress.objects.create(
            user=self.user, card=cards[3], box=3, next_review=TODAY + timedelta(days=4)
        )
        CardProgress.objects.create(
            user=self.user, card=cards[4], box=3, next_review=TODAY - timedelta(days=1)
        )

        # Another user's data must not be counted.
        bob = User.objects.create_user('bob')
        bob_card = Card.objects.create(
            deck=Deck.objects.create(owner=bob, title='Bob'), question='q', answer='a'
        )
        CardProgress.objects.create(user=bob, card=bob_card, box=5, next_review=TODAY)

    def test_stats(self, _today):
        response = self.client.get('/api/stats/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            {
                'total_decks': 2,
                'total_cards': 5,
                'due_today': 4,
                'new_cards': 2,
                'cards_per_box': {'1': 1, '2': 0, '3': 2, '4': 0, '5': 0},
            },
        )

    def test_stats_require_authentication(self, _today):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/stats/').status_code, 401)
