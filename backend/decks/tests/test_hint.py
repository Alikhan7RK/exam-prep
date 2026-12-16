from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, Deck


class CardHintTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Deck')

    def test_hint_is_optional_and_defaults_to_empty(self):
        response = self.client.post(
            '/api/cards/', {'deck': self.deck.pk, 'question': 'Q', 'answer': 'A'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()['hint'], '')

    def test_create_and_update_hint(self):
        response = self.client.post(
            '/api/cards/',
            {'deck': self.deck.pk, 'question': 'Capital of France?', 'answer': 'Paris',
             'hint': 'City of light'},
            format='json',
        )
        self.assertEqual(response.json()['hint'], 'City of light')
        card_id = response.json()['id']
        response = self.client.patch(f'/api/cards/{card_id}/', {'hint': 'Eiffel'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Card.objects.get(pk=card_id).hint, 'Eiffel')

    def test_hint_is_limited_to_300_characters(self):
        response = self.client.post(
            '/api/cards/',
            {'deck': self.deck.pk, 'question': 'Q', 'answer': 'A', 'hint': 'x' * 301},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('hint', response.json())

    def test_hint_is_returned_by_cards_and_review_endpoints(self):
        Card.objects.create(deck=self.deck, question='Q', answer='A', hint='H')
        cards = self.client.get(f'/api/decks/{self.deck.pk}/cards/').json()
        self.assertEqual(cards[0]['hint'], 'H')
        review = self.client.get(f'/api/decks/{self.deck.pk}/review/').json()
        self.assertEqual(review['cards'][0]['hint'], 'H')
