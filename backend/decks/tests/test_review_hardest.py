from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from decks.leitner import record_answer
from decks.models import Card, Deck

User = get_user_model()


class HardestReviewTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Deck')
        self.url = f'/api/decks/{self.deck.pk}/review/?hardest=true'

    def card(self, question, *answers, days_ago=0):
        card = Card.objects.create(deck=self.deck, question=question, answer='a')
        for correct in answers:
            record_answer(self.user, card, correct, timezone.localdate() - timedelta(days=days_ago))
        return card

    def test_hardest_cards_first_due_or_not(self):
        self.card('never missed', True)
        self.card('half missed', False, True)  # not due again until tomorrow or later
        self.card('always missed', False, False)
        self.card('new')
        body = self.client.get(self.url).json()
        self.assertEqual(
            [c['question'] for c in body['cards']], ['always missed', 'half missed']
        )
        self.assertEqual(body['due_count'], 2)
        self.assertIn('box', body['cards'][0])

    def test_at_most_ten(self):
        for i in range(12):
            self.card(f'q{i}', False)
        self.assertEqual(len(self.client.get(self.url).json()['cards']), 10)

    def test_no_missed_cards(self):
        self.card('fine', True)
        self.assertEqual(self.client.get(self.url).json()['cards'], [])
