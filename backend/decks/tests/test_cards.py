from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, CardProgress, Deck


class CardUpdateDeleteTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Deck')
        self.card = Card.objects.create(deck=self.deck, question='Q', answer='A')
        self.url = f'/api/cards/{self.card.pk}/'

    def test_patch_updates_question_and_answer(self):
        response = self.client.patch(
            self.url, {'question': 'New Q', 'answer': 'New A'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.card.refresh_from_db()
        self.assertEqual((self.card.question, self.card.answer), ('New Q', 'New A'))

    def test_patch_rejects_blank_text(self):
        response = self.client.patch(self.url, {'answer': '   '}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.card.refresh_from_db()
        self.assertEqual(self.card.answer, 'A')

    def test_card_can_be_moved_to_another_of_your_decks(self):
        other = Deck.objects.create(owner=self.user, title='Other')
        CardProgress.objects.create(user=self.user, card=self.card, box=3)
        response = self.client.patch(self.url, {'deck': other.pk}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['deck'], other.pk)
        self.card.refresh_from_db()
        self.assertEqual(self.card.deck, other)
        # Its review progress goes with it.
        self.assertEqual(CardProgress.objects.get(card=self.card).box, 3)
        self.assertEqual((self.deck.cards.count(), other.cards.count()), (0, 1))

    def test_card_cannot_be_moved_to_someone_elses_deck(self):
        bob = get_user_model().objects.create_user('bob')
        theirs = Deck.objects.create(owner=bob, title='Theirs')
        response = self.client.patch(self.url, {'deck': theirs.pk}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('deck', response.json())
        self.card.refresh_from_db()
        self.assertEqual(self.card.deck, self.deck)

    def test_someone_elses_card_cannot_be_moved(self):
        bob = get_user_model().objects.create_user('bob')
        card = Card.objects.create(
            deck=Deck.objects.create(owner=bob, title='Theirs'), question='Q', answer='A'
        )
        response = self.client.patch(
            f'/api/cards/{card.pk}/', {'deck': self.deck.pk}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        card.refresh_from_db()
        self.assertEqual(card.deck.owner, bob)

    def test_put_with_same_deck_is_allowed(self):
        response = self.client.put(
            self.url,
            {'deck': self.deck.pk, 'question': 'Q2', 'answer': 'A2'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_delete_removes_card(self):
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Card.objects.filter(pk=self.card.pk).exists())
