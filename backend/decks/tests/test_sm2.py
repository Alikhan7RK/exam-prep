from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from rest_framework.test import APITestCase

from accounts.models import Profile
from decks import sm2
from decks.leitner import record_answer, undo_answer
from decks.models import Card, Deck
from decks.sm2 import Sm2State, next_ease, review

TODAY = date(2026, 12, 22)


class Sm2MathsTests(SimpleTestCase):
    def test_ease_factor_changes_with_the_grade(self):
        self.assertEqual(next_ease(2.5, 5), 2.6)
        self.assertEqual(next_ease(2.5, 4), 2.5)
        self.assertEqual(next_ease(2.5, 3), 2.36)
        self.assertEqual(next_ease(2.5, 2), 2.18)
        self.assertEqual(next_ease(2.5, 1), 1.96)
        self.assertEqual(next_ease(2.5, 0), 1.7)

    def test_ease_factor_never_drops_below_1_3(self):
        self.assertEqual(next_ease(1.4, 0), 1.3)
        self.assertEqual(next_ease(1.3, 3), 1.3)

    def test_intervals_are_1_then_6_then_times_the_ease(self):
        state = Sm2State()
        state = review(state, 4)
        self.assertEqual(state, Sm2State(2.5, 1, 1))
        state = review(state, 4)
        self.assertEqual(state, Sm2State(2.5, 6, 2))
        state = review(state, 4)
        self.assertEqual(state, Sm2State(2.5, 15, 3))  # 6 × 2.5
        state = review(state, 5)
        self.assertEqual(state, Sm2State(2.6, 38, 4))  # 15 × 2.5 = 37.5, rounded

    def test_the_old_ease_sets_the_interval_the_new_one_is_kept(self):
        state = review(Sm2State(2.0, 10, 3), 3)
        self.assertEqual(state, Sm2State(1.86, 20, 4))

    def test_a_failed_card_starts_over_but_keeps_its_lower_ease(self):
        state = review(Sm2State(2.5, 15, 3), 2)
        self.assertEqual(state, Sm2State(2.18, 1, 0))
        self.assertEqual(review(state, 3).interval, 1)

    def test_grades_outside_0_to_5_are_refused(self):
        for grade in (-1, 6):
            with self.assertRaises(ValueError):
                review(Sm2State(), grade)


class RecordAnswerAlgorithmTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        deck = Deck.objects.create(owner=self.user, title='D')
        self.card = Card.objects.create(deck=deck, question='q', answer='a')

    def answer(self, correct, days_later=0, **kwargs):
        return record_answer(
            self.user, self.card, correct, today=TODAY + timedelta(days=days_later), **kwargs
        )

    def test_leitner_sets_the_date_and_sm2_state_still_moves(self):
        self.answer(True)
        progress = self.answer(True, 2)
        self.assertEqual(progress.box, 3)
        self.assertEqual(progress.next_review, TODAY + timedelta(days=2 + 4))
        self.assertEqual((progress.interval, progress.repetitions), (6, 2))

    def test_sm2_sets_the_date(self):
        self.answer(True, use_sm2=True)
        progress = self.answer(True, 1, use_sm2=True)
        self.assertEqual(progress.next_review, TODAY + timedelta(days=1 + 6))
        progress = self.answer(None, 7, grade=5, use_sm2=True)
        self.assertEqual(progress.next_review, TODAY + timedelta(days=7 + 15))
        self.assertEqual(progress.ease_factor, 2.6)

    def test_a_wrong_answer_counts_as_grade_1(self):
        progress = self.answer(False, use_sm2=True)
        self.assertEqual(progress.ease_factor, next_ease(sm2.START_EASE, 1))
        self.assertEqual(progress.next_review, TODAY + timedelta(days=1))

    def test_undo_restores_the_sm2_state(self):
        self.answer(True, use_sm2=True)
        self.answer(True, 1, use_sm2=True)
        undone = undo_answer(self.user, self.card)
        self.assertEqual((undone.ease_factor, undone.interval, undone.repetitions), (2.5, 1, 1))
        self.assertEqual(undone.next_review, TODAY + timedelta(days=1))


class AlgorithmSettingTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        deck = Deck.objects.create(owner=self.user, title='D')
        self.card = Card.objects.create(deck=deck, question='q', answer='a')

    def test_leitner_is_the_default_and_sm2_can_be_chosen(self):
        self.assertEqual(self.client.get('/api/auth/settings/').data['algorithm'], 'leitner')
        response = self.client.patch('/api/auth/settings/', {'algorithm': 'sm2'}, format='json')
        self.assertEqual(response.data['algorithm'], 'sm2')
        self.assertEqual(Profile.for_user(self.user).algorithm, 'sm2')
        response = self.client.patch('/api/auth/settings/', {'algorithm': 'fsrs'}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_answers_follow_the_chosen_algorithm(self):
        url = f'/api/cards/{self.card.pk}/answer/'
        self.client.post(url, {'correct': True}, format='json')
        data = self.client.post(url, {'correct': True}, format='json').data
        self.assertEqual(data['box'], 3)  # Leitner: box 3 is 4 days away
        self.assertEqual((data['interval'], data['repetitions'], data['ease_factor']), (6, 2, 2.5))

        Profile.objects.filter(user=self.user).update(algorithm='sm2')
        today = Profile.for_user(self.user).today()
        data = self.client.post(url, {'correct': True}, format='json').data
        self.assertEqual(data['interval'], 15)
        self.assertEqual(data['next_review'], (today + timedelta(days=15)).isoformat())
