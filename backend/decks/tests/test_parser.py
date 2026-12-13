from django.test import SimpleTestCase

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
