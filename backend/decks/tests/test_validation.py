import json

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, Deck

Q_MAX, A_MAX = Card.MAX_QUESTION_LENGTH, Card.MAX_ANSWER_LENGTH


class CardValidationTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Deck')

    def post_card(self, question, answer):
        return self.client.post(
            '/api/cards/',
            {'deck': self.deck.pk, 'question': question, 'answer': answer},
            format='json',
        )

    def test_cards_at_the_limits_are_accepted(self):
        response = self.post_card('q' * Q_MAX, 'a' * A_MAX)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_too_long_question_or_answer_is_rejected(self):
        for question, answer, field in [('q' * (Q_MAX + 1), 'a', 'question'),
                                        ('q', 'a' * (A_MAX + 1), 'answer')]:
            response = self.post_card(question, answer)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn(field, response.json())
        self.assertEqual(Card.objects.count(), 0)

    def test_empty_or_whitespace_values_are_rejected(self):
        for question, answer in [('', 'a'), ('q', ''), ('   ', 'a'), ('q', '\n\t ')]:
            response = self.post_card(question, answer)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Card.objects.count(), 0)

    def test_missing_values_are_rejected(self):
        response = self.client.post('/api/cards/', {'deck': self.deck.pk}, format='json')
        self.assertEqual(set(response.json()), {'question', 'answer'})

    def test_update_respects_limits(self):
        card = Card.objects.create(deck=self.deck, question='Q', answer='A')
        response = self.client.patch(
            f'/api/cards/{card.pk}/', {'question': 'q' * (Q_MAX + 1)}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        card.refresh_from_db()
        self.assertEqual(card.question, 'Q')


class DeckValidationTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(self.user)

    def test_blank_or_too_long_title_is_rejected(self):
        for title in ['', '   ', 'x' * 201]:
            response = self.client.post('/api/decks/', {'title': title}, format='json')
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn('title', response.json())

    def test_title_is_trimmed(self):
        response = self.client.post('/api/decks/', {'title': '  Physics  '}, format='json')
        self.assertEqual(response.json()['title'], 'Physics')

    def test_too_long_description_is_rejected(self):
        response = self.client.post(
            '/api/decks/', {'title': 'T', 'description': 'd' * 1001}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('description', response.json())


class GeneratedAndImportedCardLimitTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Deck')

    def test_generate_skips_too_long_cards(self):
        notes = f"Short - fine\nLong - {'x' * (A_MAX + 1)}"
        response = self.client.post(
            f'/api/decks/{self.deck.pk}/generate/', {'notes': notes}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual((response.json()['created'], response.json()['skipped']), (1, 1))

    def test_generate_with_only_too_long_cards_is_rejected(self):
        notes = f"Long - {'x' * (A_MAX + 1)}"
        response = self.client.post(
            f'/api/decks/{self.deck.pk}/generate/', {'notes': notes}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('too long', response.json()['notes'][0])

    def test_import_rejects_too_long_cards(self):
        data = {'title': 'T', 'cards': [{'question': 'q' * (Q_MAX + 1), 'answer': 'a'}]}
        upload = SimpleUploadedFile('deck.json', json.dumps(data).encode(), 'application/json')
        response = self.client.post('/api/decks/import/', {'file': upload}, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('too long', response.json()['file'][0])
        self.assertEqual(Deck.objects.count(), 1)
