"""GET /api/auth/export/: all of a user's data as JSON."""
from datetime import date

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from decks.models import Card, CardProgress, Deck, StarredCard, StudySession, Tag

User = get_user_model()


class ExportTests(APITestCase):
    url = '/api/auth/export/'

    def setUp(self):
        self.user = User.objects.create_user('alice', email='a@example.com', password='x' * 12)
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Biology', description='Cells')
        self.deck.tags.add(Tag.objects.create(owner=self.user, name='bio'))
        self.cell = Card.objects.create(deck=self.deck, question='Cell', answer='unit', hint='h')
        self.dna = Card.objects.create(deck=self.deck, question='DNA', answer='code')
        CardProgress.objects.create(
            user=self.user, card=self.cell, box=3, next_review=date(2026, 12, 24),
            correct_count=2, wrong_count=1,
        )
        StarredCard.objects.create(user=self.user, card=self.dna)
        StudySession.objects.create(
            user=self.user, date=date(2026, 12, 20), cards_reviewed=5, correct=4
        )

    def test_needs_a_login(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code, 401)

    def test_downloads_as_a_json_attachment(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment; filename="exam-prep-alice-', response['Content-Disposition'])
        self.assertTrue(response['Content-Disposition'].endswith('.json"'))

    def test_contains_account_settings_decks_cards_progress_and_history(self):
        body = self.client.get(self.url).json()
        self.assertEqual(body['version'], 1)
        self.assertEqual(body['account']['username'], 'alice')
        self.assertEqual(body['account']['email'], 'a@example.com')
        self.assertEqual(
            body['settings'],
            {'daily_goal': 20, 'timezone': '', 'language': '', 'algorithm': 'leitner'},
        )
        [deck] = body['decks']
        self.assertEqual((deck['title'], deck['description'], deck['tags']),
                         ('Biology', 'Cells', ['bio']))
        self.assertEqual(deck['share_slug'], self.deck.share_slug)
        cell, dna = deck['cards']
        self.assertEqual(
            cell,
            {
                'question': 'Cell', 'answer': 'unit', 'hint': 'h', 'starred': False,
                'progress': {
                    'box': 3, 'next_review': '2026-12-24', 'correct_count': 2, 'wrong_count': 1,
                },
            },
        )
        self.assertEqual((dna['starred'], dna['progress']), (True, None))
        self.assertEqual(
            body['study_sessions'],
            [{'date': '2026-12-20', 'cards_reviewed': 5, 'correct': 4, 'seconds': 0}],
        )

    def test_has_no_password_or_other_users_data(self):
        bob = User.objects.create_user('bob')
        other = Deck.objects.create(owner=bob, title='Secret')
        Card.objects.create(deck=other, question='q', answer='a')
        StudySession.objects.create(user=bob, cards_reviewed=1)
        response = self.client.get(self.url)
        text = response.content.decode()
        self.assertNotIn('Secret', text)
        self.assertNotIn('password', text)
        self.assertNotIn(self.user.password, text)
        self.assertEqual(len(response.json()['study_sessions']), 1)

    def test_a_new_user_gets_an_empty_export(self):
        self.client.force_authenticate(User.objects.create_user('carol'))
        body = self.client.get(self.url).json()
        self.assertEqual((body['decks'], body['study_sessions']), ([], []))

    def test_only_get_is_allowed(self):
        self.assertEqual(self.client.post(self.url).status_code, 405)
