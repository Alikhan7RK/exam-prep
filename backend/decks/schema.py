"""OpenAPI descriptions for the custom deck/card endpoints (drf-spectacular).

These serializers only document request and response shapes; the views
build their responses directly.
"""
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import serializers

from .serializers import (
    CardProgressSerializer,
    CardSerializer,
    DeckSerializer,
    ReviewCardSerializer,
    SharedDeckSerializer,
    StarSerializer,
)


class GenerateRequestSerializer(serializers.Serializer):
    notes = serializers.CharField(required=False, help_text='Pasted notes, one card per line.')
    file = serializers.FileField(
        required=False, help_text='A .txt, .md or .pdf file instead of notes.'
    )


class GenerateResponseSerializer(serializers.Serializer):
    created = serializers.IntegerField()
    skipped = serializers.IntegerField(help_text='Cards found but left out for being too long.')
    duplicates = serializers.IntegerField(
        help_text='Cards left out because the deck (or an earlier note) has the same question.'
    )
    cards = CardSerializer(many=True)


class QuizQuestionSerializer(serializers.Serializer):
    card_id = serializers.IntegerField()
    question = serializers.CharField()
    image_url = serializers.CharField(help_text="The card's picture, or blank.")
    options = serializers.ListField(child=serializers.CharField())
    answer = serializers.CharField()


class QuizResponseSerializer(serializers.Serializer):
    deck = serializers.IntegerField()
    questions = QuizQuestionSerializer(many=True)


class StarResponseSerializer(serializers.Serializer):
    card = serializers.IntegerField()
    starred = serializers.BooleanField()


class ReviewResponseSerializer(serializers.Serializer):
    deck = serializers.IntegerField()
    due_count = serializers.IntegerField()
    cards = ReviewCardSerializer(many=True)


class ImportRequestSerializer(serializers.Serializer):
    file = serializers.FileField(help_text='A .json or .csv file from the export endpoint.')
    title = serializers.CharField(required=False, help_text='Optional new title for the deck.')


class ImportResponseSerializer(DeckSerializer):
    imported = serializers.IntegerField()

    class Meta(DeckSerializer.Meta):
        fields = [*DeckSerializer.Meta.fields, 'imported']


class DeckAccuracySerializer(serializers.Serializer):
    deck = serializers.IntegerField()
    title = serializers.CharField()
    correct = serializers.IntegerField()
    wrong = serializers.IntegerField()
    accuracy = serializers.FloatField(
        allow_null=True, help_text='Share of correct answers (0-1), or null before any answer.'
    )


class ActivityDaySerializer(serializers.Serializer):
    date = serializers.DateField()
    reviewed = serializers.IntegerField()
    correct = serializers.IntegerField()


class WeekSummarySerializer(serializers.Serializer):
    start = serializers.DateField(help_text='First day of this week: 6 days before today.')
    reviewed = serializers.IntegerField(help_text='Review answers in the last 7 days.')
    correct = serializers.IntegerField()
    last_week_reviewed = serializers.IntegerField(help_text='Review answers in the 7 days before.')
    last_week_correct = serializers.IntegerField()
    change = serializers.IntegerField(help_text='reviewed - last_week_reviewed')


class StatsResponseSerializer(serializers.Serializer):
    total_decks = serializers.IntegerField()
    total_cards = serializers.IntegerField()
    due_today = serializers.IntegerField()
    due_tomorrow = serializers.IntegerField(
        help_text='Cards not due today whose next review is tomorrow.'
    )
    due_this_week = serializers.IntegerField(
        help_text='Cards not due today whose next review is in the next 7 days.'
    )
    new_cards = serializers.IntegerField(help_text='Cards that were never reviewed.')
    cards_per_box = serializers.DictField(
        child=serializers.IntegerField(), help_text='Reviewed cards per Leitner box, keyed "1"-"5".'
    )
    current_streak = serializers.IntegerField(
        help_text='Days in a row with at least one review, up to today (or yesterday).'
    )
    longest_streak = serializers.IntegerField(help_text='Longest run of study days ever.')
    reviewed_today = serializers.IntegerField(help_text='Review answers given today.')
    minutes_today = serializers.IntegerField(help_text='Whole minutes spent reviewing today.')
    daily_goal = serializers.IntegerField(help_text='Cards the user wants to review per day.')
    activity = ActivityDaySerializer(
        many=True, help_text='Review answers per day for the last 30 days, oldest first.'
    )
    decks = DeckAccuracySerializer(
        many=True, help_text='Review answers per deck, newest deck first.'
    )
    week = WeekSummarySerializer(help_text='This week (the last 7 days) against the week before.')


class StudyTimeRequestSerializer(serializers.Serializer):
    seconds = serializers.IntegerField(
        min_value=1,
        max_value=4 * 60 * 60,
        help_text='Seconds spent reviewing since the last report.',
    )


