from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, Deck

User = get_user_model()


class AnonymousAccessTests(APITestCase):
    def test_api_requires_authentication(self):
        for url in ['/api/decks/', '/api/cards/']:
            response = self.client.get(url)
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED, url)


class DeckOwnershipTests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user('alice')
        self.bob = User.objects.create_user('bob')
        self.alice_deck = Deck.objects.create(owner=self.alice, title='Alice deck')
        self.bob_deck = Deck.objects.create(owner=self.bob, title='Bob deck')
        self.bob_card = Card.objects.create(deck=self.bob_deck, question='Q', answer='A')
        self.client.force_authenticate(self.alice)

    def test_new_deck_is_owned_by_current_user(self):
        response = self.client.post('/api/decks/', {'title': 'Mine'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()['owner'], 'alice')
        self.assertEqual(Deck.objects.get(pk=response.json()['id']).owner, self.alice)

    def test_owner_cannot_be_set_by_client(self):
        response = self.client.post(
            '/api/decks/', {'title': 'Mine', 'owner': self.bob.pk}, format='json'
        )
        self.assertEqual(Deck.objects.get(pk=response.json()['id']).owner, self.alice)

    def test_list_shows_only_own_decks(self):
        titles = [d['title'] for d in self.client.get('/api/decks/').json()['results']]
        self.assertEqual(titles, ['Alice deck'])

    def test_cannot_read_update_or_delete_other_users_deck(self):
        url = f'/api/decks/{self.bob_deck.pk}/'
        self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)
        response = self.client.patch(url, {'title': 'Hacked'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)
        self.bob_deck.refresh_from_db()
        self.assertEqual(self.bob_deck.title, 'Bob deck')

    def test_deck_actions_are_scoped_to_owner(self):
        base = f'/api/decks/{self.bob_deck.pk}'
        self.assertEqual(self.client.get(f'{base}/cards/').status_code, 404)
        self.assertEqual(self.client.get(f'{base}/quiz/').status_code, 404)
        response = self.client.post(f'{base}/generate/', {'notes': 'A - b'}, format='json')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.bob_deck.cards.count(), 1)

    def test_cards_list_shows_only_own_cards(self):
        Card.objects.create(deck=self.alice_deck, question='Mine', answer='A')
        questions = [c['question'] for c in self.client.get('/api/cards/').json()]
        self.assertEqual(questions, ['Mine'])

    def test_cannot_access_other_users_card(self):
        url = f'/api/cards/{self.bob_card.pk}/'
        self.assertEqual(self.client.get(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Card.objects.filter(pk=self.bob_card.pk).exists())

    def test_cannot_add_card_to_other_users_deck(self):
        response = self.client.post(
            '/api/cards/',
            {'deck': self.bob_deck.pk, 'question': 'x', 'answer': 'y'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('deck', response.json())
        self.assertEqual(self.bob_deck.cards.count(), 1)
