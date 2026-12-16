from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Deck


class DeckPaginationTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(self.user)
        Deck.objects.bulk_create(
            Deck(owner=self.user, title=f'Deck {i:02d}') for i in range(25)
        )

    def test_first_page_has_20_decks_and_a_next_link(self):
        body = self.client.get('/api/decks/').json()
        self.assertEqual(body['count'], 25)
        self.assertEqual(len(body['results']), 20)
        self.assertIsNone(body['previous'])
        self.assertIn('page=2', body['next'])

    def test_last_page_has_the_rest(self):
        body = self.client.get('/api/decks/', {'page': 2}).json()
        self.assertEqual(len(body['results']), 5)
        self.assertIsNone(body['next'])

    def test_pages_do_not_overlap(self):
        first = self.client.get('/api/decks/').json()['results']
        second = self.client.get('/api/decks/', {'page': 2}).json()['results']
        ids = [d['id'] for d in first + second]
        self.assertEqual(len(set(ids)), 25)

    def test_page_size_can_be_chosen_up_to_100(self):
        body = self.client.get('/api/decks/', {'page_size': 10}).json()
        self.assertEqual(len(body['results']), 10)
        Deck.objects.bulk_create(Deck(owner=self.user, title='More') for _ in range(100))
        body = self.client.get('/api/decks/', {'page_size': 500}).json()
        self.assertEqual(len(body['results']), 100)

    def test_page_out_of_range_is_404(self):
        response = self.client.get('/api/decks/', {'page': 9})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_tag_filter_is_paginated_too(self):
        body = self.client.get('/api/decks/', {'tag': 'none'}).json()
        self.assertEqual((body['count'], body['results']), (0, []))
