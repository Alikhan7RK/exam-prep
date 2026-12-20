from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from rest_framework.test import APITestCase

from decks.models import Deck
from decks.parser import parse_notes


class ParseNotesTests(SimpleTestCase):
    def test_dash_format(self):
        self.assertEqual(
            parse_notes('Osmosis - movement of water across a membrane'),
            [('Osmosis', 'movement of water across a membrane')],
        )

    def test_unicode_dashes(self):
        self.assertEqual(
            parse_notes('Atom – smallest unit\nIon — charged atom'),
            [('Atom', 'smallest unit'), ('Ion', 'charged atom')],
        )

    def test_colon_format(self):
        self.assertEqual(
            parse_notes('Mitochondria: powerhouse of the cell'),
            [('Mitochondria', 'powerhouse of the cell')],
        )

    def test_question_answer_format(self):
        notes = 'Q: What is 2 + 2?\nA: 4\nquestion: Capital of France?\nanswer: Paris'
        self.assertEqual(
            parse_notes(notes),
            [('What is 2 + 2?', '4'), ('Capital of France?', 'Paris')],
        )

    def test_question_and_answer_may_be_separated_by_blank_lines(self):
        self.assertEqual(parse_notes('Q: Why?\n\nA: Because'), [('Why?', 'Because')])

    def test_answer_without_question_is_ignored(self):
        self.assertEqual(parse_notes('A: orphan answer'), [])

    def test_strips_list_markers(self):
        notes = '- Cell: unit of life\n* DNA - genetic code\n• RNA: messenger\n1. ATP - energy'
        self.assertEqual(
            parse_notes(notes),
            [
                ('Cell', 'unit of life'),
                ('DNA', 'genetic code'),
                ('RNA', 'messenger'),
                ('ATP', 'energy'),
            ],
        )

    def test_first_separator_wins(self):
        self.assertEqual(
            parse_notes('Ratio: 1:2 - half'),
            [('Ratio', '1:2 - half')],
        )
        self.assertEqual(
            parse_notes('Time - shown as 10:30'),
            [('Time', 'shown as 10:30')],
        )

    def test_hyphenated_words_are_not_split(self):
        self.assertEqual(
            parse_notes('well-known fact: water is wet'),
            [('well-known fact', 'water is wet')],
        )

    def test_urls_are_not_split(self):
        self.assertEqual(parse_notes('see https://example.com'), [])

    def test_ignores_blank_and_unstructured_lines(self):
        notes = '\n   \nJust a sentence without structure\nTerm - def\n'
        self.assertEqual(parse_notes(notes), [('Term', 'def')])

    def test_requires_both_sides(self):
        self.assertEqual(parse_notes('Term:\n: definition\nTerm - '), [])

    def test_empty_input(self):
        self.assertEqual(parse_notes(''), [])
        self.assertEqual(parse_notes(None), [])


class FillInTheBlankTests(SimpleTestCase):
    def test_hidden_word_becomes_the_answer(self):
        self.assertEqual(
            parse_notes('The {{mitochondria}} is the powerhouse of the cell'),
            [('The ____ is the powerhouse of the cell', 'mitochondria')],
        )

    def test_hidden_phrase_and_spaces_inside_the_braces(self):
        self.assertEqual(
            parse_notes('Water boils at {{ 100 degrees Celsius }} at sea level.'),
            [('Water boils at ____ at sea level.', '100 degrees Celsius')],
        )

    def test_several_blanks_give_one_card_with_the_answers_in_order(self):
        self.assertEqual(
            parse_notes('{{Paris}} is the capital of {{France}}'),
            [('____ is the capital of ____', 'Paris, France')],
        )

    def test_blank_wins_over_dash_and_colon(self):
        self.assertEqual(
            parse_notes(
                'Osmosis - movement of {{water}} across a membrane\nNote: {{ATP}} is energy'
            ),
            [
                ('Osmosis - movement of ____ across a membrane', 'water'),
                ('Note: ____ is energy', 'ATP'),
            ],
        )

    def test_list_markers_and_bold_are_stripped_first(self):
        self.assertEqual(
            parse_notes('- The **{{nucleus}}** holds the DNA\n2. {{Ribosomes}} make proteins'),
            [('The ____ holds the DNA', 'nucleus'), ('____ make proteins', 'Ribosomes')],
        )

    def test_mixes_with_the_other_formats(self):
        notes = 'Cell - unit of life\nThe {{heart}} pumps blood\nQ: Unit of force?\nA: Newton'
        self.assertEqual(
            parse_notes(notes),
            [
                ('Cell', 'unit of life'),
                ('The ____ pumps blood', 'heart'),
                ('Unit of force?', 'Newton'),
            ],
        )

    def test_empty_or_whole_line_blanks_are_not_cards(self):
        self.assertEqual(parse_notes('The {{ }} is empty'), [])
        self.assertEqual(parse_notes('{{everything}}'), [])

    def test_single_braces_are_ordinary_text(self):
        self.assertEqual(parse_notes('Set {1, 2} has two items'), [])
        self.assertEqual(parse_notes('Set - {1, 2}'), [('Set', '{1, 2}')])


class FillInTheBlankGenerateTests(APITestCase):
    def test_generate_creates_a_fill_in_the_blank_card(self):
        user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(user)
        deck = Deck.objects.create(owner=user, title='Biology')
        response = self.client.post(
            f'/api/decks/{deck.pk}/generate/',
            {'notes': 'The {{mitochondria}} is the powerhouse of the cell'},
            format='json',
        )
        self.assertEqual(response.status_code, 201)
        card = deck.cards.get()
        self.assertEqual(
            (card.question, card.answer),
            ('The ____ is the powerhouse of the cell', 'mitochondria'),
        )
