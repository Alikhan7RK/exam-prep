"""Study days follow the user's own time zone, not the server's UTC clock."""
from datetime import UTC, date, datetime
from unittest import mock

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from accounts.models import Profile
from decks.models import Card, CardProgress, Deck, StudySession

User = get_user_model()
ZONE = 'Asia/Qyzylorda'  # UTC+5

# 00:30 on 18 December in Qyzylorda is still 19:30 on 17 December in UTC.
HALF_PAST_MIDNIGHT = datetime(2026, 12, 17, 19, 30, tzinfo=UTC)
# 23:30 on 17 December in Qyzylorda, one hour before.
HALF_PAST_ELEVEN = datetime(2026, 12, 17, 18, 30, tzinfo=UTC)
LOCAL_DAY = date(2026, 12, 18)
UTC_DAY = date(2026, 12, 17)


def at(moment):
    return mock.patch('django.utils.timezone.now', return_value=moment)


class LocalStudyDayTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alice')
        Profile.objects.create(user=self.user, timezone=ZONE, daily_goal=2)
        deck = Deck.objects.create(owner=self.user, title='Deck')
        self.cards = [Card.objects.create(deck=deck, question=str(i), answer='a') for i in range(3)]
        self.client.force_authenticate(self.user)

    def answer(self, card, correct=True):
        response = self.client.post(
            f'/api/cards/{card.pk}/answer/', {'correct': correct}, format='json'
        )
        self.assertEqual(response.status_code, 200)
        return response.json()

    def stats(self):
        return self.client.get('/api/stats/').json()

    def test_profile_today_uses_the_time_zone(self):
        with at(HALF_PAST_MIDNIGHT):
            self.assertEqual(Profile.for_user(self.user).today(), LOCAL_DAY)
            self.assertEqual(Profile(timezone='').today(), UTC_DAY)

    def test_review_at_half_past_midnight_counts_for_the_new_local_day(self):
        with at(HALF_PAST_MIDNIGHT):
            self.answer(self.cards[0])
        session = StudySession.objects.get(user=self.user)
        self.assertEqual((session.date, session.cards_reviewed), (LOCAL_DAY, 1))

    def test_review_at_half_past_midnight_without_a_time_zone_uses_utc(self):
        Profile.objects.filter(user=self.user).update(timezone='')
        with at(HALF_PAST_MIDNIGHT):
            self.answer(self.cards[0])
        self.assertEqual(StudySession.objects.get(user=self.user).date, UTC_DAY)

    def test_goal_progress_starts_again_at_local_midnight(self):
        with at(HALF_PAST_ELEVEN):
            self.answer(self.cards[0])
            self.answer(self.cards[1])
            self.assertEqual(self.stats()['reviewed_today'], 2)
        with at(HALF_PAST_MIDNIGHT):
            stats = self.stats()
        self.assertEqual((stats['reviewed_today'], stats['daily_goal']), (0, 2))

    def test_reviews_either_side_of_local_midnight_make_a_two_day_streak(self):
        with at(HALF_PAST_ELEVEN):
            self.answer(self.cards[0])
        with at(HALF_PAST_MIDNIGHT):
            self.answer(self.cards[1])
            stats = self.stats()
        self.assertEqual((stats['current_streak'], stats['longest_streak']), (2, 2))
        self.assertEqual(stats['reviewed_today'], 1)
        self.assertEqual(
            sorted(StudySession.objects.values_list('date', flat=True)),
            [date(2026, 12, 17), LOCAL_DAY],
        )

    def test_heatmap_ends_on_the_local_day(self):
        with at(HALF_PAST_MIDNIGHT):
            self.answer(self.cards[0])
            self.answer(self.cards[1], correct=False)
            activity = self.stats()['activity']
        self.assertEqual(len(activity), 30)
        self.assertEqual(activity[-1], {'date': '2026-12-18', 'reviewed': 2, 'correct': 1})
        self.assertEqual(activity[-2]['date'], '2026-12-17')

    def test_next_review_is_scheduled_from_the_local_day(self):
        with at(HALF_PAST_MIDNIGHT):
            progress = self.answer(self.cards[0])  # box 2: due again in two days
            due = self.client.get(f'/api/decks/{self.cards[0].deck_id}/review/').json()
        self.assertEqual(progress['next_review'], '2026-12-20')
        self.assertEqual(CardProgress.objects.get().next_review, date(2026, 12, 20))
        self.assertEqual(due['due_count'], 2)

    def test_users_in_different_zones_get_their_own_day(self):
        bob = User.objects.create_user('bob')
        Profile.objects.create(user=bob, timezone='America/New_York')
        bob_card = Card.objects.create(
            deck=Deck.objects.create(owner=bob, title='B'), question='q', answer='a'
        )
        with at(HALF_PAST_MIDNIGHT):
            self.answer(self.cards[0])
            self.client.force_authenticate(bob)
            self.answer(bob_card)
        self.assertEqual(StudySession.objects.get(user=self.user).date, LOCAL_DAY)
        self.assertEqual(StudySession.objects.get(user=bob).date, date(2026, 12, 17))
