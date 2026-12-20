import secrets

from django.db import migrations, models

import decks.models


def give_existing_decks_a_slug(apps, schema_editor):
    Deck = apps.get_model('decks', 'Deck')
    for deck in Deck.objects.only('pk').iterator():
        Deck.objects.filter(pk=deck.pk).update(share_slug=secrets.token_urlsafe(9))


class Migration(migrations.Migration):
    """Sharing: is_public and a unique random share_slug, filled in for existing decks."""

    dependencies = [
        ('decks', '0009_study_session'),
    ]

    operations = [
        migrations.AddField(
            model_name='deck',
            name='is_public',
            field=models.BooleanField(default=False, help_text='Anyone with the share link can view and copy the deck.'),
        ),
        # Added without the unique constraint first, so every existing deck can get its own slug.
        migrations.AddField(
            model_name='deck',
            name='share_slug',
            field=models.CharField(editable=False, max_length=16, null=True),
        ),
        migrations.RunPython(give_existing_decks_a_slug, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='deck',
            name='share_slug',
            field=models.CharField(default=decks.models.new_share_slug, editable=False, help_text="Random part of the deck's share link, /share/<slug>.", max_length=16, unique=True),
        ),
    ]