class AnswerRequestSerializer(serializers.Serializer):
    correct = serializers.BooleanField(
        required=False, help_text='Right or wrong (counts as SM-2 grade 4 or 1).'
    )
    grade = serializers.IntegerField(
        required=False,
        min_value=0,
        max_value=5,
        help_text='SM-2 grade instead of correct: 0–2 forgotten, 3 hard, 4 good, 5 easy. '
        'With Leitner boxes, 3 or more counts as right.',
    )


BAD_REQUEST = OpenApiResponse(description='Invalid input; the body explains which field.')

deck_list_schema = extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter(
                'tag', OpenApiTypes.STR, description='Only decks with this tag (case-insensitive).'
            ),
            OpenApiParameter(
                'search',
                OpenApiTypes.STR,
                description='Only decks whose title, description or tags contain every word '
                '(case-insensitive).',
            ),
        ],
    ),
)

cards_schema = extend_schema(summary="List a deck's cards", responses=CardSerializer(many=True))

generate_schema = extend_schema(
    summary='Generate cards from notes or a file',
    request={
        'application/json': GenerateRequestSerializer,
        'multipart/form-data': GenerateRequestSerializer,
    },
    responses={201: GenerateResponseSerializer, 400: BAD_REQUEST},
)

quiz_schema = extend_schema(
    summary='Multiple-choice quiz',
    parameters=[
        OpenApiParameter('n', int, description='Number of questions (1-50, default 10).'),
    ],
    responses={200: QuizResponseSerializer, 400: BAD_REQUEST},
)

duplicate_schema = extend_schema(
    summary='Copy a deck and its cards',
    description='Creates a new deck with the same description, tags and cards. '
    'Review progress is not copied.',
    request=None,
    responses={201: DeckSerializer},
)

regenerate_share_schema = extend_schema(
    summary='Give a deck a new share link',
    description='Replaces the share_slug with a new random one, so links to the old one '
    'stop working. Whether the deck is shared (is_public) does not change.',
    request=None,
    responses={200: DeckSerializer},
)

import_schema = extend_schema(
    summary='Import a deck from a JSON or CSV export',
    request={
        'multipart/form-data': ImportRequestSerializer,
        'application/json': OpenApiTypes.OBJECT,
    },
    responses={201: ImportResponseSerializer, 400: BAD_REQUEST},
)

export_schema = extend_schema(
    summary='Export a deck as JSON or CSV',
    parameters=[
        OpenApiParameter('format', str, enum=['json', 'csv'], description='Defaults to json.'),
    ],
    responses={
        (200, 'application/json'): OpenApiTypes.OBJECT,
        (200, 'text/csv'): OpenApiTypes.STR,
        400: BAD_REQUEST,
    },
)

review_schema = extend_schema(
    summary='Cards due for Leitner review today',
    parameters=[
        OpenApiParameter('starred', bool, description='Only cards you starred.'),
    ],
    responses=ReviewResponseSerializer,
)

answer_schema = extend_schema(
    summary='Record a review answer',
    request=AnswerRequestSerializer,
    responses={200: CardProgressSerializer, 400: BAD_REQUEST},
)

undo_schema = extend_schema(
    summary='Undo the last review answer on a card',
    description='Puts the card back in the box and on the date it had before the answer, '
    "and takes the answer out of today's study count. A card answered for the first time "
    'becomes new again (box and next_review null). Only the last answer can be undone.',
    request=None,
    responses={
        200: CardProgressSerializer,
        409: OpenApiResponse(description='No answer on this card to undo.'),
    },
)

star_schema = extend_schema(
    summary='Star or unstar a card',
    description='Send {"starred": true} or {"starred": false}, or an empty body to toggle. '
    'Stars are personal; review?starred=true reviews only starred due cards.',
    request=StarSerializer,
    responses={200: StarResponseSerializer, 400: BAD_REQUEST},
)

stats_schema = extend_schema(summary='Study statistics', responses=StatsResponseSerializer)


class StudyTimeResponseSerializer(serializers.Serializer):
    date = serializers.DateField(help_text="Today, in the user's time zone.")
    seconds = serializers.IntegerField(help_text='Seconds spent reviewing today, in all.')
    minutes = serializers.IntegerField(help_text='The same, in whole minutes.')


study_time_schema = extend_schema(
    summary="Add time spent reviewing to today's total",
    description='The review page reports the time since its last report when a session '
    'ends or is left. At most 4 hours per report.',
    request=StudyTimeRequestSerializer,
    responses={200: StudyTimeResponseSerializer, 400: BAD_REQUEST},
)

NOT_SHARED = OpenApiResponse(description='No deck is shared under this link (or it is private).')

shared_deck_schema = extend_schema(
    summary='A shared deck and its cards',
    description='Works without logging in. Only decks whose owner turned sharing on are found.',
    auth=[],
    responses={200: SharedDeckSerializer, 404: NOT_SHARED},
)

shared_copy_schema = extend_schema(
    summary='Copy a shared deck into your decks',
    description='Creates a private deck of your own with the same title, description, tags '
    'and cards. Review progress is not copied.',
    request=None,
    responses={201: DeckSerializer, 404: NOT_SHARED},
)
