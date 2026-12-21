"""Importing cards made in other flashcard apps."""
import os

from django.db import transaction
from django.utils.translation import gettext as _
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import permissions, serializers, status
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .anki import read_apkg
from .duplicates import without_duplicates
from .models import Card, Deck
from .serializers import DeckSerializer
from .transfer import MAX_IMPORT_CARDS, MAX_TITLE_LENGTH

MAX_QUIZLET_TEXT = 1024 * 1024  # characters
MAX_SEPARATOR_LENGTH = 10


def parse_quizlet(text, separator='\t', row_separator='\n'):
    """Split a Quizlet export into (question, answer) pairs.

    Quizlet exports one card per row, with the term and the definition joined by
    `separator` (Tab by default) and rows joined by `row_separator` (a new line by
    default). A row is split at the first separator, so a definition may contain it.
    Returns (cards, skipped): rows without both sides, or too long for a card, are skipped.
    """
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    if row_separator in ('\r\n', '\r'):
        row_separator = '\n'
    cards, skipped = [], 0
    for row in text.split(row_separator):
        if not row.strip():
            continue
        question, found, answer = row.partition(separator)
        question, answer = question.strip(), answer.strip()
        if (
            not found
            or not question
            or not answer
            or len(question) > Card.MAX_QUESTION_LENGTH
            or len(answer) > Card.MAX_ANSWER_LENGTH
        ):
            skipped += 1
            continue
        cards.append((question, answer))
    return cards, skipped


class QuizletImportSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=MAX_TITLE_LENGTH)
    text = serializers.CharField(
        max_length=MAX_QUIZLET_TEXT,
        trim_whitespace=False,
        help_text='The text Quizlet\'s "Export" gives: one card per row.',
    )
    separator = serializers.CharField(
        default='\t',
        trim_whitespace=False,
        max_length=MAX_SEPARATOR_LENGTH,
        help_text='Between term and definition: a Tab (default), a comma or any other text.',
    )
    row_separator = serializers.CharField(
        default='\n',
        trim_whitespace=False,
        max_length=MAX_SEPARATOR_LENGTH,
        help_text='Between cards: a new line (default), a semicolon or any other text.',
    )

    def validate_title(self, title):
        if not title.strip():
            raise serializers.ValidationError(_('This field may not be blank.'))
        return title.strip()

    def validate(self, attrs):
        if attrs['separator'] == attrs['row_separator']:
            raise serializers.ValidationError(
                {'separator': [_('The two separators must be different.')]}
            )
        return attrs


class ImportResultSerializer(DeckSerializer):
    imported = serializers.IntegerField(help_text='Cards created.')
    skipped = serializers.IntegerField(help_text='Rows left out: incomplete or too long.')
    duplicates = serializers.IntegerField(
        help_text='Cards left out because an earlier card has the same question.'
    )

    class Meta(DeckSerializer.Meta):
        fields = [*DeckSerializer.Meta.fields, 'imported', 'skipped', 'duplicates']


class QuizletImportView(APIView):
    """POST /api/decks/import/quizlet/: a new deck from text exported by Quizlet."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=QuizletImportSerializer,
        responses={
            201: ImportResultSerializer,
            400: OpenApiResponse(description='Invalid input, or no cards in the text.'),
        },
    )
    def post(self, request):
        params = QuizletImportSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        data = params.validated_data
        cards, skipped = parse_quizlet(data['text'], data['separator'], data['row_separator'])
        cards, duplicates = without_duplicates(cards)
        if not cards:
            return Response(
                {'text': [_('No cards found. Check the separators you chose.')]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(cards) > MAX_IMPORT_CARDS:
            return Response(
                {'text': [_('Too many cards (max %(max)d).') % {'max': MAX_IMPORT_CARDS}]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            deck = Deck.objects.create(owner=request.user, title=data['title'])
            Card.objects.bulk_create(Card(deck=deck, question=q, answer=a) for q, a in cards)
        body = DeckSerializer(deck, context={'request': request}).data
        return Response(
            {**body, 'imported': len(cards), 'skipped': skipped, 'duplicates': duplicates},
            status=status.HTTP_201_CREATED,
        )


class AnkiImportSerializer(serializers.Serializer):
    file = serializers.FileField(help_text='An Anki deck package (.apkg).')
    title = serializers.CharField(
        max_length=MAX_TITLE_LENGTH, required=False, help_text='Defaults to the file name.'
    )


class AnkiImportView(APIView):
    """POST /api/decks/import/anki/: a new deck from the basic notes of an Anki .apkg."""

    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser]

    @extend_schema(
        request={'multipart/form-data': AnkiImportSerializer},
        responses={
            201: ImportResultSerializer,
            400: OpenApiResponse(description='Not a readable .apkg, or no basic notes in it.'),
        },
    )
    def post(self, request):
        params = AnkiImportSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        upload = params.validated_data['file']
        if not (upload.name or '').lower().endswith('.apkg'):
            return Response(
                {'file': [_('Choose an Anki deck package (.apkg).')]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            cards, skipped = read_apkg(upload)
        except ValueError as exc:
            return Response({'file': [str(exc)]}, status=status.HTTP_400_BAD_REQUEST)
        cards, duplicates = without_duplicates(cards)
        if not cards:
            return Response(
                {'file': [_('No basic cards with a front and a back were found in this deck.')]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(cards) > MAX_IMPORT_CARDS:
            return Response(
                {'file': [_('Too many cards (max %(max)d).') % {'max': MAX_IMPORT_CARDS}]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        title = params.validated_data.get('title', '').strip()
        title = title or os.path.splitext(os.path.basename(upload.name))[0].strip() or 'Anki deck'
        with transaction.atomic():
            deck = Deck.objects.create(owner=request.user, title=title[:MAX_TITLE_LENGTH])
            Card.objects.bulk_create(Card(deck=deck, question=q, answer=a) for q, a in cards)
        body = DeckSerializer(deck, context={'request': request}).data
        return Response(
            {**body, 'imported': len(cards), 'skipped': skipped, 'duplicates': duplicates},
            status=status.HTTP_201_CREATED,
        )
