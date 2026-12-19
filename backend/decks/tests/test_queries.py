"""The deck list costs the same number of queries for 1 deck or a full page of them."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.models import Profile
from decks.models import Card, CardProgress, Deck, Tag

User = get_user_model()

# Profile (for "today"), pagination count, the decks with both counts, prefetched tags.
LIST_QUERIES = 4
# Profile, the deck with both counts, prefetched tags.
DETAIL_QUERIES = 3


class DeckListQueryCountTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        Profile.objects.create(user=self.user, timezone='Asia/Qyzylorda')
        self.client.force_authenticate(self.user)
        self.tags = [Tag.objects.create(owner=self.user, name=n) for n in ('exam', 'math')]

    def add_decks(self, n):
        """Decks with cards, tags and some review progress, so every count has work to do."""
        later = timezone.localdate() + timedelta(days=7)
        for _ in range(n):
            deck = Deck.objects.create(owner=self.user, title='Exam deck')
            deck.tags.set(self.tags)
            cards = Card.objects.bulk_create(
                Card(deck=deck, question=f'q{i}', answer='a') for i in range(3)
            )
            CardProgress.objects.create(user=self.user, card=cards[0], next_review=later)

    def assert_list_queries(self, query, expected_decks):
        with self.assertNumQueries(LIST_QUERIES):
            response = self.client.get(f'/api/decks/{query}')
        self.assertEqual(response.status_code, 200)
        results = response.json()['results']
        self.assertEqual(len(results), expected_decks)
        self.assertTrue(all((d['card_count'], d['due_count']) == (3, 2) for d in results))

    def test_list_queries_do_not_grow_with_the_number_of_decks(self):
        for total, query in ((1, ''), (5, ''), (20, ''), (60, '?page_size=60')):
            self.add_decks(total - Deck.objects.count())
            with self.subTest(decks=total):
                self.assert_list_queries(query, total)

    def test_filtered_list_queries_do_not_grow_either(self):
        self.add_decks(25)
        self.assert_list_queries('?tag=exam&page_size=50', 25)
        self.assert_list_queries('?search=exam+deck&page_size=50', 25)

    def test_detail_uses_a_fixed_number_of_queries(self):
        self.add_decks(3)
        deck = Deck.objects.first()
        with self.assertNumQueries(DETAIL_QUERIES):
            body = self.client.get(f'/api/decks/{deck.pk}/').json()
        self.assertEqual((body['card_count'], body['due_count']), (3, 2))
