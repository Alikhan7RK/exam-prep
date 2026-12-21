from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, CardProgress, Deck

User = get_user_model()


class BulkDeleteTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Deck')
        self.cards = [
            Card.objects.create(deck=self.deck, question=f'q{i}', answer='a') for i in range(4)
        ]
        self.url = f'/api/decks/{self.deck.pk}/cards/bulk-delete/'

    def post(self, ids, url=None):
        return self.client.post(url or self.url, {'ids': ids}, format='json')

    def test_deletes_the_chosen_cards(self):
        CardProgress.objects.create(user=self.user, card=self.cards[0])
        response = self.post([self.cards[0].pk, self.cards[2].pk])
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json(), {'deleted': 2})
        self.assertEqual(
            list(self.deck.cards.values_list('question', flat=True)), ['q1', 'q3']
        )
        self.assertFalse(CardProgress.objects.exists())

    def test_cards_of_other_decks_are_left_alone(self):
        other = Deck.objects.create(owner=self.user, title='Other')
        mine_elsewhere = Card.objects.create(deck=other, question='x', answer='y')
        bob = User.objects.create_user('bob')
        theirs = Card.objects.create(
            deck=Deck.objects.create(owner=bob, title='B'), question='x', answer='y'
        )
        response = self.post([self.cards[1].pk, mine_elsewhere.pk, theirs.pk, 999999])
        self.assertEqual(response.json(), {'deleted': 1})
        self.assertTrue(Card.objects.filter(pk__in=[mine_elsewhere.pk, theirs.pk]).count() == 2)

    def test_needs_a_list_of_ids(self):
        for body in ({}, {'ids': []}, {'ids': 'all'}, {'ids': [0]}):
            with self.subTest(body=body):
                response = self.client.post(self.url, body, format='json')
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.deck.cards.count(), 4)

    def test_at_most_1000_ids(self):
        response = self.post(list(range(1, 1002)))
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_only_in_your_own_decks(self):
        self.client.force_authenticate(User.objects.create_user('bob'))
        response = self.post([self.cards[0].pk])
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.client.force_authenticate(None)
        response = self.post([self.cards[0].pk])
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.deck.cards.count(), 4)
