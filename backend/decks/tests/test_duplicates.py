
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from rest_framework import status
from rest_framework.test import APITestCase

from decks.duplicates import question_key, without_duplicates
from decks.models import Card, Deck
from decks.tests.apkg import BASIC, apkg

User = get_user_model()


class WithoutDuplicatesTests(SimpleTestCase):
    def test_same_question_ignoring_case_and_spacing(self):
        self.assertEqual(question_key('  What is   DNA? '), question_key('what is dna?'))
        self.assertNotEqual(question_key('What is DNA?'), question_key('What is RNA?'))

    def test_first_card_wins(self):
        pairs = [('Cell', 'first'), ('Atom', 'x'), ('cell ', 'second')]
        self.assertEqual(without_duplicates(pairs), ([('Cell', 'first'), ('Atom', 'x')], 1))

    def test_questions_already_there(self):
        kept, left_out = without_duplicates([('Cell', 'a'), ('Atom', 'b')], ['CELL'])
        self.assertEqual((kept, left_out), ([('Atom', 'b')], 1))


class DuplicateImportTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Biology')
        Card.objects.create(deck=self.deck, question='Cell', answer='Unit of life')

    def test_generate_skips_questions_already_in_the_deck(self):
        response = self.client.post(
            f'/api/decks/{self.deck.pk}/generate/',
            {'notes': 'cell - again\nAtom - smallest unit\nAtom - twice'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        body = response.json()
        self.assertEqual((body['created'], body['duplicates'], body['skipped']), (1, 2, 0))
        self.assertEqual(
            list(self.deck.cards.values_list('question', flat=True)), ['Cell', 'Atom']
        )

    def test_quizlet_import_skips_repeated_terms(self):
        response = self.client.post(
            '/api/decks/import/quizlet/',
            {'title': 'Q', 'text': 'Cell\tone\nCELL\ttwo\nAtom\tthree'},
            format='json',
        )
        body = response.json()
        self.assertEqual((body['imported'], body['duplicates']), (2, 1))
        self.assertEqual(
            list(Card.objects.filter(deck_id=body['id']).values_list('answer', flat=True)),
            ['one', 'three'],
        )

    def test_anki_import_skips_repeated_fronts(self):
        data = apkg([(BASIC, ['Cell', 'one']), (BASIC, ['Cell', 'two']), (BASIC, ['Atom', 'x'])])
        response = self.client.post(
            '/api/decks/import/anki/',
            {'file': SimpleUploadedFile('Deck.apkg', data)},
            format='multipart',
        )
        body = response.json()
        self.assertEqual((body['imported'], body['duplicates']), (2, 1))
