"""POST /api/auth/delete/: delete your account after confirming the password."""
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APITestCase

from accounts.models import Profile
from decks.models import Card, CardProgress, Deck, StarredCard, StudySession

User = get_user_model()
PASSWORD = 'a-long-password-1'


class DeleteAccountTests(APITestCase):
    url = '/api/auth/delete/'

    def setUp(self):
        cache.clear()  # throttle counters live in the cache
        self.user = User.objects.create_user('alice', password=PASSWORD)
        self.client.force_authenticate(self.user)
        deck = Deck.objects.create(owner=self.user, title='Biology')
        card = Card.objects.create(deck=deck, question='q', answer='a')
        CardProgress.objects.create(user=self.user, card=card)
        StarredCard.objects.create(user=self.user, card=card)
        StudySession.objects.create(user=self.user, cards_reviewed=1)
        Profile.for_user(self.user)

    def delete(self, password=PASSWORD):
        return self.client.post(self.url, {'password': password}, format='json')

    def test_deletes_the_account_and_everything_in_it(self):
        self.assertEqual(self.delete().status_code, 204)
        self.assertFalse(User.objects.filter(username='alice').exists())
        for model in (Deck, Card, CardProgress, StarredCard, StudySession, Profile):
            self.assertFalse(model.objects.exists(), model.__name__)

    def test_wrong_or_missing_password_keeps_the_account(self):
        response = self.delete('wrong-password')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {'password': ['Your password is not correct.']})
        response = self.client.post(self.url, {}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('password', response.json())
        self.assertTrue(User.objects.filter(username='alice').exists())
        self.assertTrue(Deck.objects.exists())

    def test_other_users_are_left_alone(self):
        bob = User.objects.create_user('bob')
        Deck.objects.create(owner=bob, title='Mine')
        self.delete()
        self.assertTrue(User.objects.filter(username='bob').exists())
        self.assertEqual(Deck.objects.get().title, 'Mine')

    def test_needs_a_login(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.delete().status_code, 401)
        self.assertTrue(User.objects.filter(username='alice').exists())

    def test_the_old_token_stops_working(self):
        self.client.force_authenticate(None)
        token = self.client.post(
            '/api/auth/login/', {'username': 'alice', 'password': PASSWORD}, format='json'
        ).json()['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(self.delete().status_code, 204)
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)

    @mock.patch(
        'rest_framework.throttling.ScopedRateThrottle.THROTTLE_RATES', {'auth_password': '2/minute'}
    )
    def test_password_guesses_are_rate_limited(self):
        self.delete('wrong-1')
        self.delete('wrong-2')
        self.assertEqual(self.delete().status_code, 429)
        self.assertTrue(User.objects.filter(username='alice').exists())

    def test_only_post_is_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
