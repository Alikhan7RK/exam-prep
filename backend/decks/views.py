from datetime import timedelta

from django.db import transaction
from django.db.models import Count, F, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext as _
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Profile
from accounts.throttling import AuthRateThrottle

from .deck_stats import hardest_cards
from .duplicates import without_duplicates
from .leitner import (
    due_cards,
    progress_by_card,
    record_answer,
    undo_answer,
    with_card_counts,
    with_starred,
)
from .models import Card, CardProgress, Deck, StarredCard, StudySession, new_share_slug
from .pagination import DeckPagination
from .parser import parse_notes, read_notes_file
from .quiz import build_quiz
from .schema import (
    answer_schema,
    cards_schema,
    deck_list_schema,
    duplicate_schema,
    export_schema,
    generate_schema,
    import_schema,
    quiz_schema,
    regenerate_share_schema,
    review_schema,
    shared_copy_schema,
    shared_deck_schema,
    star_schema,
    stats_schema,
    study_time_schema,
    undo_schema,
)
from .serializers import (
    AnswerSerializer,
    BulkDeleteSerializer,
    CardProgressSerializer,
    CardSerializer,
    DeckSerializer,
    ReviewCardSerializer,
    SharedDeckSerializer,
    StarSerializer,
    StudyTimeSerializer,
    set_deck_tags,
)
from .streaks import recent_activity, reviewed_on, study_streaks, weekly_summary
from .transfer import (
    MAX_TITLE_LENGTH,
    deck_from_dict,
    deck_to_csv,
    deck_to_dict,
    export_filename,
    read_import_file,
)

DEFAULT_QUIZ_SIZE = 10
MAX_QUIZ_SIZE = 50


