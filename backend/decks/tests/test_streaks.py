from datetime import date, timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from decks.models import Card, Deck, StudySession
from decks.streaks import recent_activity, reviewed_on, study_streaks

User = get_user_model()
TODAY = date(2026, 12, 17)


def days_ago(n):
    return TODAY - timedelta(days=n)


class StreakTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')

    def study(self, *days, reviewed=3):
        for n in days:
            StudySession.objects.create(
                user=self.user, date=days_ago(n), cards_reviewed=reviewed, correct=1
            )

    def streaks(self):
        return study_streaks(self.user, today=TODAY)

    def test_no_study_means_no_streak(self):
        self.assertEqual(self.streaks(), (0, 0))

    def test_consecutive_days_up_to_today(self):
        self.study(0, 1, 2)
        self.assertEqual(self.streaks(), (3, 3))

    def test_streak_survives_until_today_ends(self):
        self.study(1, 2)
        self.assertEqual(self.streaks(), (2, 2))

    def test_a_missed_day_breaks_the_current_streak(self):
        self.study(2, 3, 4, 5)
        self.assertEqual(self.streaks(), (0, 4))

    def test_longest_streak_is_kept_after_a_gap(self):
        self.study(0, 1, 5, 6, 7, 8)
        self.assertEqual(self.streaks(), (2, 4))

    def test_days_without_reviews_do_not_count(self):
        self.study(0, 2)
        self.study(1, reviewed=0)
        self.assertEqual(self.streaks(), (1, 1))

    def test_future_sessions_are_ignored(self):
        self.study(0)
        StudySession.objects.create(user=self.user, date=TODAY + timedelta(days=1),
                                    cards_reviewed=1)
        self.assertEqual(self.streaks(), (1, 1))

    def test_other_users_do_not_count(self):
        bob = User.objects.create_user('bob')
        StudySession.objects.create(user=bob, date=TODAY, cards_reviewed=5)
        self.assertEqual(self.streaks(), (0, 0))
        self.assertEqual(reviewed_on(self.user, TODAY), 0)

    def test_activity_covers_the_last_30_days_including_days_off(self):
        self.study(0, reviewed=7)
        self.study(29, reviewed=2)
        self.study(30, reviewed=9)  # 31 days ago: too old
        activity = recent_activity(self.user, today=TODAY)
        self.assertEqual(len(activity), 30)
        self.assertEqual(activity[0], {'date': days_ago(29).isoformat(), 'reviewed': 2,
                                       'correct': 1})
        self.assertEqual(activity[-1]['date'], TODAY.isoformat())
        self.assertEqual(activity[-1]['reviewed'], 7)
        self.assertEqual(sum(day['reviewed'] for day in activity), 9)

    def test_reviewed_today(self):
        self.study(0, reviewed=7)
        self.study(1, reviewed=2)
        self.assertEqual(reviewed_on(self.user, TODAY), 7)


@mock.patch('django.utils.timezone.localdate', return_value=TODAY)
class StatsStreakApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        self.client.force_authenticate(self.user)
        deck = Deck.objects.create(owner=self.user, title='Deck')
        self.cards = [Card.objects.create(deck=deck, question=str(i), answer='a') for i in range(2)]

    def test_answering_updates_streak_and_reviewed_today(self, _today):
        StudySession.objects.create(user=self.user, date=days_ago(1), cards_reviewed=4)
        for card in self.cards:
            self.client.post(f'/api/cards/{card.pk}/answer/', {'correct': True}, format='json')
        stats = self.client.get('/api/stats/').json()
        self.assertEqual(
            (stats['current_streak'], stats['longest_streak'], stats['reviewed_today']), (2, 2, 2)
        )
