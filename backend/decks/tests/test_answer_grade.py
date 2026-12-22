from datetime import timedelta

from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from accounts.models import Profile
from decks.models import Card, CardProgress, Deck


class AnswerGradeTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        deck = Deck.objects.create(owner=self.user, title='D')
        self.card = Card.objects.create(deck=deck, question='q', answer='a')
        self.url = f'/api/cards/{self.card.pk}/answer/'
        Profile.objects.create(user=self.user, algorithm='sm2')
        self.today = Profile.for_user(self.user).today()

    def answer(self, body):
        return self.client.post(self.url, body, format='json')

    def test_sm2_grades_set_the_ease_and_the_date(self):
        self.answer({'grade': 5})
        data = self.answer({'grade': 5}).data
        self.assertEqual((data['ease_factor'], data['interval'], data['repetitions']), (2.7, 6, 2))
        self.assertEqual(data['next_review'], (self.today + timedelta(days=6)).isoformat())
        data = self.answer({'grade': 3}).data
        self.assertEqual((data['ease_factor'], data['interval']), (2.56, 16))  # 6 x 2.7

    def test_a_grade_below_3_is_a_wrong_answer(self):
        self.answer({'grade': 4})
        data = self.answer({'grade': 2}).data
        self.assertEqual((data['box'], data['interval'], data['repetitions']), (1, 1, 0))
        progress = CardProgress.objects.get()
        self.assertEqual((progress.correct_count, progress.wrong_count), (1, 1))
        self.assertFalse(progress.last_correct)

    def test_grade_or_correct_but_not_both_or_neither(self):
        for body in ({}, {'correct': True, 'grade': 4}):
            response = self.answer(body)
            self.assertEqual(response.status_code, 400)
            self.assertIn('either', str(response.data))
        for grade in (-1, 6, 'good'):
            self.assertEqual(self.answer({'grade': grade}).status_code, 400)
        self.assertFalse(CardProgress.objects.exists())

    def test_leitner_users_can_send_grades_too(self):
        Profile.objects.filter(user=self.user).update(algorithm='leitner')
        data = self.answer({'grade': 3}).data
        self.assertEqual(data['box'], 2)
        self.assertEqual(data['next_review'], (self.today + timedelta(days=2)).isoformat())

    def test_the_error_is_translated(self):
        response = self.client.post(self.url, {}, format='json', HTTP_ACCEPT_LANGUAGE='kk')
        self.assertIn('біреуін ғана жіберіңіз', str(response.data))