@deck_list_schema
class DeckViewSet(viewsets.ModelViewSet):
    serializer_class = DeckSerializer
    pagination_class = DeckPagination

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):  # OpenAPI schema generation
            return Deck.objects.none()
        user = self.request.user
        decks = with_card_counts(
            Deck.objects.filter(owner=user).select_related('owner').prefetch_related('tags'),
            user,
            today=Profile.for_user(user).today(),  # due today in the user's own time zone
        )
        if self.action != 'list':
            return decks
        tag = self.request.query_params.get('tag', '').strip().lower()
        if tag:
            decks = decks.filter(tags__name=tag)
        return search_decks(decks, self.request.query_params.get('search', ''))

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @cards_schema
    @action(detail=True, methods=['get'])
    def cards(self, request, pk=None):
        deck = self.get_object()
        serializer = CardSerializer(with_starred(deck.cards.all(), request.user), many=True)
        return Response(serializer.data)

    @generate_schema
    @action(detail=True, methods=['post'])
    def generate(self, request, pk=None):
        """Create cards in this deck from pasted notes or an uploaded .txt/.md/.pdf file."""
        deck = self.get_object()
        upload = request.FILES.get('file')
        if upload is not None:
            try:
                notes = read_notes_file(upload)
            except ValueError as exc:
                return Response({'file': [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)
        else:
            notes = request.data.get('notes', '')
        if not isinstance(notes, str) or not notes.strip():
            return Response(
                {'notes': [
                    _('Paste some notes or upload a .txt, .md or .pdf file to generate cards from.')
                ]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        found = parse_notes(notes)
        # Skip pairs that would break the card length limits.
        pairs = [
            (q, a) for q, a in found
            if len(q) <= Card.MAX_QUESTION_LENGTH and len(a) <= Card.MAX_ANSWER_LENGTH
        ]
        if not pairs and found:
            return Response(
                {'notes': [
                    _(
                        'All cards found were too long (question max %(question)d, '
                        'answer max %(answer)d characters).'
                    ) % {'question': Card.MAX_QUESTION_LENGTH, 'answer': Card.MAX_ANSWER_LENGTH}
                ]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not pairs:
            return Response(
                {'notes': [
                    _(
                        'No cards found. Use lines like "Term - definition", '
                        '"Term: definition", "Q: ..." followed by "A: ..." or '
                        '"The {{hidden word}} in a sentence".'
                    )
                ]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Questions already in the deck, or earlier in these notes, are not added twice.
        pairs, duplicates = without_duplicates(pairs, deck.cards.values_list('question', flat=True))
        with transaction.atomic():
            cards = Card.objects.bulk_create(
                Card(deck=deck, question=q, answer=a) for q, a in pairs
            )
        return Response(
            {
                'created': len(cards),
                'skipped': len(found) - len(pairs) - duplicates,
                'duplicates': duplicates,
                'cards': CardSerializer(cards, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @quiz_schema
    @action(detail=True, methods=['get'])
    def quiz(self, request, pk=None):
        """Return ?n= random cards as multiple-choice questions."""
        deck = self.get_object()
        try:
            n = int(request.query_params.get('n', DEFAULT_QUIZ_SIZE))
        except ValueError:
            return Response(
                {'n': [_('Must be a whole number.')]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        n = max(1, min(n, MAX_QUIZ_SIZE))

        cards = deck.cards.all()
        if cards.count() < 2:
            return Response(
                {'detail': _('A quiz needs at least 2 cards in the deck.')},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({'deck': deck.pk, 'questions': build_quiz(cards, n)})

    @duplicate_schema
    @action(detail=True, methods=['post'])
    def duplicate(self, request, pk=None):
        """Copy this deck with its tags and cards, but without review progress."""
        original = self.get_object()
        suffix = ' (copy)'
        title = original.title[: MAX_TITLE_LENGTH - len(suffix)] + suffix
        with transaction.atomic():
            copy = Deck.objects.create(
                owner=request.user,
                title=title,
                description=original.description,
                language=original.language,
            )
            copy.tags.set(original.tags.all())
            Card.objects.bulk_create(card.copy_to(copy) for card in original.cards.all())
        return Response(self.get_serializer(copy).data, status=status.HTTP_201_CREATED)

    @regenerate_share_schema
    @action(detail=True, methods=['post'], url_path='share/regenerate')
    def regenerate_share(self, request, pk=None):
        """Give the deck a new share link; the old link stops working at once."""
        deck = self.get_object()
        deck.share_slug = new_share_slug()
        deck.save(update_fields=['share_slug'])
        return Response(self.get_serializer(deck).data)

    @extend_schema(
        request=BulkDeleteSerializer,
        responses={200: OpenApiResponse(description='{"deleted": <number of cards>}')},
    )
    @action(detail=True, methods=['post'], url_path='cards/bulk-delete')
    def bulk_delete_cards(self, request, pk=None):
        """Delete several cards of this deck at once: {"ids": [card ids]}.

        Ids of cards in other decks are ignored, so nothing outside this deck is touched.
        """
        deck = self.get_object()
        serializer = BulkDeleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        deleted = deck.cards.filter(pk__in=serializer.validated_data['ids']).delete()[1]
        return Response({'deleted': deleted.get('decks.Card', 0)})

    @import_schema
    @action(detail=False, methods=['post'], url_path='import')
    def import_deck(self, request):
        """Create a deck from an exported .json/.csv file or a JSON body.

        Multipart: ``file`` (required) and optional ``title`` to rename the deck.
        JSON body: the same object that ``export/?format=json`` returns.
        """
        upload = request.FILES.get('file')
        try:
            if upload is not None:
                title, description, cards = read_import_file(upload)
            elif 'cards' in request.data:
                title, description, cards = deck_from_dict(dict(request.data))
            else:
                raise ValueError(_('Upload a .json or .csv file to import.'))
        except ValueError as exc:
            return Response({'file': [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)

        title = (request.data.get('title') if upload is not None else None) or title
        title = (title or '').strip()[:MAX_TITLE_LENGTH] or 'Imported deck'
        with transaction.atomic():
            deck = Deck.objects.create(owner=request.user, title=title, description=description)
            Card.objects.bulk_create(Card(deck=deck, question=q, answer=a) for q, a in cards)
        data = DeckSerializer(deck, context={'request': request}).data
        return Response({**data, 'imported': len(cards)}, status=status.HTTP_201_CREATED)

    @export_schema
    @action(detail=True, methods=['get'])
    def export(self, request, pk=None):
        """Download the deck as ?format=json (default) or ?format=csv."""
        deck = self.get_object()
        fmt = request.query_params.get('format', 'json').lower()
        if fmt == 'json':
            response = JsonResponse(deck_to_dict(deck), json_dumps_params={'indent': 2})
        elif fmt == 'csv':
            response = HttpResponse(deck_to_csv(deck), content_type='text/csv; charset=utf-8')
        else:
            return Response(
                {'format': [_('Use "json" or "csv".')]}, status=status.HTTP_400_BAD_REQUEST
            )
        filename = export_filename(deck, fmt)
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    @review_schema
    @action(detail=True, methods=['get'])
    def review(self, request, pk=None):
        """Cards in this deck due for Leitner review today; ?starred=true for starred only,
        ?hardest=true for the 10 most-missed cards, due or not, hardest first."""
        deck = self.get_object()
        if request.query_params.get('hardest', '').lower() in ('1', 'true'):
            order = [progress.card_id for progress in hardest_cards(request.user, deck)]
            by_id = with_starred(Card.objects.filter(pk__in=order), request.user).in_bulk()
            cards = [by_id[pk] for pk in order]
        else:
            today = Profile.for_user(request.user).today()
            cards = with_starred(due_cards(request.user, deck, today=today), request.user)
            if request.query_params.get('starred', '').lower() in ('1', 'true'):
                cards = cards.filter(is_starred=True)
            cards = list(cards)
        serializer = ReviewCardSerializer(
            cards, many=True, context={'progress': progress_by_card(request.user, cards)}
        )
        return Response({'deck': deck.pk, 'due_count': len(cards), 'cards': serializer.data})


class CardViewSet(viewsets.ModelViewSet):
    serializer_class = CardSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):  # OpenAPI schema generation
            return Card.objects.none()
        cards = Card.objects.filter(deck__owner=self.request.user).select_related('deck')
        return with_starred(cards, self.request.user)

    @answer_schema
    @action(detail=True, methods=['post'])
    def answer(self, request, pk=None):
        """Record a review answer: {"correct": true|false} or {"grade": 0-5}."""
        card = self.get_object()
        serializer = AnswerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = Profile.for_user(request.user)
        progress = record_answer(
            request.user,
            card,
            serializer.validated_data['correct'],
            today=profile.today(),
            grade=serializer.validated_data.get('grade'),
            use_sm2=profile.algorithm == Profile.SM2,
        )
        return Response(CardProgressSerializer(progress).data)


    @undo_schema
    @action(detail=True, methods=['post'])
    def undo(self, request, pk=None):
        """Take back the last review answer on this card."""
        card = self.get_object()
        try:
            progress = undo_answer(request.user, card)
        except CardProgress.DoesNotExist:
            return Response(
                {'detail': _('There is no answer on this card to undo.')},
                status=status.HTTP_409_CONFLICT,
            )
        if progress is None:  # it was the card's first answer: the card is new again
            return Response({'card': card.pk, 'box': None, 'next_review': None})
        return Response(CardProgressSerializer(progress).data)

    @star_schema
    @action(detail=True, methods=['post'])
    def star(self, request, pk=None):
        """Star or unstar a card: {"starred": true|false}, or an empty body to toggle."""
        card = self.get_object()
        serializer = StarSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        starred = serializer.validated_data.get('starred', not card.is_starred)
        if starred:
            StarredCard.objects.get_or_create(user=request.user, card=card)
        else:
            StarredCard.objects.filter(user=request.user, card=card).delete()
        return Response({'card': card.pk, 'starred': starred})


def shared_deck(slug):
    """The public deck with this share slug, or 404 (also when the deck is private)."""
    decks = Deck.objects.select_related('owner').prefetch_related('tags', 'cards')
    return get_object_or_404(decks, share_slug=slug, is_public=True)


class SharedDeckView(APIView):
    """A deck someone shared, for anyone with the link (no login)."""

    authentication_classes = []  # an expired token must not turn a public page into a 401
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]
    throttle_scope = 'shared'

    @shared_deck_schema
    def get(self, request, slug):
        return Response(SharedDeckSerializer(shared_deck(slug)).data)


class SharedDeckCopyView(APIView):
    """Copy a shared deck, with its tags and cards, into the logged-in user's decks."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [AuthRateThrottle]
    throttle_scope = 'shared'

    @shared_copy_schema
    def post(self, request, slug):
        original = shared_deck(slug)
        with transaction.atomic():
            copy = Deck.objects.create(
                owner=request.user,
                title=original.title,
                description=original.description,
                language=original.language,
            )
            # Tags belong to a user, so the copy gets the same names as the copier's own tags.
            set_deck_tags(copy, [tag.name for tag in original.tags.all()])
            Card.objects.bulk_create(card.copy_to(copy) for card in original.cards.all())
        data = DeckSerializer(copy, context={'request': request}).data
        return Response(data, status=status.HTTP_201_CREATED)


MAX_SEARCH_TERMS = 10


def search_decks(decks, query):
    """Decks where every word of ``query`` appears in the title, description or a tag."""
    for term in query.split()[:MAX_SEARCH_TERMS]:
        tagged = Deck.tags.through.objects.filter(tag__name__icontains=term).values('deck_id')
        decks = decks.filter(
            Q(title__icontains=term) | Q(description__icontains=term) | Q(pk__in=tagged)
        )
    return decks


def minutes_on(user, day):
    """Whole minutes the user spent reviewing on ``day``."""
    session = StudySession.objects.filter(user=user, date=day).first()
    return session.seconds // 60 if session else 0


class StudyTimeView(APIView):
    """Add time spent reviewing to today's study session: {"seconds": n}."""

    @study_time_schema
    def post(self, request):
        serializer = StudyTimeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        today = Profile.for_user(request.user).today()
        session, _ = StudySession.objects.get_or_create(user=request.user, date=today)
        # F() keeps the total right when two tabs report at the same time.
        StudySession.objects.filter(pk=session.pk).update(
            seconds=F('seconds') + serializer.validated_data['seconds']
        )
        session.refresh_from_db(fields=['seconds'])
        return Response({
            'date': today.isoformat(),
            'seconds': session.seconds,
            'minutes': session.seconds // 60,
        })


class StatsView(APIView):
    """Totals for the current user's dashboard."""

    @stats_schema
    def get(self, request):
        user = request.user
        profile = Profile.for_user(user)
        today = profile.today()  # study days follow the user's own time zone
        cards = Card.objects.filter(deck__owner=user)
        boxes = {str(box): 0 for box in range(CardProgress.MIN_BOX, CardProgress.MAX_BOX + 1)}
        per_box = (
            CardProgress.objects.filter(user=user, card__in=cards)
            .values('box')
            .annotate(count=Count('id'))
        )
        for row in per_box:
            boxes[str(row['box'])] = row['count']
        total_cards = cards.count()
        current_streak, longest_streak = study_streaks(user, today=today)
        answers = Q(cards__progress__user=user)
        decks = Deck.objects.filter(owner=user).annotate(
            correct=Sum('cards__progress__correct_count', filter=answers, default=0),
            wrong=Sum('cards__progress__wrong_count', filter=answers, default=0),
        ).order_by('-created_at', '-id')
        return Response({
            'total_decks': Deck.objects.filter(owner=user).count(),
            'total_cards': total_cards,
            'due_today': due_cards(user, today=today).count(),
            **due_soon(user, today),
            'new_cards': total_cards - sum(boxes.values()),
            'cards_per_box': boxes,
            'current_streak': current_streak,
            'longest_streak': longest_streak,
            'reviewed_today': reviewed_on(user, today),
            'minutes_today': minutes_on(user, today),
            'daily_goal': profile.daily_goal,
            'activity': recent_activity(user, today=today),
            'week': weekly_summary(user, today=today),
            'decks': [
                {
                    'deck': deck.pk,
                    'title': deck.title,
                    'correct': deck.correct,
                    'wrong': deck.wrong,
                    'accuracy': accuracy(deck.correct, deck.wrong),
                }
                for deck in decks
            ],
        })


def due_soon(user, today):
    """Cards that come due tomorrow, and in the 7 days after today (tomorrow included).

    Cards already due today are not counted again; new cards are always due today.
    """
    upcoming = CardProgress.objects.filter(
        user=user, card__deck__owner=user, next_review__gt=today,
        next_review__lte=today + timedelta(days=7),
    )
    return {
        'due_tomorrow': upcoming.filter(next_review=today + timedelta(days=1)).count(),
        'due_this_week': upcoming.count(),
    }


def accuracy(correct, wrong):
    """Share of correct answers rounded to 3 places, or None when nothing was answered."""
    total = correct + wrong
    return round(correct / total, 3) if total else None
