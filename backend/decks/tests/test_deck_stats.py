from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from decks.leitner import record_answer, undo_answer
from decks.models import Card, Deck, DeckStudyDay

User = get_user_model()


class DeckStatsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Biology')
        self.cards = [
            Card.objects.create(deck=self.deck, question=f'q{i}', answer=f'a{i}') for i in range(5)
        ]
        self.today = timezone.localdate()
        self.url = f'/api/decks/{self.deck.pk}/stats/'

    def answer(self, card, *results, days_ago=0):
        for correct in results:
            record_answer(self.user, card, correct, self.today - timedelta(days=days_ago))

    def stats(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.json()

    def test_a_new_deck(self):
        body = self.stats()
        self.assertEqual(body['total_cards'], 5)
        self.assertEqual(body['new_cards'], 5)
        self.assertEqual(body['boxes'], {'1': 0, '2': 0, '3': 0, '4': 0, '5': 0})
        self.assertEqual(len(body['accuracy']), 30)
        self.assertEqual(body['accuracy'][-1]['date'], self.today.isoformat())
        self.assertIsNone(body['accuracy_30d'])
        self.assertEqual(body['hardest'], [])

    def test_cards_per_box(self):
        self.answer(self.cards[0], True, True)  # box 3
        self.answer(self.cards[1], True)  # box 2
        self.answer(self.cards[2], False)  # box 1
        body = self.stats()
        self.assertEqual(body['boxes'], {'1': 1, '2': 1, '3': 1, '4': 0, '5': 0})
        self.assertEqual(body['new_cards'], 2)

    def test_accuracy_per_day_over_30_days(self):
        self.answer(self.cards[0], True, False, days_ago=2)
        self.answer(self.cards[1], True, days_ago=0)
        self.answer(self.cards[2], False, days_ago=40)  # too old to count
        body = self.stats()
        by_date = {day['date']: day for day in body['accuracy']}
        two_days_ago = (self.today - timedelta(days=2)).isoformat()
        self.assertEqual(
            by_date[two_days_ago], {'date': two_days_ago, 'reviewed': 2, 'correct': 1,
                                    'accuracy': 0.5}
        )
        self.assertEqual(by_date[self.today.isoformat()]['accuracy'], 1.0)
        self.assertIsNone(body['accuracy'][0]['accuracy'])
        self.assertEqual((body['reviewed_30d'], body['accuracy_30d']), (3, 0.6667))

    def test_other_decks_do_not_count(self):
        other = Deck.objects.create(owner=self.user, title='Other')
        card = Card.objects.create(deck=other, question='x', answer='y')
        self.answer(card, False, False)
        body = self.stats()
        self.assertEqual(body['reviewed_30d'], 0)
        self.assertEqual(body['hardest'], [])

    def test_hardest_cards_first(self):
        self.answer(self.cards[0], False, False, True)  # 2/3 missed
        self.answer(self.cards[1], False)  # 1/1 missed
        self.answer(self.cards[2], True, True, False)  # 1/3 missed
        self.answer(self.cards[3], True)  # never missed: not hard
        hardest = self.stats()['hardest']
        self.assertEqual([card['id'] for card in hardest],
                         [self.cards[1].pk, self.cards[0].pk, self.cards[2].pk])
        self.assertEqual(
            hardest[1],
            {'id': self.cards[0].pk, 'question': 'q0', 'answer': 'a0', 'box': 2,
             'correct_count': 1, 'wrong_count': 2},
        )

    def test_at_most_ten_hardest_cards(self):
        cards = [Card.objects.create(deck=self.deck, question=f'h{i}', answer='a')
                 for i in range(12)]
        for card in cards:
            self.answer(card, False)
        self.assertEqual(len(self.stats()['hardest']), 10)

    def test_undo_takes_the_answer_out_of_the_day(self):
        self.answer(self.cards[0], True)
        self.answer(self.cards[0], False)
        undo_answer(self.user, self.cards[0])
        day = DeckStudyDay.objects.get(user=self.user, deck=self.deck, date=self.today)
        self.assertEqual((day.cards_reviewed, day.correct), (1, 1))

    def test_only_the_owner(self):
        self.client.force_authenticate(User.objects.create_user('bob'))
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_404_NOT_FOUND)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_401_UNAUTHORIZED)
