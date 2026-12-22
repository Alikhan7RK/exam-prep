from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Profile

User = get_user_model()
PASSWORD = 'Correct-Horse-42'


class AuthTestCase(APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()  # throttle counters live in the cache


class RegisterTests(AuthTestCase):
    def test_register_creates_user_with_hashed_password(self):
        response = self.client.post(
            '/api/auth/register/',
            {'username': 'bob', 'email': 'bob@example.com', 'password': PASSWORD},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn('password', response.json())
        user = User.objects.get(username='bob')
        self.assertTrue(user.check_password(PASSWORD))

    def test_register_rejects_weak_password(self):
        response = self.client.post(
            '/api/auth/register/', {'username': 'bob', 'password': '123'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('password', response.json())
        self.assertFalse(User.objects.filter(username='bob').exists())

    def test_register_rejects_duplicate_username(self):
        User.objects.create_user('bob')
        response = self.client.post(
            '/api/auth/register/', {'username': 'bob', 'password': PASSWORD}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username', response.json())

    def register(self, **extra):
        return self.client.post(
            '/api/auth/register/', {'username': 'bob', 'password': PASSWORD, **extra}, format='json'
        )

    def test_register_saves_the_browser_time_zone(self):
        response = self.register(timezone='Asia/Qyzylorda')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn('timezone', response.json())
        user = User.objects.get(username='bob')
        self.assertEqual(Profile.for_user(user).timezone, 'Asia/Qyzylorda')

    def test_register_without_time_zone_leaves_it_unset(self):
        self.assertEqual(self.register().status_code, status.HTTP_201_CREATED)
        self.assertEqual(Profile.for_user(User.objects.get(username='bob')).timezone, '')

    def test_register_ignores_an_unknown_time_zone(self):
        response = self.register(timezone='Mars/Olympus_Mons')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Profile.for_user(User.objects.get(username='bob')).timezone, '')


class TokenTests(AuthTestCase):
    def setUp(self):
        super().setUp()
        User.objects.create_user('bob', password=PASSWORD)

    def login(self, password=PASSWORD):
        return self.client.post(
            '/api/auth/login/', {'username': 'bob', 'password': password}, format='json'
        )

    def test_login_returns_access_and_refresh_tokens(self):
        response = self.login()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.json())
        self.assertIn('refresh', response.json())

    def test_login_with_wrong_password_fails(self):
        self.assertEqual(self.login('nope').status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_returns_new_access_token(self):
        refresh = self.login().json()['refresh']
        response = self.client.post('/api/auth/refresh/', {'refresh': refresh}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.json())

    def test_access_token_authenticates_requests(self):
        access = self.login().json()['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        response = self.client.get('/api/auth/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['username'], 'bob')

    def test_invalid_token_is_rejected(self):
        self.client.credentials(HTTP_AUTHORIZATION='Bearer not-a-token')
        self.assertEqual(self.client.get('/api/auth/me/').status_code, status.HTTP_401_UNAUTHORIZED)


LOW_RATES = {
    'auth_login': '3/minute',
    'auth_register': '2/hour',
    'auth_refresh': '3/minute',
    'auth_password': '2/minute',
}


@mock.patch('rest_framework.throttling.ScopedRateThrottle.THROTTLE_RATES', LOW_RATES)
class ThrottleTests(AuthTestCase):
    def setUp(self):
        super().setUp()
        User.objects.create_user('bob', password=PASSWORD)

    def login(self):
        return self.client.post(
            '/api/auth/login/', {'username': 'bob', 'password': 'wrong'}, format='json'
        )

    def test_login_is_throttled_after_the_limit(self):
        for _ in range(3):
            self.assertEqual(self.login().status_code, status.HTTP_401_UNAUTHORIZED)
        response = self.login()
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertIn('Retry-After', response)

    def test_throttled_login_rejects_even_the_right_password(self):
        for _ in range(3):
            self.login()
        response = self.client.post(
            '/api/auth/login/', {'username': 'bob', 'password': PASSWORD}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_register_is_throttled(self):
        for i in range(2):
            response = self.client.post(
                '/api/auth/register/', {'username': f'u{i}', 'password': PASSWORD}, format='json'
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        response = self.client.post(
            '/api/auth/register/', {'username': 'u3', 'password': PASSWORD}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertFalse(User.objects.filter(username='u3').exists())

    def test_scopes_are_counted_separately(self):
        for _ in range(3):
            self.login()
        response = self.client.post('/api/auth/refresh/', {'refresh': 'x'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_other_endpoints_are_not_throttled(self):
        user = User.objects.get(username='bob')
        self.client.force_authenticate(user)
        for _ in range(10):
            self.assertEqual(self.client.get('/api/decks/').status_code, status.HTTP_200_OK)

    @override_settings(AUTH_THROTTLE_ENABLED=False)
    def test_throttling_can_be_turned_off(self):
        for _ in range(5):
            self.assertEqual(self.login().status_code, status.HTTP_401_UNAUTHORIZED)


class DailyGoalTests(APITestCase):
    url = '/api/auth/settings/'

    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)

    def test_default_goal_is_20(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.json(),
            {'daily_goal': 20, 'timezone': '', 'language': '', 'algorithm': 'leitner'},
        )

    def test_goal_can_be_changed_and_is_used_in_stats(self):
        response = self.client.patch(self.url, {'daily_goal': 35}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Profile.objects.get(user=self.user).daily_goal, 35)
        self.assertEqual(self.client.get('/api/stats/').json()['daily_goal'], 35)

    def test_goal_must_be_between_1_and_500(self):
        for goal in [0, -5, 501, 'many', None]:
            response = self.client.patch(self.url, {'daily_goal': goal}, format='json')
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, goal)
        self.assertEqual(self.client.get(self.url).json()['daily_goal'], 20)

    def test_goals_are_per_user(self):
        self.client.patch(self.url, {'daily_goal': 50}, format='json')
        bob = User.objects.create_user('bob')
        self.client.force_authenticate(bob)
        self.assertEqual(self.client.get(self.url).json()['daily_goal'], 20)

    def test_settings_require_authentication(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_401_UNAUTHORIZED)
        response = self.client.patch(self.url, {'daily_goal': 5}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class TimezoneSettingTests(APITestCase):
    url = '/api/auth/settings/'

    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)

    def test_timezone_can_be_set(self):
        response = self.client.patch(self.url, {'timezone': 'Asia/Qyzylorda'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['timezone'], 'Asia/Qyzylorda')
        self.assertEqual(Profile.objects.get(user=self.user).timezone, 'Asia/Qyzylorda')

    def test_setting_the_timezone_keeps_the_goal(self):
        self.client.patch(self.url, {'daily_goal': 7}, format='json')
        self.client.patch(self.url, {'timezone': 'Europe/Berlin'}, format='json')
        self.assertEqual(
            self.client.get(self.url).json(),
            {'daily_goal': 7, 'timezone': 'Europe/Berlin', 'language': '', 'algorithm': 'leitner'},
        )

    def test_unknown_timezones_are_rejected(self):
        for value in ['Mars/Olympus_Mons', 'not a zone', '../etc/passwd', 'x' * 65]:
            response = self.client.patch(self.url, {'timezone': value}, format='json')
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, value)
            self.assertIn('timezone', response.json())
        self.assertEqual(Profile.for_user(self.user).timezone, '')

    def test_timezone_can_be_cleared(self):
        self.client.patch(self.url, {'timezone': 'Asia/Tokyo'}, format='json')
        response = self.client.patch(self.url, {'timezone': ''}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Profile.for_user(self.user).timezone, '')


class ChangePasswordTests(AuthTestCase):
    url = '/api/auth/password/'
    NEW = 'Battery-Staple-77'

    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user('alice', password=PASSWORD)
        self.client.force_authenticate(self.user)

    def change(self, current, new):
        return self.client.post(
            self.url, {'current_password': current, 'new_password': new}, format='json'
        )

    def can_log_in(self, password):
        self.client.force_authenticate(None)
        response = self.client.post(
            '/api/auth/login/', {'username': 'alice', 'password': password}, format='json'
        )
        return response.status_code == status.HTTP_200_OK

    def test_change_password(self):
        response = self.change(PASSWORD, self.NEW)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(self.can_log_in(self.NEW))
        self.assertFalse(self.can_log_in(PASSWORD))

    def test_wrong_current_password_is_rejected(self):
        response = self.change('not-it', self.NEW)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('current_password', response.json())
        self.assertTrue(self.can_log_in(PASSWORD))

    def test_weak_or_unchanged_new_password_is_rejected(self):
        for new in ['123', 'password', 'alice', PASSWORD]:
            response = self.change(PASSWORD, new)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, new)
            self.assertIn('new_password', response.json())
        self.assertTrue(self.can_log_in(PASSWORD))

    def test_both_fields_are_required(self):
        response = self.client.post(self.url, {}, format='json')
        self.assertEqual(set(response.json()), {'current_password', 'new_password'})

    def test_requires_authentication(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.change(PASSWORD, self.NEW).status_code, 401)

    @mock.patch('rest_framework.throttling.ScopedRateThrottle.THROTTLE_RATES', LOW_RATES)
    def test_attempts_are_rate_limited(self):
        for _ in range(2):
            self.assertEqual(self.change('wrong', self.NEW).status_code, 400)
        self.assertEqual(self.change('wrong', self.NEW).status_code, 429)


class LanguageSettingTests(APITestCase):
    url = '/api/auth/settings/'

    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)

    def test_language_is_blank_until_chosen(self):
        self.assertEqual(self.client.get(self.url).json()['language'], '')

    def test_each_ui_language_can_be_saved(self):
        for code in ['ru', 'kk', 'en']:
            response = self.client.patch(self.url, {'language': code}, format='json')
            self.assertEqual(response.status_code, status.HTTP_200_OK, code)
            self.assertEqual(response.json()['language'], code)
            self.assertEqual(Profile.for_user(self.user).language, code)

    def test_unknown_languages_are_rejected(self):
        for value in ['de', 'RU', 'russian', 'k', None]:
            response = self.client.patch(self.url, {'language': value}, format='json')
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, value)
            self.assertIn('language', response.json())
        self.assertEqual(Profile.for_user(self.user).language, '')

    def test_saving_the_language_keeps_the_other_settings(self):
        self.client.patch(self.url, {'daily_goal': 9, 'timezone': 'Asia/Almaty'}, format='json')
        self.client.patch(self.url, {'language': 'kk'}, format='json')
        self.assertEqual(
            self.client.get(self.url).json(),
            {'daily_goal': 9, 'timezone': 'Asia/Almaty', 'language': 'kk', 'algorithm': 'leitner'},
        )

    def test_languages_are_per_user(self):
        self.client.patch(self.url, {'language': 'ru'}, format='json')
        self.client.force_authenticate(User.objects.create_user('bob'))
        self.assertEqual(self.client.get(self.url).json()['language'], '')
