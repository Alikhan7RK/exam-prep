"""API messages follow the Accept-Language header the app sends (English, Russian, Kazakh)."""
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from decks.models import Card, Deck

User = get_user_model()


class TranslatedMessageTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice', password='old-secret-123')
        self.client.force_authenticate(self.user)
        self.deck = Deck.objects.create(owner=self.user, title='Tiny')
        Card.objects.create(deck=self.deck, question='q', answer='a')

    def quiz_error(self, language):
        response = self.client.get(
            f'/api/decks/{self.deck.pk}/quiz/', HTTP_ACCEPT_LANGUAGE=language
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        return response

    def test_english_by_default(self):
        response = self.client.get(f'/api/decks/{self.deck.pk}/quiz/')
        self.assertEqual(response.json()['detail'], 'A quiz needs at least 2 cards in the deck.')

    def test_russian(self):
        response = self.quiz_error('ru')
        self.assertEqual(response.json()['detail'], 'Для теста в колоде нужно хотя бы 2 карточки.')
        self.assertEqual(response['Content-Language'], 'ru')

    def test_kazakh(self):
        response = self.quiz_error('kk')
        self.assertEqual(
            response.json()['detail'], 'Тест үшін колодада кемінде 2 карточка болуы керек.'
        )
        self.assertEqual(response['Content-Language'], 'kk')

    def test_regional_variants_and_preferences(self):
        self.assertEqual(self.quiz_error('ru-RU,ru;q=0.9').json()['detail'][:5], 'Для т')
        self.assertEqual(self.quiz_error('de-DE,kk;q=0.8').json()['detail'][:4], 'Тест')

    def test_unsupported_languages_get_english(self):
        response = self.quiz_error('de')
        self.assertEqual(response.json()['detail'], 'A quiz needs at least 2 cards in the deck.')
        self.assertEqual(response['Content-Language'], 'en')

    def test_messages_with_numbers(self):
        payload = {'title': 'x', 'cards': [{'question': 'q', 'answer': ''}]}
        response = self.client.post(
            '/api/decks/import/', payload, format='json', HTTP_ACCEPT_LANGUAGE='ru'
        )
        self.assertEqual(response.json()['file'], ['У карточки 1 пустой вопрос или ответ.'])
        response = self.client.post(
            '/api/decks/import/', payload, format='json', HTTP_ACCEPT_LANGUAGE='kk'
        )
        self.assertEqual(response.json()['file'], ['1-карточканың сұрағы не жауабы бос.'])

    def test_long_messages_are_translated_once(self):
        """Long messages span several lines in the .po files; each must come back whole."""
        notes = {'notes': 'Term - ' + 'x' * 2001}
        url = f'/api/decks/{self.deck.pk}/generate/'
        russian = self.client.post(url, notes, format='json', HTTP_ACCEPT_LANGUAGE='ru')
        self.assertEqual(
            russian.json()['notes'],
            [
                'Все найденные карточки слишком длинные '
                '(вопрос — до 500, ответ — до 2000 символов).'
            ],
        )
        kazakh = self.client.post(url, notes, format='json', HTTP_ACCEPT_LANGUAGE='kk')
        self.assertEqual(
            kazakh.json()['notes'],
            [
                'Табылған карточкалардың бәрі тым ұзын '
                '(сұрақ ең көбі 500, жауап ең көбі 2000 таңба).'
            ],
        )

    def test_field_errors_from_serializers(self):
        response = self.client.patch(
            f'/api/decks/{self.deck.pk}/', {'title': '  '}, format='json',
            HTTP_ACCEPT_LANGUAGE='kk',
        )
        self.assertEqual(response.json()['title'], ['Бұл өріс бос болмауы керек.'])

    def test_settings_errors(self):
        response = self.client.patch(
            '/api/auth/settings/', {'timezone': 'Mars/Base'}, format='json',
            HTTP_ACCEPT_LANGUAGE='ru',
        )
        self.assertEqual(response.json()['timezone'], ['«Mars/Base» — неизвестный часовой пояс.'])

    @override_settings(AUTH_THROTTLE_ENABLED=False)
    def test_password_errors(self):
        response = self.client.post(
            '/api/auth/password/',
            {'current_password': 'wrong', 'new_password': 'brand-new-secret-9'},
            format='json',
            HTTP_ACCEPT_LANGUAGE='ru',
        )
        self.assertEqual(response.json()['current_password'], ['Текущий пароль указан неверно.'])

    def test_built_in_messages_come_translated_too(self):
        """Django REST framework's own messages have Russian and Kazakh translations."""
        self.client.force_authenticate(None)
        english = self.client.get('/api/decks/').json()['detail']
        russian = self.client.get('/api/decks/', HTTP_ACCEPT_LANGUAGE='ru').json()['detail']
        kazakh = self.client.get('/api/decks/', HTTP_ACCEPT_LANGUAGE='kk').json()['detail']
        self.assertEqual(english, 'Authentication credentials were not provided.')
        self.assertNotEqual(russian, english)
        self.assertNotEqual(kazakh, english)
        self.assertNotEqual(russian, kazakh)
