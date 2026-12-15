import json

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, Deck

User = get_user_model()
URL = '/api/decks/import/'


class ImportTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)

    def upload(self, name, content, **extra):
        if isinstance(content, str):
            content = content.encode('utf-8')
        return self.client.post(
            URL, {'file': SimpleUploadedFile(name, content), **extra}, format='multipart'
        )

    def cards_of(self, deck_id):
        return list(Card.objects.filter(deck_id=deck_id).values_list('question', 'answer'))

    def test_import_json_file(self):
        data = {
            'format': 'exam-prep-deck',
            'version': 1,
            'title': 'Physics',
            'description': 'Mechanics',
            'cards': [{'question': 'F', 'answer': 'ma'}, {'question': 'E', 'answer': 'mc^2'}],
        }
        response = self.upload('physics.json', json.dumps(data))
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.content)
        body = response.json()
        self.assertEqual((body['title'], body['description']), ('Physics', 'Mechanics'))
        self.assertEqual(body['imported'], 2)
        self.assertEqual(body['card_count'], 2)
        deck = Deck.objects.get(pk=body['id'])
        self.assertEqual(deck.owner, self.user)
        self.assertEqual(self.cards_of(deck.pk), [('F', 'ma'), ('E', 'mc^2')])

    def test_import_json_body(self):
        response = self.client.post(
            URL, {'title': 'Body', 'cards': [{'question': 'Q', 'answer': 'A'}]}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.content)
        self.assertEqual(self.cards_of(response.json()['id']), [('Q', 'A')])

    def test_import_csv_uses_filename_as_title(self):
        csv_text = 'Question,Answer\nH2O,water\n"Line 1\nLine 2","a, b"\n\n'
        response = self.upload('organic-chemistry.csv', csv_text)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.content)
        self.assertEqual(response.json()['title'], 'organic chemistry')
        self.assertEqual(
            self.cards_of(response.json()['id']),
            [('H2O', 'water'), ('Line 1\nLine 2', 'a, b')],
        )

    def test_title_field_overrides_file_title(self):
        response = self.upload('x.csv', 'question,answer\nq,a\n', title='My title')
        self.assertEqual(response.json()['title'], 'My title')

    def test_export_then_import_round_trip(self):
        source = Deck.objects.create(owner=self.user, title='Round trip', description='d')
        pairs = [('=SUM(A1)', '-5 degrees'), ('Quote "x"', 'Comma, here'), ('Multi\nline', 'ok')]
        for q, a in pairs:
            Card.objects.create(deck=source, question=q, answer=a)
        # CSV has no title column, so the title comes from the file name.
        for fmt, title in [('json', 'Round trip'), ('csv', 'round trip')]:
            exported = self.client.get(f'/api/decks/{source.pk}/export/', {'format': fmt})
            response = self.upload(f'round-trip.{fmt}', exported.content)
            self.assertEqual(response.status_code, status.HTTP_201_CREATED, fmt)
            self.assertEqual(response.json()['title'], title, fmt)
            self.assertEqual(self.cards_of(response.json()['id']), pairs, fmt)

    def test_rejects_bad_files(self):
        cases = [
            ('deck.txt', 'question,answer\nq,a'),
            ('deck.json', '{not json'),
            ('deck.json', json.dumps({'format': 'something-else', 'cards': []})),
            ('deck.json', json.dumps({'title': 'T', 'cards': 'nope'})),
            ('deck.json', json.dumps({'title': 'T', 'cards': [{'question': 'q'}]})),
            ('deck.json', json.dumps({'title': 'T', 'cards': [{'question': ' ', 'answer': 'a'}]})),
            ('deck.csv', 'front,back\nq,a\n'),
            ('deck.csv', b'question,answer\nq,\xff\n'),
        ]
        for name, content in cases:
            with self.subTest(name=name, content=content):
                response = self.upload(name, content)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn('file', response.json())
        self.assertFalse(Deck.objects.exists())

    def test_missing_file_is_rejected(self):
        response = self.client.post(URL, {}, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_import_requires_authentication(self):
        self.client.force_authenticate(None)
        response = self.upload('x.csv', 'question,answer\nq,a\n')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
