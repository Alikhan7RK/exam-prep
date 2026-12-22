from datetime import date, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from rest_framework import status
from rest_framework.test import APITestCase

from decks.leitner import REVIEW_INTERVAL_DAYS, due_cards, next_box, record_answer
from decks.models import Card, CardProgress, Deck

User = get_user_model()
TODAY = date(2026, 3, 10)


class NextBoxTests(SimpleTestCase):
    def test_correct_moves_up_one_box(self):
        for box in range(1, 5):
            self.assertEqual(next_box(box, True), box + 1)

    def test_correct_in_last_box_stays_there(self):
        self.assertEqual(next_box(5, True), 5)

    def test_wrong_goes_back_to_box_one(self):
        for box in range(1, 6):
            self.assertEqual(next_box(box, False), 1)

    def test_intervals_match_spec(self):
        self.assertEqual(REVIEW_INTERVAL_DAYS, {1: 1, 2: 2, 3: 4, 4: 7, 5: 14})


class RecordAnswerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.deck = Deck.objects.create(owner=self.user, title='Deck')
        self.card = Card.objects.create(deck=self.deck, question='Q', answer='A')

    def test_first_correct_answer_moves_new_card_to_box_two(self):
        progress = record_answer(self.user, self.card, True, today=TODAY)
        self.assertEqual(progress.box, 2)
        self.assertEqual(progress.next_review, TODAY + timedelta(days=2))

    def test_first_wrong_answer_keeps_card_in_box_one(self):
        progress = record_answer(self.user, self.card, False, today=TODAY)
        self.assertEqual(progress.box, 1)
        self.assertEqual(progress.next_review, TODAY + timedelta(days=1))

    def test_box_and_next_review_follow_the_schedule(self):
        expected = [(2, 2), (3, 4), (4, 7), (5, 14), (5, 14)]
        for box, days in expected:
            progress = record_answer(self.user, self.card, True, today=TODAY)
            self.assertEqual(progress.box, box)
            self.assertEqual(progress.next_review, TODAY + timedelta(days=days))

    def test_wrong_answer_resets_to_box_one(self):
        CardProgress.objects.create(user=self.user, card=self.card, box=4, next_review=TODAY)
        progress = record_answer(self.user, self.card, False, today=TODAY)
        self.assertEqual(progress.box, 1)
        self.assertEqual(progress.next_review, TODAY + timedelta(days=1))

    def test_progress_is_per_user(self):
        bob = User.objects.create_user('bob')
        record_answer(self.user, self.card, True, today=TODAY)
        record_answer(bob, self.card, False, today=TODAY)
        self.assertEqual(CardProgress.objects.get(user=self.user).box, 2)
        self.assertEqual(CardProgress.objects.get(user=bob).box, 1)
        self.assertEqual(CardProgress.objects.count(), 2)


class DueCardsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.deck = Deck.objects.create(owner=self.user, title='Deck')
        self.new = Card.objects.create(deck=self.deck, question='new', answer='a')
        self.due = Card.objects.create(deck=self.deck, question='due', answer='a')
        self.overdue = Card.objects.create(deck=self.deck, question='overdue', answer='a')
        self.later = Card.objects.create(deck=self.deck, question='later', answer='a')
        for card, when in [
            (self.due, TODAY),
            (self.overdue, TODAY - timedelta(days=3)),
            (self.later, TODAY + timedelta(days=1)),
        ]:
            CardProgress.objects.create(user=self.user, card=card, box=2, next_review=when)

    def test_new_due_and_overdue_cards_are_returned(self):
        self.assertEqual(
            list(due_cards(self.user, self.deck, today=TODAY)),
            [self.new, self.due, self.overdue],
        )

    def test_other_users_progress_is_ignored(self):
        bob = User.objects.create_user('bob')
        CardProgress.objects.create(
            user=bob, card=self.new, next_review=TODAY + timedelta(days=5)
        )
        self.assertIn(self.new, due_cards(self.user, self.deck, today=TODAY))

    def test_cards_from_other_decks_are_ignored(self):
        other = Deck.objects.create(owner=self.user, title='Other')
        Card.objects.create(deck=other, question='x', answer='y')
        self.assertEqual(due_cards(self.user, self.deck, today=TODAY).count(), 3)


@mock.patch('decks.leitner.timezone.localdate', return_value=TODAY)
class ReviewApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Deck')
        self.card = Card.objects.create(deck=self.deck, question='Q', answer='A')
        self.other = Card.objects.create(deck=self.deck, question='Q2', answer='A2')

    def test_review_lists_due_cards_with_box(self, _today):
        CardProgress.objects.create(user=self.user, card=self.other, box=3, next_review=TODAY)
        response = self.client.get(f'/api/decks/{self.deck.pk}/review/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        body = response.json()
        self.assertEqual(body['due_count'], 2)
        self.assertEqual(
            [(c['id'], c['box']) for c in body['cards']],
            [(self.card.pk, None), (self.other.pk, 3)],
        )

    def test_answer_correct_then_card_is_no_longer_due(self, _today):
        response = self.client.post(
            f'/api/cards/{self.card.pk}/answer/', {'correct': True}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            {
                'card': self.card.pk,
                'box': 2,
                'next_review': '2026-03-12',
                'ease_factor': 2.5,
                'interval': 1,
                'repetitions': 1,
            },
        )
        due = self.client.get(f'/api/decks/{self.deck.pk}/review/').json()
        self.assertEqual([c['id'] for c in due['cards']], [self.other.pk])

    def test_answer_wrong_resets_box(self, _today):
        CardProgress.objects.create(user=self.user, card=self.card, box=5, next_review=TODAY)
        response = self.client.post(
            f'/api/cards/{self.card.pk}/answer/', {'correct': False}, format='json'
        )
        self.assertEqual(response.json()['box'], 1)
        self.assertEqual(response.json()['next_review'], '2026-03-11')

    def test_answer_requires_correct_flag(self, _today):
        response = self.client.post(f'/api/cards/{self.card.pk}/answer/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(CardProgress.objects.exists())

    def test_cannot_review_or_answer_other_users_cards(self, _today):
        bob = User.objects.create_user('bob')
        self.client.force_authenticate(bob)
        self.assertEqual(
            self.client.get(f'/api/decks/{self.deck.pk}/review/').status_code, 404
        )
        response = self.client.post(
            f'/api/cards/{self.card.pk}/answer/', {'correct': True}, format='json'
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(CardProgress.objects.exists())
