"""Study streaks: consecutive days with at least one review answer."""
from datetime import timedelta

from django.utils import timezone

from .models import StudySession

ONE_DAY = timedelta(days=1)


def study_streaks(user, today=None):
    """Return ``(current, longest)`` streaks in days.

    The current streak counts back from today; if the user has not studied yet
    today it counts back from yesterday, so the streak survives until the day ends.
    """
    today = today or timezone.localdate()
    days = sorted(
        set(
            StudySession.objects.filter(user=user, cards_reviewed__gt=0, date__lte=today)
            .values_list('date', flat=True)
        )
    )
    longest = run = 0
    previous = None
    for day in days:
        run = run + 1 if previous is not None and day - previous == ONE_DAY else 1
        longest = max(longest, run)
        previous = day

    studied = set(days)
    start = today if today in studied else today - ONE_DAY
    current = 0
    while start - timedelta(days=current) in studied:
        current += 1
    return current, longest


def reviewed_on(user, day=None):
    """Number of review answers the user gave on ``day`` (today by default)."""
    day = day or timezone.localdate()
    session = StudySession.objects.filter(user=user, date=day).first()
    return session.cards_reviewed if session else 0


def weekly_summary(user, today=None):
    """Review answers in the last 7 days (today included) and in the 7 days before."""
    today = today or timezone.localdate()
    this_start = today - timedelta(days=6)
    last_start = this_start - timedelta(days=7)
    totals = {'this_week': [0, 0], 'last_week': [0, 0]}
    for session in StudySession.objects.filter(
        user=user, date__gte=last_start, date__lte=today
    ):
        week = totals['this_week' if session.date >= this_start else 'last_week']
        week[0] += session.cards_reviewed
        week[1] += session.correct
    (reviewed, correct), (last_reviewed, last_correct) = totals.values()
    return {
        'start': this_start.isoformat(),
        'reviewed': reviewed,
        'correct': correct,
        'last_week_reviewed': last_reviewed,
        'last_week_correct': last_correct,
        'change': reviewed - last_reviewed,
    }


ACTIVITY_DAYS = 30


def recent_activity(user, days=ACTIVITY_DAYS, today=None):
    """One entry per day for the last ``days`` days (oldest first), including days off."""
    today = today or timezone.localdate()
    start = today - timedelta(days=days - 1)
    sessions = {
        s.date: s
        for s in StudySession.objects.filter(user=user, date__gte=start, date__lte=today)
    }
    activity = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        session = sessions.get(day)
        activity.append({
            'date': day.isoformat(),
            'reviewed': session.cards_reviewed if session else 0,
            'correct': session.correct if session else 0,
        })
    return activity
