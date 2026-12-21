from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.imports import parse_quizlet
from decks.models import Card, Deck

User = get_user_model()
URL = '/api/decks/import/quizlet/'


class ParseQuizletTests(APITestCase):
    def test_tab_and_new_line_by_default(self):
        cards, skipped = parse_quizlet('Osmosis\tWater moving\nMitosis\tCell division\n')
        self.assertEqual(cards, [('Osmosis', 'Water moving'), ('Mitosis', 'Cell division')])
        self.assertEqual(skipped, 0)

    def test_windows_line_endings(self):
        cards, _ = parse_quizlet('a\t1\r\nb\t2\r\n')
        self.assertEqual(cards, [('a', '1'), ('b', '2')])

    def test_custom_separators(self):
        cards, _ = parse_quizlet('cat - кошка; dog - собака;', ' - ', ';')
        self.assertEqual(cards, [('cat', 'кошка'), ('dog', 'собака')])

    def test_splits_at_the_first_separator_only(self):
        cards, _ = parse_quizlet('Ratio,1,2', ',')
        self.assertEqual(cards, [('Ratio', '1,2')])

    def test_definitions_can_span_lines_with_another_row_separator(self):
        cards, _ = parse_quizlet('Term\tline one\nline two;Next\tdef', row_separator=';')
        self.assertEqual(cards, [('Term', 'line one\nline two'), ('Next', 'def')])

    def test_incomplete_and_too_long_rows_are_skipped(self):
        long = 'x' * (Card.MAX_QUESTION_LENGTH + 1)
        text = f'no separator here\n\t only answer\nonly term\t\n{long}\tdef\nok\tfine\n\n'
        cards, skipped = parse_quizlet(text)
        self.assertEqual(cards, [('ok', 'fine')])
        self.assertEqual(skipped, 4)


class QuizletImportTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)

    def post(self, **data):
        return self.client.post(URL, data, format='json')

    def test_creates_a_deck_with_the_cards(self):
        response = self.post(title='Biology', text='Osmosis\tWater moving\nCell\tUnit of life')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        body = response.json()
        self.assertEqual((body['title'], body['imported'], body['skipped']), ('Biology', 2, 0))
        deck = Deck.objects.get(pk=body['id'])
        self.assertEqual(deck.owner, self.user)
        self.assertEqual(
            list(deck.cards.order_by('id').values_list('question', 'answer')),
            [('Osmosis', 'Water moving'), ('Cell', 'Unit of life')],
        )

    def test_custom_separators_and_skipped_rows(self):
        response = self.post(
            title='Words', text='cat,кошка;dog,собака;broken;', separator=',', row_separator=';'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual((response.json()['imported'], response.json()['skipped']), (2, 1))

    def test_no_cards_found(self):
        response = self.post(title='Nothing', text='no tabs in here\nat all')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('text', response.json())
        self.assertFalse(Deck.objects.exists())

    def test_errors_in_the_users_language(self):
        response = self.client.post(
            URL, {'title': 'x', 'text': 'none'}, format='json', HTTP_ACCEPT_LANGUAGE='ru'
        )
        self.assertEqual(
            response.json()['text'], ['Карточки не найдены. Проверьте выбранные разделители.']
        )
        response = self.client.post(
            URL,
            {'title': 'x', 'text': 'a;b', 'separator': ';', 'row_separator': ';'},
            format='json',
            HTTP_ACCEPT_LANGUAGE='kk',
        )
        self.assertEqual(response.json()['separator'], ['Екі бөлгіш әртүрлі болуы керек.'])

    def test_validation(self):
        cases = [
            {'text': 'a\tb'},  # no title
            {'title': '   ', 'text': 'a\tb'},
            {'title': 'T'},  # no text
            {'title': 'T', 'text': 'a\tb', 'separator': ''},
            {'title': 'T', 'text': 'a\tb', 'separator': 'x' * 11},
            {'title': 'T', 'text': 'a;b', 'separator': ';', 'row_separator': ';'},
        ]
        for data in cases:
            response = self.client.post(URL, data, format='json')
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, data)
        self.assertFalse(Deck.objects.exists())

    def test_too_many_cards(self):
        text = '\n'.join(f'q{i}\ta' for i in range(5001))
        response = self.post(title='Huge', text=text)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Deck.objects.exists())

    def test_requires_authentication(self):
        self.client.force_authenticate(None)
        response = self.post(title='T', text='a\tb')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
