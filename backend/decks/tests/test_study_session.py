from datetime import date, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from rest_framework.test import APITestCase

from decks.leitner import record_answer
from decks.models import Card, Deck, StudySession

User = get_user_model()
TODAY = date(2026, 12, 17)


class StudySessionTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.deck = Deck.objects.create(owner=self.user, title='Deck')
        self.cards = [
            Card.objects.create(deck=self.deck, question=str(i), answer='a') for i in range(3)
        ]

    def test_answers_on_one_day_share_a_session(self):
        record_answer(self.user, self.cards[0], True, today=TODAY)
        record_answer(self.user, self.cards[1], False, today=TODAY)
        record_answer(self.user, self.cards[2], True, today=TODAY)
        session = StudySession.objects.get(user=self.user)
        self.assertEqual(
            (session.date, session.cards_reviewed, session.correct), (TODAY, 3, 2)
        )

    def test_each_day_gets_its_own_session(self):
        record_answer(self.user, self.cards[0], True, today=TODAY - timedelta(days=1))
        record_answer(self.user, self.cards[0], False, today=TODAY)
        sessions = list(StudySession.objects.values_list('date', 'cards_reviewed', 'correct'))
        self.assertEqual(sessions, [(TODAY, 1, 0), (TODAY - timedelta(days=1), 1, 1)])

    def test_sessions_are_per_user(self):
        bob = User.objects.create_user('bob')
        bob_card = Card.objects.create(
            deck=Deck.objects.create(owner=bob, title='B'), question='q', answer='a'
        )
        record_answer(self.user, self.cards[0], True, today=TODAY)
        record_answer(bob, bob_card, True, today=TODAY)
        self.assertEqual(StudySession.objects.filter(date=TODAY).count(), 2)
        self.assertEqual(StudySession.objects.get(user=bob).cards_reviewed, 1)

    def test_one_session_per_user_and_day(self):
        StudySession.objects.create(user=self.user, date=TODAY)
        with self.assertRaises(IntegrityError):
            StudySession.objects.create(user=self.user, date=TODAY)

    @mock.patch('decks.leitner.timezone.localdate', return_value=TODAY)
    def test_answer_endpoint_records_the_session(self, _today):
        self.client.force_authenticate(self.user)
        for card, correct in [(self.cards[0], True), (self.cards[1], False)]:
            self.client.post(f'/api/cards/{card.pk}/answer/', {'correct': correct}, format='json')
        session = StudySession.objects.get(user=self.user, date=TODAY)
        self.assertEqual((session.cards_reviewed, session.correct), (2, 1))

    def test_invalid_answer_records_nothing(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(f'/api/cards/{self.cards[0].pk}/answer/', {}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(StudySession.objects.exists())
