"""Everything stored about one user, as plain JSON-ready data (GET /api/auth/export/)."""
from django.utils import timezone

from decks.models import CardProgress, StarredCard, StudySession

from .models import Profile

EXPORT_VERSION = 1


def user_export(user):
    profile = Profile.for_user(user)
    progress = {
        p.card_id: p for p in CardProgress.objects.filter(user=user)
    }
    starred = set(StarredCard.objects.filter(user=user).values_list('card_id', flat=True))
    decks = user.decks.prefetch_related('tags', 'cards').order_by('created_at', 'id')
    return {
        'version': EXPORT_VERSION,
        'exported_at': timezone.now().isoformat(),
        'account': {
            'username': user.username,
            'email': user.email,
            'date_joined': user.date_joined.isoformat(),
        },
        'settings': {
            'daily_goal': profile.daily_goal,
            'timezone': profile.timezone,
            'language': profile.language,
            'algorithm': profile.algorithm,
        },
        'decks': [
            {
                'title': deck.title,
                'description': deck.description,
                'language': deck.language,
                'tags': sorted(tag.name for tag in deck.tags.all()),
                'created_at': deck.created_at.isoformat(),
                'is_public': deck.is_public,
                'show_owner': deck.show_owner,
                'share_slug': deck.share_slug,
                'cards': [_card(card, progress.get(card.pk), card.pk in starred)
                          for card in deck.cards.all()],
            }
            for deck in decks
        ],
        'study_sessions': [
            {
                'date': s.date.isoformat(),
                'cards_reviewed': s.cards_reviewed,
                'correct': s.correct,
                'seconds': s.seconds,
            }
            for s in StudySession.objects.filter(user=user).order_by('date')
        ],
    }


def _card(card, progress, starred):
    return {
        'question': card.question,
        'answer': card.answer,
        'hint': card.hint,
        'starred': starred,
        'progress': None if progress is None else {
            'box': progress.box,
            'next_review': progress.next_review.isoformat(),
            'correct_count': progress.correct_count,
            'wrong_count': progress.wrong_count,
        },
    }
