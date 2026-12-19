"""card_count and due_count on the deck list and deck detail responses."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from accounts.models import Profile
from decks.models import Card, CardProgress, Deck, Tag

from .test_local_day import HALF_PAST_MIDNIGHT, LOCAL_DAY, UTC_DAY, ZONE, at

User = get_user_model()


class DeckCountTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Physics')
        self.cards = [
            Card.objects.create(deck=self.deck, question=str(i), answer='a') for i in range(4)
        ]

    def schedule(self, card, next_review, user=None):
        CardProgress.objects.create(user=user or self.user, card=card, next_review=next_review)

    def listed(self, query=''):
        response = self.client.get(f'/api/decks/{query}')
        self.assertEqual(response.status_code, 200)
        return {d['title']: (d['card_count'], d['due_count']) for d in response.json()['results']}

    def detail(self, deck):
        body = self.client.get(f'/api/decks/{deck.pk}/').json()
        return body['card_count'], body['due_count']

    def test_new_and_overdue_cards_are_due_and_future_ones_are_not(self):
        with at(HALF_PAST_MIDNIGHT):
            self.schedule(self.cards[0], UTC_DAY + timedelta(days=3))  # later
            self.schedule(self.cards[1], UTC_DAY)  # today
            self.schedule(self.cards[2], UTC_DAY - timedelta(days=2))  # overdue
            self.assertEqual(self.listed(), {'Physics': (4, 3)})
            self.assertEqual(self.detail(self.deck), (4, 3))

    def test_counts_match_the_review_endpoint(self):
        self.schedule(self.cards[0], UTC_DAY + timedelta(days=30))
        review = self.client.get(f'/api/decks/{self.deck.pk}/review/').json()
        self.assertEqual(self.detail(self.deck)[1], review['due_count'])

    def test_empty_deck_has_zero_of_both(self):
        empty = Deck.objects.create(owner=self.user, title='Empty')
        self.assertEqual(self.listed()['Empty'], (0, 0))
        self.assertEqual(self.detail(empty), (0, 0))

    def test_each_deck_gets_its_own_counts(self):
        other = Deck.objects.create(owner=self.user, title='Chemistry')
        Card.objects.create(deck=other, question='q', answer='a')
        self.schedule(self.cards[0], UTC_DAY + timedelta(days=365))
        self.assertEqual(self.listed(), {'Physics': (4, 3), 'Chemistry': (1, 1)})

    def test_another_users_progress_does_not_change_the_count(self):
        bob = User.objects.create_user('bob')
        for card in self.cards:
            self.schedule(card, UTC_DAY + timedelta(days=365), user=bob)
        self.assertEqual(self.listed(), {'Physics': (4, 4)})

    def test_due_today_follows_the_users_time_zone(self):
        # At 00:30 local time the card scheduled for the new local day is already due,
        # although it is still the day before in UTC.
        self.schedule(self.cards[0], LOCAL_DAY)
        with at(HALF_PAST_MIDNIGHT):
            self.assertEqual(self.listed(), {'Physics': (4, 3)})
            Profile.objects.filter(user=self.user).update(timezone=ZONE)
            self.assertEqual(self.listed(), {'Physics': (4, 4)})
            self.assertEqual(self.detail(self.deck), (4, 4))

    def test_tag_and_search_filters_keep_the_counts(self):
        self.deck.tags.add(
            Tag.objects.create(owner=self.user, name='exam'),
            Tag.objects.create(owner=self.user, name='science'),
        )
        self.schedule(self.cards[0], UTC_DAY + timedelta(days=365))
        self.assertEqual(self.listed('?tag=exam'), {'Physics': (4, 3)})
        self.assertEqual(self.listed('?search=e'), {'Physics': (4, 3)})

    def test_counted_list_keeps_the_newest_first_order(self):
        for title in ('B', 'C'):
            Deck.objects.create(owner=self.user, title=title)
        self.assertEqual(list(self.listed()), ['C', 'B', 'Physics'])

    def test_created_and_updated_decks_include_the_counts(self):
        created = self.client.post('/api/decks/', {'title': 'New'}, format='json').json()
        self.assertEqual((created['card_count'], created['due_count']), (0, 0))
        updated = self.client.patch(
            f'/api/decks/{self.deck.pk}/', {'title': 'Physics I'}, format='json'
        ).json()
        self.assertEqual((updated['card_count'], updated['due_count']), (4, 4))
