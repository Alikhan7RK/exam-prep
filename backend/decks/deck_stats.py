"""GET /api/decks/<id>/stats/: one deck's Leitner boxes, recent accuracy and hardest cards."""
from datetime import timedelta

from django.db.models import Count, ExpressionWrapper, F, FloatField
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import permissions, serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Profile

from .models import CardProgress, Deck, DeckStudyDay

ACCURACY_DAYS = 30
HARDEST_CARDS = 10


def hardest_cards(user, deck, limit=HARDEST_CARDS):
    """The user's progress on the deck's most-missed cards, hardest first.

    Only cards answered wrong at least once count. Hardest means the largest share of
    wrong answers, then the most wrong answers, then the lowest box.
    """
    miss_rate = ExpressionWrapper(
        F('wrong_count') * 1.0 / (F('correct_count') + F('wrong_count')),
        output_field=FloatField(),
    )
    return (
        CardProgress.objects.filter(user=user, card__deck=deck, wrong_count__gt=0)
        .annotate(miss_rate=miss_rate)
        .select_related('card')
        .order_by('-miss_rate', '-wrong_count', 'box', 'card_id')[:limit]
    )


def deck_stats(user, deck, today):
    total = deck.cards.count()
    per_box = dict(
        CardProgress.objects.filter(user=user, card__deck=deck)
        .values('box')
        .annotate(n=Count('id'))
        .values_list('box', 'n')
    )
    start = today - timedelta(days=ACCURACY_DAYS - 1)
    days = {
        day.date: day
        for day in DeckStudyDay.objects.filter(
            user=user, deck=deck, date__gte=start, date__lte=today
        )
    }
    accuracy = []
    for offset in range(ACCURACY_DAYS):
        date = start + timedelta(days=offset)
        day = days.get(date)
        reviewed = day.cards_reviewed if day else 0
        correct = day.correct if day else 0
        accuracy.append({
            'date': date.isoformat(),
            'reviewed': reviewed,
            'correct': correct,
            'accuracy': round(correct / reviewed, 4) if reviewed else None,
        })
    reviewed = sum(day['reviewed'] for day in accuracy)
    correct = sum(day['correct'] for day in accuracy)
    return {
        'deck': deck.pk,
        'total_cards': total,
        'new_cards': total - sum(per_box.values()),
        'boxes': {str(box): per_box.get(box, 0) for box in range(1, 6)},
        'reviewed_30d': reviewed,
        'accuracy_30d': round(correct / reviewed, 4) if reviewed else None,
        'accuracy': accuracy,
        'hardest': [
            {
                'id': progress.card_id,
                'question': progress.card.question,
                'answer': progress.card.answer,
                'box': progress.box,
                'correct_count': progress.correct_count,
                'wrong_count': progress.wrong_count,
            }
            for progress in hardest_cards(user, deck)
        ],
    }


class AccuracyDaySerializer(serializers.Serializer):
    date = serializers.DateField()
    reviewed = serializers.IntegerField()
    correct = serializers.IntegerField()
    accuracy = serializers.FloatField(allow_null=True, help_text='correct / reviewed')


class HardCardSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    question = serializers.CharField()
    answer = serializers.CharField()
    box = serializers.IntegerField()
    correct_count = serializers.IntegerField()
    wrong_count = serializers.IntegerField()


class DeckStatsSerializer(serializers.Serializer):
    deck = serializers.IntegerField()
    total_cards = serializers.IntegerField()
    new_cards = serializers.IntegerField(help_text='Cards never reviewed, so in no box yet.')
    boxes = serializers.DictField(
        child=serializers.IntegerField(), help_text='Reviewed cards per Leitner box, "1" to "5".'
    )
    reviewed_30d = serializers.IntegerField()
    accuracy_30d = serializers.FloatField(allow_null=True)
    accuracy = AccuracyDaySerializer(many=True, help_text='The last 30 days, oldest first.')
    hardest = HardCardSerializer(many=True, help_text='Up to 10 most-missed cards.')


class DeckStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        responses={200: DeckStatsSerializer, 404: OpenApiResponse(description='No such deck.')}
    )
    def get(self, request, pk):
        deck = get_object_or_404(Deck, pk=pk, owner=request.user)
        today = Profile.for_user(request.user).today()
        return Response(deck_stats(request.user, deck, today))
