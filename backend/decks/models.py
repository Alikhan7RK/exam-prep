import secrets

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Tag(models.Model):
    """A lowercase label a user puts on their decks."""

    MAX_LENGTH = 30

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tags'
    )
    name = models.CharField(max_length=MAX_LENGTH)

    class Meta:
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'name'], name='unique_tag_per_owner'),
        ]

    def __str__(self):
        return self.name


SHARE_SLUG_BYTES = 9  # 12 URL-safe characters, 72 random bits: links can't be guessed


def new_share_slug():
    return secrets.token_urlsafe(SHARE_SLUG_BYTES)


class Deck(models.Model):
    MAX_DESCRIPTION_LENGTH = 1000
    LANGUAGES = [('en', 'English'), ('ru', 'Russian'), ('kk', 'Kazakh'), ('other', 'Other')]

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='decks'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name='decks')
    language = models.CharField(
        max_length=5,
        blank=True,
        choices=LANGUAGES,
        help_text="The language of the deck's cards (for reading them aloud); blank if not set.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_public = models.BooleanField(
        default=False, help_text='Anyone with the share link can view and copy the deck.'
    )
    show_owner = models.BooleanField(
        default=False, help_text="The share page shows the owner's username."
    )
    share_slug = models.CharField(
        max_length=16, unique=True, default=new_share_slug, editable=False,
        help_text='Random part of the deck\'s share link, /share/<slug>.',
    )

    class Meta:
        ordering = ['-created_at', '-id']

    def __str__(self):
        return self.title


def validate_https_url(value):
    """Card pictures load inside the app's https pages, so only https addresses work."""
    if value and not value.lower().startswith('https://'):
        raise ValidationError(_('Use an https:// address for the image.'))


class Card(models.Model):
    MAX_QUESTION_LENGTH = 500
    MAX_ANSWER_LENGTH = 2000

    deck = models.ForeignKey(Deck, on_delete=models.CASCADE, related_name='cards')
    question = models.TextField()
    answer = models.TextField()
    hint = models.CharField(max_length=300, blank=True, default='')
    image_url = models.URLField(
        max_length=500,
        blank=True,
        default='',
        validators=[validate_https_url],
        help_text='An optional picture shown with the question (https only).',
    )

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.question[:50]

    def copy_to(self, deck):
        """An unsaved copy of this card's content in ``deck``, without anyone's progress."""
        return Card(
            deck=deck,
            question=self.question,
            answer=self.answer,
            hint=self.hint,
            image_url=self.image_url,
        )


class CardProgress(models.Model):
    """Progress of one user on one card: its Leitner box and its SM-2 state.

    Both are kept up to date on every answer; the user's chosen algorithm decides which
    one sets ``next_review``."""

    MIN_BOX = 1
    MAX_BOX = 5

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='card_progress'
    )
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name='progress')
    box = models.PositiveSmallIntegerField(
        default=MIN_BOX,
        validators=[MinValueValidator(MIN_BOX), MaxValueValidator(MAX_BOX)],
    )
    next_review = models.DateField(default=timezone.localdate)
    correct_count = models.PositiveIntegerField(default=0)
    wrong_count = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)
    # The last answer, so it can be undone: was it right, on which study day, and the
    # box and date before it (no box: the answer was the card's first).
    last_correct = models.BooleanField(null=True, blank=True)
    last_answered_on = models.DateField(null=True, blank=True)
    box_before = models.PositiveSmallIntegerField(null=True, blank=True)
    next_review_before = models.DateField(null=True, blank=True)
    # SM-2 (see decks/sm2.py), and its values before the last answer for undo.
    ease_factor = models.FloatField(default=2.5)
    interval = models.PositiveIntegerField(default=0, help_text='SM-2 interval in days.')
    repetitions = models.PositiveIntegerField(
        default=0, help_text='Answers graded 3 or more in a row (SM-2).'
    )
    ease_factor_before = models.FloatField(null=True, blank=True)
    interval_before = models.PositiveIntegerField(null=True, blank=True)
    repetitions_before = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        verbose_name_plural = 'card progress'
        constraints = [
            models.UniqueConstraint(fields=['user', 'card'], name='unique_progress_per_user_card'),
            models.CheckConstraint(
                condition=models.Q(box__gte=1, box__lte=5), name='progress_box_1_to_5'
            ),
        ]

    def __str__(self):
        return f'{self.user} · {self.card} · box {self.box}'


class StarredCard(models.Model):
    """A card a user marked with a star, to find it again or review it on its own."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='starred_cards'
    )
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name='stars')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'card'], name='one_star_per_user_card'),
        ]

    def __str__(self):
        return f'{self.user} ★ {self.card}'


class StudySession(models.Model):
    """How many review answers a user gave on one day, how many were right, and how long
    they spent reviewing."""

    MAX_SECONDS_PER_REPORT = 4 * 60 * 60

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='study_sessions'
    )
    date = models.DateField(default=timezone.localdate)
    cards_reviewed = models.PositiveIntegerField(default=0)
    correct = models.PositiveIntegerField(default=0)
    seconds = models.PositiveIntegerField(default=0, help_text='Time spent reviewing.')

    class Meta:
        ordering = ['-date']
        constraints = [
            models.UniqueConstraint(fields=['user', 'date'], name='one_study_session_per_day'),
        ]

    def __str__(self):
        return f'{self.user} · {self.date} · {self.correct}/{self.cards_reviewed}'


class DeckStudyDay(models.Model):
    """Review answers a user gave in one deck on one day: the deck's accuracy over time."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='deck_study_days'
    )
    deck = models.ForeignKey(Deck, on_delete=models.CASCADE, related_name='study_days')
    date = models.DateField(default=timezone.localdate)
    cards_reviewed = models.PositiveIntegerField(default=0)
    correct = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['date']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'deck', 'date'], name='one_deck_study_day_per_user'
            ),
        ]

    def __str__(self):
        return f'{self.user} · {self.deck} · {self.date} · {self.correct}/{self.cards_reviewed}'
