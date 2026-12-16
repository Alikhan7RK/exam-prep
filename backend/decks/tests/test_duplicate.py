from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, CardProgress, Deck, Tag


class DuplicateDeckTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Biology', description='Cells')
        self.deck.tags.add(Tag.objects.create(owner=self.user, name='science'))
        self.card = Card.objects.create(deck=self.deck, question='Q1', answer='A1', hint='H1')
        Card.objects.create(deck=self.deck, question='Q2', answer='A2')
        CardProgress.objects.create(user=self.user, card=self.card, box=4)
        self.url = f'/api/decks/{self.deck.pk}/duplicate/'

    def test_duplicate_copies_deck_tags_and_cards(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        body = response.json()
        self.assertNotEqual(body['id'], self.deck.pk)
        self.assertEqual(body['title'], 'Biology (copy)')
        self.assertEqual(body['description'], 'Cells')
        self.assertEqual(body['tags'], ['science'])
        self.assertEqual(body['card_count'], 2)
        copy = Deck.objects.get(pk=body['id'])
        self.assertEqual(
            list(copy.cards.values_list('question', 'answer', 'hint')),
            [('Q1', 'A1', 'H1'), ('Q2', 'A2', '')],
        )

    def test_progress_is_not_copied_and_original_is_unchanged(self):
        body = self.client.post(self.url).json()
        self.assertFalse(CardProgress.objects.filter(card__deck_id=body['id']).exists())
        self.assertEqual(CardProgress.objects.get(card=self.card).box, 4)
        self.assertEqual(self.deck.cards.count(), 2)

    def test_long_titles_stay_within_the_limit(self):
        self.deck.title = 'x' * 200
        self.deck.save()
        title = self.client.post(self.url).json()['title']
        self.assertEqual(len(title), 200)
        self.assertTrue(title.endswith(' (copy)'))

    def test_cannot_duplicate_another_users_deck(self):
        bob = get_user_model().objects.create_user('bob')
        self.client.force_authenticate(bob)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(Deck.objects.count(), 1)

    def test_requires_authentication(self):
        self.client.force_authenticate(None)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
