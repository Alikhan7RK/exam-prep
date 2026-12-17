from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from decks.models import Deck, Tag


class DeckSearchTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.make('Cell biology', 'Mitochondria and ribosomes', ['science', 'midterm'])
        self.make('World history', 'From Rome to Napoleon', ['humanities'])
        self.make('Organic chemistry', '', ['science'])

    def make(self, title, description, tags):
        deck = Deck.objects.create(owner=self.user, title=title, description=description)
        deck.tags.set(Tag.objects.get_or_create(owner=self.user, name=t)[0] for t in tags)
        return deck

    def search(self, query, **params):
        body = self.client.get('/api/decks/', {'search': query, **params}).json()
        return sorted(d['title'] for d in body['results'])

    def test_matches_title_case_insensitively(self):
        self.assertEqual(self.search('BIOLOGY'), ['Cell biology'])

    def test_matches_description(self):
        self.assertEqual(self.search('napoleon'), ['World history'])

    def test_matches_tags_without_duplicates(self):
        self.assertEqual(self.search('sci'), ['Cell biology', 'Organic chemistry'])

    def test_every_word_must_match_somewhere(self):
        self.assertEqual(self.search('science midterm'), ['Cell biology'])
        self.assertEqual(self.search('chemistry midterm'), [])

    def test_blank_search_returns_everything(self):
        self.assertEqual(len(self.search('   ')), 3)

    def test_search_combines_with_tag_filter_and_pagination(self):
        self.assertEqual(self.search('organic', tag='science'), ['Organic chemistry'])
        body = self.client.get('/api/decks/', {'search': 'science', 'page_size': 1}).json()
        self.assertEqual(body['count'], 2)
        self.assertEqual(len(body['results']), 1)

    def test_other_users_decks_are_not_searched(self):
        bob = get_user_model().objects.create_user('bob')
        Deck.objects.create(owner=bob, title='Biology for Bob')
        self.assertEqual(self.search('biology'), ['Cell biology'])

    def test_search_does_not_affect_deck_detail(self):
        deck = Deck.objects.get(title='World history')
        response = self.client.get(f'/api/decks/{deck.pk}/', {'search': 'nothing'})
        self.assertEqual(response.status_code, 200)
