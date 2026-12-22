from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone as django_timezone
from django.utils.translation import gettext as _


def validate_timezone(value):
    """Accept IANA time zone names such as ``Asia/Qyzylorda``."""
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        message = _('"%(value)s" is not a known time zone.') % {'value': value}
        raise ValidationError(message) from exc


class Profile(models.Model):
    """Per-user study settings."""

    DEFAULT_DAILY_GOAL = 20
    MAX_DAILY_GOAL = 500
    LANGUAGES = [('en', 'English'), ('ru', 'Русский'), ('kk', 'Қазақша')]
    LEITNER, SM2 = 'leitner', 'sm2'
    ALGORITHMS = [(LEITNER, 'Leitner boxes'), (SM2, 'SM-2')]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile'
    )
    daily_goal = models.PositiveIntegerField(
        default=DEFAULT_DAILY_GOAL,
        validators=[MinValueValidator(1), MaxValueValidator(MAX_DAILY_GOAL)],
        help_text='Cards to review per day.',
    )
    timezone = models.CharField(
        max_length=64,
        blank=True,
        validators=[validate_timezone],
        help_text='IANA time zone that decides when a study day starts; blank means UTC.',
    )
    language = models.CharField(
        max_length=2,
        blank=True,
        choices=LANGUAGES,
        help_text='UI language; blank until the user picks one (the app then keeps its own).',
    )
    algorithm = models.CharField(
        max_length=8,
        choices=ALGORITHMS,
        default=LEITNER,
        help_text='How review dates are worked out: Leitner boxes or SM-2.',
    )

    def __str__(self):
        return f'{self.user} · goal {self.daily_goal}/day'

    def today(self):
        """The current date in the user's time zone (the server's, UTC, if none is set)."""
        if not self.timezone:
            return django_timezone.localdate()
        return django_timezone.localdate(timezone=ZoneInfo(self.timezone))

    @classmethod
    def for_user(cls, user):
        """The user's profile, created with the defaults the first time it is needed."""
        profile, _ = cls.objects.get_or_create(user=user)
        return profile
