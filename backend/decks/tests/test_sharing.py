"""Deck sharing: is_public and the random share_slug."""
import re

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from decks.models import Card, Deck, new_share_slug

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
