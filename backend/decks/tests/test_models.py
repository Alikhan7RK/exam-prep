from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase

from decks.models import Card, Deck


class DeckModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')

    def test_str_returns_title(self):
        deck = Deck.objects.create(owner=self.user, title='Biology')
        self.assertEqual(str(deck), 'Biology')

    def test_created_at_is_set(self):
        deck = Deck.objects.create(owner=self.user, title='Biology')
        self.assertIsNotNone(deck.created_at)

    def test_newest_decks_come_first(self):
        first = Deck.objects.create(owner=self.user, title='First')
        second = Deck.objects.create(owner=self.user, title='Second')
        Deck.objects.filter(pk=first.pk).update(
            created_at=second.created_at - timedelta(minutes=1)
        )
        self.assertEqual(list(Deck.objects.all()), [second, first])


class CardModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')
        self.deck = Deck.objects.create(owner=self.user, title='Biology')

    def test_card_belongs_to_deck(self):
        card = Card.objects.create(deck=self.deck, question='Q', answer='A')
        self.assertEqual(list(self.deck.cards.all()), [card])

    def test_str_truncates_question(self):
        card = Card(deck=self.deck, question='x' * 80, answer='A')
        self.assertEqual(str(card), 'x' * 50)

    def test_deleting_deck_deletes_cards(self):
        Card.objects.create(deck=self.deck, question='Q', answer='A')
        self.deck.delete()
        self.assertEqual(Card.objects.count(), 0)
