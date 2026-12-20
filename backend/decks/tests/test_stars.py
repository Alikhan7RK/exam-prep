"""Starred cards: personal stars, the toggle endpoint and starred-only review."""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from decks.models import Card, CardProgress, Deck, StarredCard

User = get_user_model()


class StarTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Biology')
        self.cards = [
            Card.objects.create(deck=self.deck, question=f'Q{i}', answer=f'A{i}')
            for i in range(3)
        ]
        self.card = self.cards[0]
        self.url = f'/api/cards/{self.card.pk}/star/'

    def test_cards_start_unstarred(self):
        listed = self.client.get(f'/api/decks/{self.deck.pk}/cards/').json()
        self.assertEqual([c['starred'] for c in listed], [False, False, False])

    def test_empty_body_toggles_the_star(self):
        self.assertEqual(self.client.post(self.url).json(), {'card': self.card.pk, 'starred': True})
        self.assertTrue(StarredCard.objects.filter(user=self.user, card=self.card).exists())
        self.assertEqual(self.client.post(self.url).json()['starred'], False)
        self.assertFalse(StarredCard.objects.exists())

    def test_explicit_value_sets_the_star_and_is_idempotent(self):
        for _ in range(2):
            body = self.client.post(self.url, {'starred': True}, format='json').json()
            self.assertTrue(body['starred'])
        self.assertEqual(StarredCard.objects.count(), 1)
        for _ in range(2):
            body = self.client.post(self.url, {'starred': False}, format='json').json()
            self.assertFalse(body['starred'])
        self.assertEqual(StarredCard.objects.count(), 0)

    def test_bad_value_is_rejected(self):
        response = self.client.post(self.url, {'starred': 'maybe'}, format='json')
        self.assertEqual(response.status_code, 400)

    def test_starred_shows_in_card_list_detail_and_review(self):
        self.client.post(self.url)
        listed = self.client.get(f'/api/decks/{self.deck.pk}/cards/').json()
        self.assertEqual([c['starred'] for c in listed], [True, False, False])
        detail = self.client.get(f'/api/cards/{self.card.pk}/').json()
        self.assertTrue(detail['starred'])
        review = self.client.get(f'/api/decks/{self.deck.pk}/review/').json()
        self.assertEqual([c['starred'] for c in review['cards']], [True, False, False])

    def test_editing_a_card_keeps_its_star(self):
        self.client.post(self.url)
        body = self.client.patch(
            f'/api/cards/{self.card.pk}/', {'answer': 'new'}, format='json'
        ).json()
        self.assertTrue(body['starred'])

    def test_review_can_be_limited_to_starred_due_cards(self):
        self.client.post(self.url)
        self.client.post(f'/api/cards/{self.cards[1].pk}/star/')
        CardProgress.objects.create(
            user=self.user, card=self.cards[1], next_review='2999-01-01'
        )
        review = self.client.get(f'/api/decks/{self.deck.pk}/review/?starred=true').json()
        self.assertEqual([c['id'] for c in review['cards']], [self.card.pk])
        self.assertEqual(review['due_count'], 1)
        everything = self.client.get(f'/api/decks/{self.deck.pk}/review/?starred=false').json()
        self.assertEqual(len(everything['cards']), 2)

    def test_only_the_owner_can_star_their_cards(self):
        self.client.force_authenticate(User.objects.create_user('bob'))
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(self.url).status_code, 401)
        self.assertFalse(StarredCard.objects.exists())

    def test_deleting_the_card_removes_its_star(self):
        self.client.post(self.url)
        self.client.delete(f'/api/cards/{self.card.pk}/')
        self.assertFalse(StarredCard.objects.exists())

    def test_stars_add_no_query_per_card(self):
        url = f'/api/decks/{self.deck.pk}/cards/'
        self.client.get(url)  # creates the profile
        with self.assertNumQueries(4) as unstarred:
            self.client.get(url)
        for card in self.cards:
            StarredCard.objects.create(user=self.user, card=card)
        with self.assertNumQueries(len(unstarred.captured_queries)):
            self.client.get(url)

    def test_only_post_is_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
