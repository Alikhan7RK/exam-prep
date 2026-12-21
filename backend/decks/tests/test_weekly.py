from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from decks.models import StudySession
from decks.streaks import weekly_summary

User = get_user_model()


class WeeklySummaryTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.today = timezone.localdate()

    def studied(self, days_ago, reviewed, correct, user=None):
        StudySession.objects.create(
            user=user or self.user,
            date=self.today - timedelta(days=days_ago),
            cards_reviewed=reviewed,
            correct=correct,
        )

    def test_nothing_studied(self):
        self.assertEqual(
            weekly_summary(self.user, self.today),
            {
                'start': (self.today - timedelta(days=6)).isoformat(),
                'reviewed': 0,
                'correct': 0,
                'last_week_reviewed': 0,
                'last_week_correct': 0,
                'change': 0,
            },
        )

    def test_this_week_against_last_week(self):
        self.studied(0, 10, 8)
        self.studied(6, 5, 5)  # first day of this week
        self.studied(7, 30, 20)  # last day of last week
        self.studied(13, 4, 1)  # first day of last week
        self.studied(14, 99, 99)  # too old
        self.studied(0, 50, 50, user=User.objects.create_user('bob'))
        week = weekly_summary(self.user, self.today)
        self.assertEqual((week['reviewed'], week['correct']), (15, 13))
        self.assertEqual((week['last_week_reviewed'], week['last_week_correct']), (34, 21))
        self.assertEqual(week['change'], -19)

    def test_in_the_stats_api(self):
        self.studied(1, 12, 9)
        self.client.force_authenticate(self.user)
        week = self.client.get('/api/stats/').json()['week']
        self.assertEqual((week['reviewed'], week['change']), (12, 12))
