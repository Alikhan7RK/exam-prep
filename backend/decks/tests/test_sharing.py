"""Deck sharing: is_public and the random share_slug."""
import re
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APITestCase

from decks.models import Card, CardProgress, Deck, Tag, new_share_slug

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

    def test_show_owner_is_off_by_default_and_the_owner_can_turn_it_on(self):
        url = f'/api/decks/{self.deck.pk}/'
        self.assertFalse(self.client.get(url).json()['show_owner'])
        body = self.client.patch(url, {'show_owner': True}, format='json').json()
        self.assertTrue(body['show_owner'])
        self.deck.refresh_from_db()
        self.assertTrue(self.deck.show_owner)

    def test_a_copy_does_not_show_its_owner(self):
        self.deck.is_public = self.deck.show_owner = True
        self.deck.save()
        copy = self.client.post(f'/api/decks/{self.deck.pk}/duplicate/').json()
        self.assertFalse(copy['show_owner'])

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


class RegenerateShareSlugTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Biology', is_public=True)
        self.url = f'/api/decks/{self.deck.pk}/share/regenerate/'

    def test_gives_the_deck_a_new_random_slug(self):
        old = self.deck.share_slug
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 200)
        self.deck.refresh_from_db()
        self.assertNotEqual(self.deck.share_slug, old)
        self.assertRegex(self.deck.share_slug, SLUG)
        self.assertEqual(response.json()['share_slug'], self.deck.share_slug)

    def test_old_link_stops_working_and_new_one_works(self):
        old = self.deck.share_slug
        new = self.client.post(self.url).json()['share_slug']
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(f'/api/shared/{old}/').status_code, 404)
        self.assertEqual(self.client.get(f'/api/shared/{new}/').status_code, 200)

    def test_sharing_stays_as_it_was(self):
        self.assertTrue(self.client.post(self.url).json()['is_public'])
        self.deck.is_public = False
        self.deck.save()
        self.assertFalse(self.client.post(self.url).json()['is_public'])

    def test_only_the_owner_can_regenerate(self):
        old = self.deck.share_slug
        self.client.force_authenticate(User.objects.create_user('bob'))
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(self.url).status_code, 401)
        self.deck.refresh_from_db()
        self.assertEqual(self.deck.share_slug, old)

    def test_only_post_is_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)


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
            ('Biology', 'Lecture 3', None),
        )
        self.assertEqual(body['tags'], ['bio', 'midterm'])
        self.assertEqual(body['card_count'], 2)
        self.assertEqual(
            body['cards'],
            [
                {'question': 'Cell', 'answer': 'unit of life', 'hint': 'small', 'image_url': ''},
                {'question': 'DNA', 'answer': 'genetic code', 'hint': '', 'image_url': ''},
            ],
        )

    def test_owner_name_is_hidden_unless_the_owner_opts_in(self):
        self.assertIsNone(self.client.get(self.url).json()['owner'])
        self.deck.show_owner = True
        self.deck.save()
        self.assertEqual(self.client.get(self.url).json()['owner'], 'alice')

    def test_response_has_no_ids_or_private_details(self):
        body = self.client.get(self.url).json()
        self.assertNotIn('id', body)
        self.assertNotIn('is_public', body)
        self.assertNotIn('due_count', body)
        card_fields = {'question', 'answer', 'hint', 'image_url'}
        self.assertTrue(all(set(card) == card_fields for card in body['cards']))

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


class SharedDeckCopyTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user('alice')
        self.deck = Deck.objects.create(
            owner=self.owner, title='Biology', description='Lecture 3', is_public=True
        )
        self.deck.tags.add(Tag.objects.create(owner=self.owner, name='bio'))
        self.cards = [
            Card.objects.create(deck=self.deck, question='Cell', answer='unit', hint='small'),
            Card.objects.create(deck=self.deck, question='DNA', answer='code'),
        ]
        CardProgress.objects.create(user=self.owner, card=self.cards[0], box=4)
        self.bob = User.objects.create_user('bob')
        self.url = f'/api/shared/{self.deck.share_slug}/copy/'

    def copy(self):
        return self.client.post(self.url)

    def test_copy_needs_a_login(self):
        self.assertEqual(self.copy().status_code, 401)
        self.assertEqual(Deck.objects.count(), 1)

    def test_copy_creates_a_private_deck_of_my_own_with_the_cards(self):
        self.client.force_authenticate(self.bob)
        response = self.copy()
        self.assertEqual(response.status_code, 201)
        body = response.json()
        copy = Deck.objects.get(pk=body['id'])
        self.assertEqual(copy.owner, self.bob)
        self.assertEqual((copy.title, copy.description), ('Biology', 'Lecture 3'))
        self.assertFalse(copy.is_public)
        self.assertNotEqual(copy.share_slug, self.deck.share_slug)
        self.assertEqual(
            list(copy.cards.values_list('question', 'answer', 'hint')),
            [('Cell', 'unit', 'small'), ('DNA', 'code', '')],
        )
        self.assertEqual(
            (body['owner'], body['card_count'], body['due_count'], body['tags']),
            ('bob', 2, 2, ['bio']),
        )

    def test_copy_has_no_review_progress(self):
        self.client.force_authenticate(self.bob)
        copy = Deck.objects.get(pk=self.copy().json()['id'])
        self.assertFalse(CardProgress.objects.filter(card__deck=copy).exists())
        self.assertEqual(CardProgress.objects.filter(user=self.bob).count(), 0)

    def test_tags_are_the_copiers_own(self):
        mine = Tag.objects.create(owner=self.bob, name='bio')
        self.client.force_authenticate(self.bob)
        copy = Deck.objects.get(pk=self.copy().json()['id'])
        self.assertEqual(list(copy.tags.all()), [mine])
        self.assertEqual(Tag.objects.filter(owner=self.bob).count(), 1)

    def test_the_original_is_left_alone(self):
        self.client.force_authenticate(self.bob)
        self.copy()
        self.assertEqual(self.deck.cards.count(), 2)
        self.assertEqual(Deck.objects.filter(owner=self.owner).count(), 1)

    def test_private_or_unknown_decks_cannot_be_copied(self):
        self.client.force_authenticate(self.bob)
        Deck.objects.filter(pk=self.deck.pk).update(is_public=False)
        self.assertEqual(self.copy().status_code, 404)
        self.assertEqual(self.client.post('/api/shared/unknown/copy/').status_code, 404)
        self.assertFalse(Deck.objects.filter(owner=self.bob).exists())

    def test_only_post_is_allowed(self):
        self.client.force_authenticate(self.bob)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_copied_deck_shows_up_in_my_list(self):
        self.client.force_authenticate(self.bob)
        self.copy()
        listed = self.client.get('/api/decks/').json()['results']
        self.assertEqual([(d['title'], d['card_count']) for d in listed], [('Biology', 2)])
