"""Leitner-box spaced repetition.

A correct answer moves a card up one box (up to box 5); a wrong answer sends
it back to box 1. The box decides how many days until the next review.
Cards the user has never reviewed are due straight away.
"""
from datetime import timedelta

from django.db.models import Count, Exists, F, OuterRef, Q
from django.utils import timezone

from . import sm2
from .models import Card, CardProgress, DeckStudyDay, StarredCard, StudySession

REVIEW_INTERVAL_DAYS = {1: 1, 2: 2, 3: 4, 4: 7, 5: 14}


def next_box(box, correct):
    if not correct:
        return CardProgress.MIN_BOX
    return min(box + 1, CardProgress.MAX_BOX)


def record_answer(user, card, correct, today=None, *, grade=None, use_sm2=False):
    """Update (or start) the user's progress on ``card`` and return it.

    The Leitner box and the SM-2 state both move; ``use_sm2`` picks which one decides the
    next review. ``grade`` (0–5) is the SM-2 grade; without one a right answer counts as
    4 and a wrong one as 1.
    """
    today = today or timezone.localdate()
    if grade is None:
        grade = sm2.RIGHT_GRADE if correct else sm2.WRONG_GRADE
    progress, created = CardProgress.objects.get_or_create(
        user=user, card=card, defaults={'next_review': today}
    )
    progress.last_correct = correct
    progress.last_answered_on = today
    progress.box_before = None if created else progress.box
    progress.next_review_before = None if created else progress.next_review
    progress.ease_factor_before = progress.ease_factor
    progress.interval_before = progress.interval
    progress.repetitions_before = progress.repetitions
    # A brand-new card counts as sitting in box 1 before this first answer.
    progress.box = next_box(progress.box, correct)
    state = sm2.review(
        sm2.Sm2State(progress.ease_factor, progress.interval, progress.repetitions), grade
    )
    progress.ease_factor, progress.interval, progress.repetitions = (
        state.ease_factor,
        state.interval,
        state.repetitions,
    )
    days = state.interval if use_sm2 else REVIEW_INTERVAL_DAYS[progress.box]
    progress.next_review = today + timedelta(days=days)
    if correct:
        progress.correct_count += 1
    else:
        progress.wrong_count += 1
    progress.save()
    record_study(user, correct, today, deck_id=card.deck_id)
    return progress


def undo_answer(user, card):
    """Take back the user's last answer on ``card``.

    Returns the restored progress, None when the answer was the card's first (it is new
    again), or raises CardProgress.DoesNotExist when there is no answer to take back.
    """
    progress = CardProgress.objects.get(user=user, card=card, last_correct__isnull=False)
    take_back = {
        'cards_reviewed': F('cards_reviewed') - 1,
        'correct': F('correct') - (1 if progress.last_correct else 0),
    }
    StudySession.objects.filter(
        user=user, date=progress.last_answered_on, cards_reviewed__gt=0
    ).update(**take_back)
    DeckStudyDay.objects.filter(
        user=user, deck_id=card.deck_id, date=progress.last_answered_on, cards_reviewed__gt=0
    ).update(**take_back)
    if progress.box_before is None:
        progress.delete()
        return None
    if progress.last_correct:
        progress.correct_count = max(progress.correct_count - 1, 0)
    else:
        progress.wrong_count = max(progress.wrong_count - 1, 0)
    progress.box = progress.box_before
    progress.next_review = progress.next_review_before
    if progress.ease_factor_before is not None:
        progress.ease_factor = progress.ease_factor_before
        progress.interval = progress.interval_before
        progress.repetitions = progress.repetitions_before
    progress.last_correct = progress.last_answered_on = None
    progress.box_before = progress.next_review_before = None
    progress.ease_factor_before = progress.interval_before = progress.repetitions_before = None
    progress.save()
    return progress


def record_study(user, correct, today=None, deck_id=None):
    """Count one review answer in the user's study session for ``today``, and in the
    deck's own count for the day when ``deck_id`` is given."""
    today = today or timezone.localdate()
    # F() expressions keep the counts right when answers arrive at the same time.
    add = {
        'cards_reviewed': F('cards_reviewed') + 1,
        'correct': F('correct') + (1 if correct else 0),
    }
    session, _ = StudySession.objects.get_or_create(user=user, date=today)
    StudySession.objects.filter(pk=session.pk).update(**add)
    if deck_id is not None:
        day, _ = DeckStudyDay.objects.get_or_create(user=user, deck_id=deck_id, date=today)
        DeckStudyDay.objects.filter(pk=day.pk).update(**add)


def due_cards(user, deck=None, today=None):
    """Cards the user should review today (in ``deck``, or in all their decks)."""
    today = today or timezone.localdate()
    cards = Card.objects.filter(deck__owner=user)
    if deck is not None:
        cards = cards.filter(deck=deck)
    not_due = CardProgress.objects.filter(
        user=user, next_review__gt=today
    ).values('card_id')
    return cards.exclude(pk__in=not_due).order_by('id')


def with_starred(cards, user):
    """Annotate ``is_starred``: whether ``user`` starred each card (in the same query)."""
    stars = StarredCard.objects.filter(user=user, card=OuterRef('pk'))
    return cards.annotate(is_starred=Exists(stars))


def with_card_counts(decks, user, today=None):
    """Annotate ``card_count`` and ``due_count`` (cards due on ``today``) on each deck.

    Both counts come from one LEFT JOIN on cards in the same query as the decks.
    Django leaves out ``Meta.ordering`` in a GROUP BY query, so the order is set again.
    """
    today = today or timezone.localdate()
    not_due = CardProgress.objects.filter(user=user, next_review__gt=today).values('card_id')
    return decks.annotate(
        card_count=Count('cards', distinct=True),
        due_count=Count('cards', filter=~Q(cards__in=not_due), distinct=True),
    ).order_by(*decks.model._meta.ordering)


def progress_by_card(user, cards):
    """Map card id -> CardProgress for the given cards (missing = never reviewed)."""
    return {
        p.card_id: p
        for p in CardProgress.objects.filter(user=user, card__in=cards)
    }
