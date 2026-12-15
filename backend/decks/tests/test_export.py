import csv
import io

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, Deck

User = get_user_model()


class ExportTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(
            owner=self.user, title='Organic Chemistry 1', description='Week 1'
        )
        Card.objects.create(deck=self.deck, question='Benzene', answer='C6H6, ring, "aromatic"')
        Card.objects.create(deck=self.deck, question='Line 1\nLine 2', answer='Multi, line')
        Card.objects.create(deck=self.deck, question='=1+1', answer='-negative')
        self.url = f'/api/decks/{self.deck.pk}/export/'

    def test_json_export(self):
        response = self.client.get(self.url, {'format': 'json'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'application/json')
        self.assertEqual(
            response['Content-Disposition'], 'attachment; filename="organic-chemistry-1.json"'
        )
        body = response.json()
        self.assertEqual(body['format'], 'exam-prep-deck')
        self.assertEqual(body['version'], 1)
        self.assertEqual(body['title'], 'Organic Chemistry 1')
        self.assertEqual(body['description'], 'Week 1')
        self.assertIn('exported_at', body)
        self.assertEqual(
            body['cards'],
            [
                {'question': 'Benzene', 'answer': 'C6H6, ring, "aromatic"'},
                {'question': 'Line 1\nLine 2', 'answer': 'Multi, line'},
                {'question': '=1+1', 'answer': '-negative'},
            ],
        )

    def test_json_is_the_default(self):
        response = self.client.get(self.url)
        self.assertEqual(response['Content-Type'], 'application/json')

    def test_csv_export(self):
        response = self.client.get(self.url, {'format': 'csv'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertEqual(
            response['Content-Disposition'], 'attachment; filename="organic-chemistry-1.csv"'
        )
        rows = list(csv.reader(io.StringIO(response.content.decode('utf-8'))))
        self.assertEqual(
            rows,
            [
                ['question', 'answer'],
                ['Benzene', 'C6H6, ring, "aromatic"'],
                ['Line 1\nLine 2', 'Multi, line'],
                # Formula-like cells are prefixed so spreadsheets don't run them.
                ["'=1+1", "'-negative"],
            ],
        )

    def test_unknown_format_is_rejected(self):
        response = self.client.get(self.url, {'format': 'xml'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_empty_deck_exports(self):
        deck = Deck.objects.create(owner=self.user, title='!!!')
        response = self.client.get(f'/api/decks/{deck.pk}/export/', {'format': 'csv'})
        self.assertEqual(response.content.decode(), 'question,answer\n')
        self.assertIn('filename="deck.csv"', response['Content-Disposition'])

    def test_cannot_export_other_users_deck(self):
        self.client.force_authenticate(User.objects.create_user('bob'))
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_404_NOT_FOUND)

    def test_export_requires_authentication(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_401_UNAUTHORIZED)
