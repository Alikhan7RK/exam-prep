from django.utils.translation import gettext as _
from rest_framework import serializers

from accounts.models import Profile

from .leitner import due_cards
from .models import Card, CardProgress, Deck, StudySession, Tag

MAX_TAGS_PER_DECK = 10


def starred_field():
    """Whether the user starred the card; the views annotate ``is_starred`` (with_starred)."""
    return serializers.BooleanField(
        source='is_starred', read_only=True, default=False, help_text='You starred this card.'
    )


class CardSerializer(serializers.ModelSerializer):
    starred = starred_field()

    class Meta:
        model = Card
        fields = ['id', 'deck', 'question', 'answer', 'hint', 'image_url', 'starred']
        extra_kwargs = {
            'question': {'max_length': Card.MAX_QUESTION_LENGTH},
            'answer': {'max_length': Card.MAX_ANSWER_LENGTH},
        }

    def get_fields(self):
        fields = super().get_fields()
        # Cards can only be added to, or moved into, the requesting user's own decks.
        request = self.context.get('request')
        if (
            request is not None
            and request.user.is_authenticated
            and 'deck' in fields
            and not fields['deck'].read_only
        ):
            fields['deck'].queryset = Deck.objects.filter(owner=request.user)
        return fields


class BulkDeleteSerializer(serializers.Serializer):
    MAX_IDS = 1000

    ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        allow_empty=False,
        max_length=MAX_IDS,
        help_text='Ids of the cards to delete.',
    )


class TagListField(serializers.ListField):
    """Tags as a list of names; written names are trimmed, lowercased and de-duplicated."""

    child = serializers.CharField(max_length=Tag.MAX_LENGTH, allow_blank=True)

    def __init__(self, **kwargs):
        super().__init__(max_length=MAX_TAGS_PER_DECK, required=False, **kwargs)

    def to_representation(self, manager):
        return sorted(tag.name for tag in manager.all())

    def to_internal_value(self, data):
        names = super().to_internal_value(data)
        return list(dict.fromkeys(name.strip().lower() for name in names if name.strip()))


class DeckSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source='owner.username')
    card_count = serializers.SerializerMethodField()
    due_count = serializers.SerializerMethodField(help_text='Cards due for review today.')
    tags = TagListField()

    class Meta:
        model = Deck
        fields = [
            'id', 'title', 'description', 'tags', 'language', 'owner', 'created_at',
            'card_count', 'due_count', 'is_public', 'show_owner', 'share_slug',
        ]
        read_only_fields = ['created_at', 'share_slug']
        extra_kwargs = {'description': {'max_length': Deck.MAX_DESCRIPTION_LENGTH}}

    def validate_title(self, title):
        if not title.strip():
            raise serializers.ValidationError(_('This field may not be blank.'))
        return title.strip()

    # The deck views annotate both counts (see leitner.with_card_counts); a freshly
    # created, imported or duplicated deck has no annotation and is counted here.
    def get_card_count(self, deck) -> int:
        if hasattr(deck, 'card_count'):
            return deck.card_count
        return deck.cards.count()

    def get_due_count(self, deck) -> int:
        if hasattr(deck, 'due_count'):
            return deck.due_count
        return due_cards(deck.owner, deck, today=Profile.for_user(deck.owner).today()).count()

    def create(self, validated_data):
        names = validated_data.pop('tags', [])
        deck = super().create(validated_data)
        set_deck_tags(deck, names)
        return deck

    def update(self, instance, validated_data):
        names = validated_data.pop('tags', None)
        deck = super().update(instance, validated_data)
        if names is not None:
            set_deck_tags(deck, names)
        return deck


def set_deck_tags(deck, names):
    """Replace a deck's tags, creating the owner's tags that don't exist yet."""
    deck.tags.set([Tag.objects.get_or_create(owner=deck.owner, name=name)[0] for name in names])


class SharedCardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Card
        fields = ['question', 'answer', 'hint', 'image_url']


class SharedDeckSerializer(serializers.ModelSerializer):
    """A public deck as anyone with its link sees it: no ids, progress or settings."""

    slug = serializers.CharField(source='share_slug', read_only=True)
    owner = serializers.SerializerMethodField(
        help_text="The owner's username, or null unless they chose to show it."
    )
    tags = serializers.SerializerMethodField()
    card_count = serializers.SerializerMethodField()
    cards = SharedCardSerializer(many=True, read_only=True)

    class Meta:
        model = Deck
        fields = [
            'slug', 'title', 'description', 'tags', 'language', 'owner', 'created_at',
            'card_count', 'cards',
        ]
        read_only_fields = fields

    def get_owner(self, deck) -> str | None:
        return deck.owner.username if deck.show_owner else None

    def get_tags(self, deck) -> list[str]:
        return sorted(tag.name for tag in deck.tags.all())

    def get_card_count(self, deck) -> int:
        return len(deck.cards.all())  # the cards are prefetched


class ReviewCardSerializer(serializers.ModelSerializer):
    """A due card together with the user's current Leitner box (None if new)."""

    box = serializers.SerializerMethodField()
    next_review = serializers.SerializerMethodField()
    starred = starred_field()

    class Meta:
        model = Card
        fields = [
            'id', 'deck', 'question', 'answer', 'hint', 'image_url', 'starred', 'box',
            'next_review',
        ]

    def _progress(self, card):
        return self.context.get('progress', {}).get(card.pk)

    def get_box(self, card) -> int | None:
        progress = self._progress(card)
        return progress.box if progress else None

    def get_next_review(self, card) -> str | None:
        progress = self._progress(card)
        return progress.next_review.isoformat() if progress else None


class AnswerSerializer(serializers.Serializer):
    """A review answer: right or wrong, or an SM-2 grade from 0 to 5 (3 or more is right)."""

    correct = serializers.BooleanField(required=False)
    grade = serializers.IntegerField(required=False, min_value=0, max_value=5)

    def validate(self, attrs):
        if ('correct' in attrs) == ('grade' in attrs):
            raise serializers.ValidationError(_('Send either "correct" or "grade" (0–5).'))
        if 'grade' in attrs:
            attrs['correct'] = attrs['grade'] >= 3
        return attrs


class StudyTimeSerializer(serializers.Serializer):
    seconds = serializers.IntegerField(
        min_value=1,
        max_value=StudySession.MAX_SECONDS_PER_REPORT,
        help_text='Seconds spent reviewing since the last report (at most 4 hours).',
    )


class StarSerializer(serializers.Serializer):
    starred = serializers.BooleanField(
        required=False, help_text='Set the star; leave out to toggle it.'
    )


class CardProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = CardProgress
        fields = ['card', 'box', 'next_review', 'ease_factor', 'interval', 'repetitions']
