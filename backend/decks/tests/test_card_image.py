from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, Deck

User = get_user_model()
PICTURE = 'https://upload.wikimedia.org/cell.png'


class CardImageTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Biology')
        self.card = Card.objects.create(deck=self.deck, question='Cell?', answer='Yes')
        self.url = f'/api/cards/{self.card.pk}/'

    def patch(self, image_url):
        return self.client.patch(self.url, {'image_url': image_url}, format='json')

    def test_blank_by_default(self):
        self.assertEqual(self.client.get(self.url).json()['image_url'], '')

    def test_an_https_picture_can_be_set_and_removed(self):
        response = self.patch(PICTURE)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['image_url'], PICTURE)
        self.assertEqual(self.patch('').json()['image_url'], '')

    def test_only_https_addresses(self):
        for value in ('http://example.com/a.png', 'ftp://example.com/a.png',
                      'javascript:alert(1)', 'not a url', 'https://'):
            with self.subTest(value=value):
                response = self.patch(value)
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn('image_url', response.json())
        self.card.refresh_from_db()
        self.assertEqual(self.card.image_url, '')

    def test_at_most_500_characters(self):
        response = self.patch('https://example.com/' + 'a' * 500)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_shown_in_review_quiz_share_and_copies(self):
        Card.objects.filter(pk=self.card.pk).update(image_url=PICTURE)
        Card.objects.create(deck=self.deck, question='Other', answer='No')
        review = self.client.get(f'/api/decks/{self.deck.pk}/review/').json()
        self.assertEqual(review['cards'][0]['image_url'], PICTURE)
        quiz = self.client.get(f'/api/decks/{self.deck.pk}/quiz/').json()
        pictures = {q['question']: q['image_url'] for q in quiz['questions']}
        self.assertEqual(pictures, {'Cell?': PICTURE, 'Other': ''})
        self.deck.is_public = True
        self.deck.save()
        shared = self.client.get(f'/api/shared/{self.deck.share_slug}/').json()
        self.assertEqual(shared['cards'][0]['image_url'], PICTURE)
        copy = self.client.post(f'/api/decks/{self.deck.pk}/duplicate/').json()
        self.assertEqual(Card.objects.filter(deck_id=copy['id']).first().image_url, PICTURE)
