"""Undoing the last review answer on a card."""
from datetime import date, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from decks.models import Card, CardProgress, Deck, StudySession

User = get_user_model()
TODAY = date(2026, 12, 20)


@mock.patch('accounts.models.Profile.today', lambda self: TODAY)
class UndoAnswerTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Biology')
        self.card = Card.objects.create(deck=self.deck, question='Cell', answer='unit of life')
        self.url = f'/api/cards/{self.card.pk}/undo/'

    def answer(self, correct):
        return self.client.post(
            f'/api/cards/{self.card.pk}/answer/', {'correct': correct}, format='json'
        )

    def session(self):
        s = StudySession.objects.get(user=self.user, date=TODAY)
        return s.cards_reviewed, s.correct

    def test_undoing_a_first_answer_makes_the_card_new_and_due_again(self):
        self.answer(True)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'card': self.card.pk, 'box': None, 'next_review': None})
        self.assertFalse(CardProgress.objects.exists())
        review = self.client.get(f'/api/decks/{self.deck.pk}/review/').json()
        self.assertEqual(review['due_count'], 1)
        self.assertEqual(self.session(), (0, 0))

    def test_undo_puts_the_card_back_in_its_box_and_date(self):
        CardProgress.objects.create(
            user=self.user, card=self.card, box=3, next_review=TODAY, correct_count=2,
            wrong_count=1,
        )
        self.answer(True)
        progress = CardProgress.objects.get()
        self.assertEqual((progress.box, progress.next_review), (4, TODAY + timedelta(days=7)))
        body = self.client.post(self.url).json()
        self.assertEqual(
            (body['card'], body['box'], body['next_review']),
            (self.card.pk, 3, TODAY.isoformat()),
        )
        progress.refresh_from_db()
        self.assertEqual((progress.correct_count, progress.wrong_count), (2, 1))
        self.assertEqual(self.session(), (0, 0))

    def test_undo_of_a_wrong_answer_takes_back_the_miss(self):
        CardProgress.objects.create(user=self.user, card=self.card, box=4, next_review=TODAY)
        self.answer(True)
        self.answer(False)  # only this one can be undone
        self.assertEqual(self.session(), (2, 1))
        body = self.client.post(self.url).json()
        self.assertEqual(body['box'], 5)
        progress = CardProgress.objects.get()
        self.assertEqual((progress.correct_count, progress.wrong_count), (1, 0))
        self.assertEqual(self.session(), (1, 1))

    def test_only_the_last_answer_can_be_undone(self):
        self.answer(True)
        self.answer(True)
        self.assertEqual(self.client.post(self.url).status_code, 200)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(CardProgress.objects.get().box, 2)

    def test_nothing_to_undo_on_an_unanswered_card(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 409)
        self.assertIn('no answer', response.json()['detail'])

    def test_undo_counts_against_the_day_the_answer_was_given(self):
        self.answer(True)
        yesterday = TODAY - timedelta(days=1)
        CardProgress.objects.update(last_answered_on=yesterday)
        StudySession.objects.filter(date=TODAY).update(date=yesterday)
        self.client.post(self.url)
        s = StudySession.objects.get(date=yesterday)
        self.assertEqual((s.cards_reviewed, s.correct), (0, 0))

    def test_only_the_owner_can_undo(self):
        self.answer(True)
        self.client.force_authenticate(User.objects.create_user('bob'))
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(self.url).status_code, 401)
        self.assertTrue(CardProgress.objects.exists())

    def test_only_post_is_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
