from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from decks.models import Card, Deck


class DeckLanguageTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)

    def test_language_is_optional_and_can_be_set_and_changed(self):
        response = self.client.post('/api/decks/', {'title': 'Capitals'}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['language'], '')
        deck_id = response.data['id']

        response = self.client.post(
            '/api/decks/', {'title': 'Сөздер', 'language': 'kk'}, format='json'
        )
        self.assertEqual(response.data['language'], 'kk')

        response = self.client.patch(f'/api/decks/{deck_id}/', {'language': 'ru'}, format='json')
        self.assertEqual(response.data['language'], 'ru')
        for language in ('en', 'other', ''):
            response = self.client.patch(
                f'/api/decks/{deck_id}/', {'language': language}, format='json'
            )
            self.assertEqual(response.data['language'], language)
        self.assertEqual(Deck.objects.get(pk=deck_id).language, '')

    def test_unknown_languages_are_refused(self):
        response = self.client.post(
            '/api/decks/', {'title': 'X', 'language': 'de'}, format='json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('language', response.data)

    def test_copies_keep_the_language(self):
        deck = Deck.objects.create(owner=self.user, title='Words', language='kk', is_public=True)
        Card.objects.create(deck=deck, question='сәлем', answer='hello')
        copy = self.client.post(f'/api/decks/{deck.pk}/duplicate/').data
        self.assertEqual(copy['language'], 'kk')

        self.assertEqual(self.client.get(f'/api/shared/{deck.share_slug}/').data['language'], 'kk')
        bob = User.objects.create_user('bob')
        self.client.force_authenticate(bob)
        shared_copy = self.client.post(f'/api/shared/{deck.share_slug}/copy/').data
        self.assertEqual(shared_copy['language'], 'kk')
