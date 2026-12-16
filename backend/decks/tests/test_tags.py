from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Deck, Tag


class DeckTagTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(self.user)

    def create(self, title, tags):
        response = self.client.post('/api/decks/', {'title': title, 'tags': tags}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.content)
        return response.json()

    def test_tags_are_normalized_sorted_and_deduplicated(self):
        deck = self.create('Physics', ['  Science', 'exam', 'science', ''])
        self.assertEqual(deck['tags'], ['exam', 'science'])
        self.assertEqual(Tag.objects.filter(owner=self.user).count(), 2)

    def test_tags_are_optional(self):
        response = self.client.post('/api/decks/', {'title': 'Plain'}, format='json')
        self.assertEqual(response.json()['tags'], [])

    def test_update_replaces_tags_and_reuses_existing_ones(self):
        deck = self.create('Physics', ['science'])
        self.create('Chemistry', ['science'])
        response = self.client.patch(
            f"/api/decks/{deck['id']}/", {'tags': ['exam', 'Science']}, format='json'
        )
        self.assertEqual(response.json()['tags'], ['exam', 'science'])
        self.assertEqual(Tag.objects.filter(owner=self.user, name='science').count(), 1)

    def test_patch_without_tags_keeps_them(self):
        deck = self.create('Physics', ['science'])
        response = self.client.patch(f"/api/decks/{deck['id']}/", {'title': 'P'}, format='json')
        self.assertEqual(response.json()['tags'], ['science'])

    def test_filter_decks_by_tag_case_insensitively(self):
        self.create('Physics', ['science'])
        self.create('History', ['humanities'])
        self.create('Chemistry', ['science', 'exam'])
        response = self.client.get('/api/decks/', {'tag': 'Science'})
        titles = sorted(d['title'] for d in response.json()['results'])
        self.assertEqual(titles, ['Chemistry', 'Physics'])
        self.assertEqual(self.client.get('/api/decks/', {'tag': 'none'}).json()['results'], [])

    def test_tag_filter_does_not_leak_other_users_decks(self):
        bob = get_user_model().objects.create_user('bob')
        bob_deck = Deck.objects.create(owner=bob, title='Bob')
        bob_deck.tags.add(Tag.objects.create(owner=bob, name='science'))
        self.create('Physics', ['science'])
        response = self.client.get('/api/decks/', {'tag': 'science'})
        self.assertEqual([d['title'] for d in response.json()['results']], ['Physics'])

    def test_too_many_or_too_long_tags_are_rejected(self):
        for tags in [[f't{i}' for i in range(11)], ['x' * 31]]:
            response = self.client.post(
                '/api/decks/', {'title': 'T', 'tags': tags}, format='json'
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn('tags', response.json())
