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
        self.first = first = Deck.objects.create(owner=self.user, title='First')
        self.second = second = Deck.objects.create(owner=self.user, title='Second')
        self.cards = cards = [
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
                'due_tomorrow': 0,
                'due_this_week': 1,
                'new_cards': 2,
                'cards_per_box': {'1': 1, '2': 0, '3': 2, '4': 0, '5': 0},
                'current_streak': 0,
                'longest_streak': 0,
                'reviewed_today': 0,
                'minutes_today': 0,
                'daily_goal': 20,
                'activity': [
                    {'date': (TODAY - timedelta(days=n)).isoformat(), 'reviewed': 0, 'correct': 0}
                    for n in range(29, -1, -1)
                ],
                'decks': [
                    {'deck': self.second.pk, 'title': 'Second', 'correct': 0, 'wrong': 0,
                     'accuracy': None},
                    {'deck': self.first.pk, 'title': 'First', 'correct': 0, 'wrong': 0,
                     'accuracy': None},
                ],
                'week': {
                    'start': (TODAY - timedelta(days=6)).isoformat(),
                    'reviewed': 0,
                    'correct': 0,
                    'last_week_reviewed': 0,
                    'last_week_correct': 0,
                    'change': 0,
                },
            },
        )

    def test_stats_require_authentication(self, _today):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get('/api/stats/').status_code, 401)


class DeckAccuracyTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Capitals')
        self.cards = [
            Card.objects.create(deck=self.deck, question=q, answer='a') for q in ['1', '2']
        ]

    def answer(self, card, correct):
        response = self.client.post(
            f'/api/cards/{card.pk}/answer/', {'correct': correct}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def deck_stats(self):
        return self.client.get('/api/stats/').json()['decks']

    def test_answers_are_counted_per_deck(self):
        self.answer(self.cards[0], True)
        self.answer(self.cards[0], True)
        self.answer(self.cards[1], False)
        progress = CardProgress.objects.get(card=self.cards[0])
        self.assertEqual((progress.correct_count, progress.wrong_count), (2, 0))
        self.assertEqual(
            self.deck_stats(),
            [{'deck': self.deck.pk, 'title': 'Capitals', 'correct': 2, 'wrong': 1,
              'accuracy': 0.667}],
        )

    def test_accuracy_is_null_before_any_answer(self):
        self.assertIsNone(self.deck_stats()[0]['accuracy'])

    def test_other_users_answers_are_not_counted(self):
        self.answer(self.cards[0], False)
        bob = User.objects.create_user('bob')
        bob_deck = Deck.objects.create(owner=bob, title='Bob')
        bob_card = Card.objects.create(deck=bob_deck, question='q', answer='a')
        self.client.force_authenticate(bob)
        self.answer(bob_card, True)
        self.assertEqual(self.deck_stats()[0]['correct'], 1)
        self.client.force_authenticate(self.user)
        self.assertEqual(
            [(d['title'], d['correct'], d['wrong']) for d in self.deck_stats()],
            [('Capitals', 0, 1)],
        )
