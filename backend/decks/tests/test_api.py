from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, Deck


class AuthenticatedTestCase(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user('alice')
        self.client.force_authenticate(self.user)


class DeckApiTests(AuthenticatedTestCase):
    def test_create_and_list_decks(self):
        response = self.client.post('/api/decks/', {'title': 'Physics'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        response = self.client.get('/api/decks/')
        self.assertEqual(response.json()['count'], 1)
        self.assertEqual(response.json()['results'][0]['title'], 'Physics')
        self.assertEqual(response.json()['results'][0]['card_count'], 0)

    def test_deck_cards_endpoint(self):
        deck = Deck.objects.create(owner=self.user, title='Physics')
        other = Deck.objects.create(owner=self.user, title='Other')
        Card.objects.create(deck=deck, question='F', answer='ma')
        Card.objects.create(deck=other, question='x', answer='y')
        response = self.client.get(f'/api/decks/{deck.pk}/cards/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([c['question'] for c in response.json()], ['F'])

    def test_generate_creates_cards(self):
        deck = Deck.objects.create(owner=self.user, title='Physics')
        notes = 'Force - mass times acceleration\nQ: Unit of force?\nA: Newton'
        response = self.client.post(
            f'/api/decks/{deck.pk}/generate/', {'notes': notes}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.json()['created'], 2)
        self.assertEqual(deck.cards.count(), 2)

    def test_generate_rejects_empty_or_unparseable_notes(self):
        deck = Deck.objects.create(owner=self.user, title='Physics')
        for notes in ['', 'no structure here']:
            response = self.client.post(
                f'/api/decks/{deck.pk}/generate/', {'notes': notes}, format='json'
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(deck.cards.count(), 0)


class QuizApiTests(AuthenticatedTestCase):
    def setUp(self):
        super().setUp()
        self.deck = Deck.objects.create(owner=self.user, title='Capitals')
        for country, capital in [
            ('France', 'Paris'), ('Germany', 'Berlin'), ('Italy', 'Rome'),
            ('Spain', 'Madrid'), ('Japan', 'Tokyo'), ('Kazakhstan', 'Astana'),
        ]:
            Card.objects.create(deck=self.deck, question=country, answer=capital)
        self.url = f'/api/decks/{self.deck.pk}/quiz/'

    def test_quiz_returns_requested_number_of_questions(self):
        response = self.client.get(self.url, {'n': 3})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.json()['questions']), 3)

    def test_default_size_is_capped_by_deck_size(self):
        response = self.client.get(self.url)
        self.assertEqual(len(response.json()['questions']), 6)

    def test_questions_are_unique_cards(self):
        questions = self.client.get(self.url).json()['questions']
        self.assertEqual(len({q['card_id'] for q in questions}), 6)

    def test_options_contain_answer_and_other_cards_answers(self):
        all_answers = set(self.deck.cards.values_list('answer', flat=True))
        for question in self.client.get(self.url).json()['questions']:
            options = question['options']
            self.assertEqual(len(options), 4)
            self.assertEqual(len(set(options)), 4)
            self.assertIn(question['answer'], options)
            self.assertTrue(set(options) <= all_answers)
            card = Card.objects.get(pk=question['card_id'])
            self.assertEqual(card.answer, question['answer'])

    def test_small_deck_has_fewer_options(self):
        deck = Deck.objects.create(owner=self.user, title='Tiny')
        Card.objects.create(deck=deck, question='1+1', answer='2')
        Card.objects.create(deck=deck, question='2+2', answer='4')
        questions = self.client.get(f'/api/decks/{deck.pk}/quiz/').json()['questions']
        self.assertEqual(len(questions), 2)
        for question in questions:
            self.assertEqual(sorted(question['options']), ['2', '4'])

    def test_quiz_needs_at_least_two_cards(self):
        deck = Deck.objects.create(owner=self.user, title='Empty')
        response = self.client.get(f'/api/decks/{deck.pk}/quiz/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_n_is_rejected(self):
        response = self.client.get(self.url, {'n': 'ten'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_n_is_clamped_to_at_least_one(self):
        response = self.client.get(self.url, {'n': 0})
        self.assertEqual(len(response.json()['questions']), 1)

    def test_unknown_deck_returns_404(self):
        response = self.client.get('/api/decks/9999/quiz/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
