"""Deck sharing: is_public and the random share_slug."""
import re
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APITestCase

from decks.models import Card, Deck, Tag, new_share_slug

User = get_user_model()
SLUG = re.compile(r'^[A-Za-z0-9_-]{12}$')


class ShareFieldTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Biology')

    def test_new_deck_is_private_with_a_random_url_safe_slug(self):
        self.assertFalse(self.deck.is_public)
        self.assertRegex(self.deck.share_slug, SLUG)

    def test_slugs_are_different_for_every_deck(self):
        slugs = {new_share_slug() for _ in range(500)}
        self.assertEqual(len(slugs), 500)
        other = Deck.objects.create(owner=self.user, title='Other')
        self.assertNotEqual(other.share_slug, self.deck.share_slug)

    def test_owner_sees_both_fields(self):
        body = self.client.get(f'/api/decks/{self.deck.pk}/').json()
        self.assertEqual((body['is_public'], body['share_slug']), (False, self.deck.share_slug))
        listed = self.client.get('/api/decks/').json()['results'][0]
        self.assertEqual(listed['share_slug'], self.deck.share_slug)

    def test_owner_can_make_the_deck_public_and_private_again(self):
        url = f'/api/decks/{self.deck.pk}/'
        body = self.client.patch(url, {'is_public': True}, format='json').json()
        self.assertTrue(body['is_public'])
        self.deck.refresh_from_db()
        self.assertTrue(self.deck.is_public)
        self.client.patch(url, {'is_public': False}, format='json')
        self.deck.refresh_from_db()
        self.assertFalse(self.deck.is_public)

    def test_share_slug_cannot_be_chosen_or_changed(self):
        created = self.client.post(
            '/api/decks/', {'title': 'Mine', 'share_slug': 'guessable'}, format='json'
        ).json()
        self.assertRegex(created['share_slug'], SLUG)
        before = self.deck.share_slug
        self.client.patch(f'/api/decks/{self.deck.pk}/', {'share_slug': 'abc'}, format='json')
        self.deck.refresh_from_db()
        self.assertEqual(self.deck.share_slug, before)

    def test_a_duplicate_is_private_with_its_own_slug(self):
        self.deck.is_public = True
        self.deck.save()
        Card.objects.create(deck=self.deck, question='q', answer='a')
        copy = self.client.post(f'/api/decks/{self.deck.pk}/duplicate/').json()
        self.assertFalse(copy['is_public'])
        self.assertNotEqual(copy['share_slug'], self.deck.share_slug)

    def test_another_user_cannot_make_my_deck_public(self):
        self.client.force_authenticate(User.objects.create_user('bob'))
        response = self.client.patch(
            f'/api/decks/{self.deck.pk}/', {'is_public': True}, format='json'
        )
        self.assertEqual(response.status_code, 404)
        self.deck.refresh_from_db()
        self.assertFalse(self.deck.is_public)


class SharedDeckViewTests(APITestCase):
    def setUp(self):
        cache.clear()  # throttle counters live in the cache
        self.owner = User.objects.create_user('alice')
        self.deck = Deck.objects.create(
            owner=self.owner, title='Biology', description='Lecture 3', is_public=True
        )
        self.deck.tags.add(
            Tag.objects.create(owner=self.owner, name='midterm'),
            Tag.objects.create(owner=self.owner, name='bio'),
        )
        Card.objects.create(deck=self.deck, question='Cell', answer='unit of life', hint='small')
        Card.objects.create(deck=self.deck, question='DNA', answer='genetic code')
        self.url = f'/api/shared/{self.deck.share_slug}/'

    def test_anyone_can_read_a_public_deck_without_logging_in(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['slug'], self.deck.share_slug)
        self.assertEqual(
            (body['title'], body['description'], body['owner']),
            ('Biology', 'Lecture 3', 'alice'),
        )
        self.assertEqual(body['tags'], ['bio', 'midterm'])
        self.assertEqual(body['card_count'], 2)
        self.assertEqual(
            body['cards'],
            [
                {'question': 'Cell', 'answer': 'unit of life', 'hint': 'small'},
                {'question': 'DNA', 'answer': 'genetic code', 'hint': ''},
            ],
        )

    def test_response_has_no_ids_or_private_details(self):
        body = self.client.get(self.url).json()
        self.assertNotIn('id', body)
        self.assertNotIn('is_public', body)
        self.assertNotIn('due_count', body)
        self.assertTrue(all(set(card) == {'question', 'answer', 'hint'} for card in body['cards']))

    def test_private_deck_is_not_found(self):
        Deck.objects.filter(pk=self.deck.pk).update(is_public=False)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_private_deck_is_not_found_even_for_its_owner(self):
        Deck.objects.filter(pk=self.deck.pk).update(is_public=False)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_unknown_slug_is_not_found(self):
        self.assertEqual(self.client.get('/api/shared/nope-not-real/').status_code, 404)

    def test_an_expired_or_bad_token_does_not_block_the_public_page(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer not-a-valid-token')
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_only_reading_is_allowed(self):
        self.assertEqual(self.client.delete(self.url).status_code, 405)
        self.assertEqual(self.client.put(self.url, {}, format='json').status_code, 405)

    def test_reading_takes_a_fixed_number_of_queries(self):
        for i in range(20):
            Card.objects.create(deck=self.deck, question=f'q{i}', answer='a')
        with self.assertNumQueries(3):  # the deck with its owner, its tags, its cards
            body = self.client.get(self.url).json()
        self.assertEqual(body['card_count'], 22)

    @mock.patch('rest_framework.throttling.ScopedRateThrottle.THROTTLE_RATES', {'shared': '2/min'})
    def test_requests_are_rate_limited_per_ip(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertEqual(self.client.get(self.url).status_code, 429)
