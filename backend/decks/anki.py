"""Reading Anki deck packages (.apkg): a zip archive holding the collection as SQLite.

Only "basic" notes are imported: those of a standard (non-cloze) note type, whose first
field becomes the question and second field the answer. HTML is reduced to plain text
and media (images, sounds) is left out; notes that end up empty are skipped.
"""
import html
import json
import re
import sqlite3
import zipfile

from django.utils.translation import gettext as _

from .models import Card

MAX_APKG_SIZE = 20 * 1024 * 1024  # the uploaded file
MAX_COLLECTION_SIZE = 100 * 1024 * 1024  # the SQLite database inside it, unpacked

# Newer Anki versions keep the real collection in .anki21; .anki2 is then only a stub
# that says to update Anki. .anki21b (zstd-compressed) cannot be read here.
COLLECTION_NAMES = ('collection.anki21', 'collection.anki2')
FIELD_SEPARATOR = '\x1f'
STANDARD_NOTE_TYPE = 0

_BREAKS = re.compile(r'<\s*(br|/?div|/?p|/?li|/?h[1-6])\b[^>]*>', re.IGNORECASE)
_TAGS = re.compile(r'<[^>]*>')
_MEDIA = re.compile(r'\[sound:[^\]]*\]')
_SPACES = re.compile(r'[ \t ]+')
_BLANK_LINES = re.compile(r'\n\s*\n+')
_SKIPPED_BLOCKS = re.compile(r'<(script|style)\b.*?</\1\s*>', re.IGNORECASE | re.DOTALL)


def html_to_text(value):
    """Plain text from an Anki field: tags and media removed, line breaks kept."""
    value = _SKIPPED_BLOCKS.sub('', value)
    value = _MEDIA.sub('', value)
    value = _BREAKS.sub('\n', value)
    value = _TAGS.sub('', value)
    value = html.unescape(value)
    lines = [_SPACES.sub(' ', line).strip() for line in value.split('\n')]
    return _BLANK_LINES.sub('\n', '\n'.join(lines)).strip()


def _read_collection(upload):
    try:
        archive = zipfile.ZipFile(upload)
    except (zipfile.BadZipFile, OSError):
        raise ValueError(_('This is not an Anki .apkg file.')) from None
    with archive:
        names = set(archive.namelist())
        name = next((n for n in COLLECTION_NAMES if n in names), None)
        if name is None:
            if 'collection.anki21b' in names:
                raise ValueError(
                    _(
                        'This deck was exported by a newer Anki. Export it again with '
                        '"Support older Anki versions" ticked.'
                    )
                )
            raise ValueError(_('This is not an Anki .apkg file.'))
        if archive.getinfo(name).file_size > MAX_COLLECTION_SIZE:
            raise ValueError(_('This Anki collection is too large to import.'))
        return archive.read(name)


def read_apkg(upload):
    """Return (cards, skipped) from an uploaded .apkg file.

    `cards` is a list of (question, answer); `skipped` counts the notes that could not
    become a card: other note types (such as cloze), empty after removing HTML and
    media, or too long.
    """
    if upload.size > MAX_APKG_SIZE:
        raise ValueError(_('File is too large (max 20 MB).'))
    data = _read_collection(upload)
    db = sqlite3.connect(':memory:')
    try:
        db.deserialize(data)
        (models_json,) = db.execute('SELECT models FROM col').fetchone()
        note_types = json.loads(models_json or '{}')
        rows = db.execute('SELECT mid, flds FROM notes ORDER BY id').fetchall()
    except (sqlite3.Error, TypeError, ValueError):
        raise ValueError(_('Could not read the cards in this Anki file.')) from None
    finally:
        db.close()

    basic = {
        str(mid)
        for mid, note_type in note_types.items()
        if note_type.get('type', STANDARD_NOTE_TYPE) == STANDARD_NOTE_TYPE
        and len(note_type.get('flds', [])) >= 2
    }
    cards, skipped = [], 0
    for mid, fields in rows:
        parts = (fields or '').split(FIELD_SEPARATOR)
        if str(mid) not in basic or len(parts) < 2:
            skipped += 1
            continue
        question, answer = html_to_text(parts[0]), html_to_text(parts[1])
        if (
            not question
            or not answer
            or len(question) > Card.MAX_QUESTION_LENGTH
            or len(answer) > Card.MAX_ANSWER_LENGTH
        ):
            skipped += 1
            continue
        cards.append((question, answer))
    return cards, skipped
