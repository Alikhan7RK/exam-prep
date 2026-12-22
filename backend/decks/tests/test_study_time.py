from datetime import timedelta

from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from accounts.models import Profile
from decks.models import StudySession

URL = '/api/stats/time/'


class StudyTimeTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        self.today = Profile.for_user(self.user).today()

    def report(self, seconds):
        return self.client.post(URL, {'seconds': seconds}, format='json')

    def test_reports_add_up_in_todays_session(self):
        response = self.report(90)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data, {'date': self.today.isoformat(), 'seconds': 90, 'minutes': 1}
        )
        self.assertEqual(self.report(45).data['seconds'], 135)
        session = StudySession.objects.get(user=self.user)
        self.assertEqual(
            (session.date, session.seconds, session.cards_reviewed), (self.today, 135, 0)
        )
        self.assertEqual(self.client.get('/api/stats/').data['minutes_today'], 2)

    def test_time_is_added_to_the_session_that_has_the_answers(self):
        StudySession.objects.create(user=self.user, date=self.today, cards_reviewed=5, correct=4)
        self.report(600)
        session = StudySession.objects.get(user=self.user)
        self.assertEqual((session.cards_reviewed, session.seconds), (5, 600))

    def test_other_days_and_users_are_not_counted(self):
        StudySession.objects.create(
            user=self.user, date=self.today - timedelta(days=1), seconds=3000
        )
        bob = User.objects.create_user('bob')
        StudySession.objects.create(user=bob, date=self.today, seconds=3000)
        self.assertEqual(self.client.get('/api/stats/').data['minutes_today'], 0)

    def test_bad_reports_are_refused(self):
        for seconds in (0, -5, 4 * 60 * 60 + 1, 'ten', None):
            self.assertEqual(self.report(seconds).status_code, 400)
        self.assertEqual(self.client.post(URL, {}, format='json').status_code, 400)
        self.assertFalse(StudySession.objects.exists())

    def test_login_is_required(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.report(60).status_code, 401)
