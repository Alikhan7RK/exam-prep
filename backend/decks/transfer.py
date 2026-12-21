"""Export decks to JSON/CSV files and import them back."""
import csv
import io

from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext as _

from .models import Card

EXPORT_FORMAT_ID = 'exam-prep-deck'
EXPORT_VERSION = 1
CSV_FIELDS = ['question', 'answer']

# Spreadsheet apps run cells that start with these as formulas ("CSV injection").
_FORMULA_PREFIXES = ('=', '+', '-', '@', '\t', '\r')


def export_filename(deck, extension):
    return f'{slugify(deck.title) or "deck"}.{extension}'


def deck_to_dict(deck):
    return {
        'format': EXPORT_FORMAT_ID,
        'version': EXPORT_VERSION,
        'exported_at': timezone.now().isoformat(),
        'title': deck.title,
        'description': deck.description,
        'cards': [
            {'question': card.question, 'answer': card.answer}
            for card in deck.cards.all()
        ],
    }


def _protect_cell(value):
    return "'" + value if value.startswith(_FORMULA_PREFIXES) else value


def deck_to_csv(deck):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator='\n')
    writer.writerow(CSV_FIELDS)
    for card in deck.cards.all():
        writer.writerow([_protect_cell(card.question), _protect_cell(card.answer)])
    return buffer.getvalue()


MAX_IMPORT_SIZE = 2 * 1024 * 1024  # 2 MB
MAX_IMPORT_CARDS = 5000
MAX_TITLE_LENGTH = 200


def _unprotect_cell(value):
    """Undo _protect_cell, so an export/import round trip keeps the text."""
    if value.startswith("'") and value[1:].startswith(_FORMULA_PREFIXES):
        return value[1:]
    return value


def _clean_cards(raw_cards):
    if not isinstance(raw_cards, list):
        raise ValueError(_('"cards" must be a list.'))
    if len(raw_cards) > MAX_IMPORT_CARDS:
        raise ValueError(_('Too many cards (max %(max)d).') % {'max': MAX_IMPORT_CARDS})
    cards = []
    for number, card in enumerate(raw_cards, start=1):
        if not isinstance(card, dict):
            raise ValueError(
                _('Card %(number)d must be an object with "question" and "answer".')
                % {'number': number}
            )
        question, answer = card.get('question'), card.get('answer')
        if not isinstance(question, str) or not isinstance(answer, str):
            raise ValueError(
                _('Card %(number)d needs a text "question" and "answer".') % {'number': number}
            )
        question, answer = question.strip(), answer.strip()
        if not question or not answer:
            raise ValueError(
                _('Card %(number)d has an empty question or answer.') % {'number': number}
            )
        if len(question) > Card.MAX_QUESTION_LENGTH or len(answer) > Card.MAX_ANSWER_LENGTH:
            raise ValueError(
                _(
                    'Card %(number)d is too long (question max %(question)d, '
                    'answer max %(answer)d characters).'
                )
                % {
                    'number': number,
                    'question': Card.MAX_QUESTION_LENGTH,
                    'answer': Card.MAX_ANSWER_LENGTH,
                }
            )
        cards.append((question, answer))
    return cards


def deck_from_dict(data):
    """Validate an exported JSON deck; return (title, description, cards)."""
    if not isinstance(data, dict):
        raise ValueError(_('The JSON file must contain a deck object.'))
    if data.get('format', EXPORT_FORMAT_ID) != EXPORT_FORMAT_ID:
        raise ValueError(_('This is not an exam-prep deck export.'))
    title = data.get('title')
    description = data.get('description') or ''
    if title is not None and not isinstance(title, str):
        raise ValueError(_('"title" must be text.'))
    if not isinstance(description, str):
        raise ValueError(_('"description" must be text.'))
    return (title or '').strip(), description.strip(), _clean_cards(data.get('cards'))


def deck_from_csv(text):
    """Read "question,answer" rows; return the list of cards."""
    reader = csv.DictReader(io.StringIO(text))
    fields = {(name or '').strip().lower(): name for name in reader.fieldnames or []}
    if not set(CSV_FIELDS) <= fields.keys():
        raise ValueError(_('The CSV file needs a header row with "question" and "answer" columns.'))
    rows = [
        {
            'question': _unprotect_cell(row[fields['question']] or ''),
            'answer': _unprotect_cell(row[fields['answer']] or ''),
        }
        for row in reader
        if any((value or '').strip() for value in row.values() if isinstance(value, str))
    ]
    return _clean_cards(rows)


def read_import_file(upload):
    """Return (title, description, cards) from an uploaded .json or .csv export."""
    import json
    import os

    stem, extension = os.path.splitext(upload.name or '')
    extension = extension.lower()
    if extension not in ('.json', '.csv'):
        raise ValueError(_('Upload a .json or .csv file exported from exam-prep.'))
    if upload.size > MAX_IMPORT_SIZE:
        raise ValueError(_('File is too large (max 2 MB).'))
    try:
        text = upload.read().decode('utf-8-sig')
    except UnicodeDecodeError:
        raise ValueError(_('File must be UTF-8 encoded.')) from None

    if extension == '.json':
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            raise ValueError(_('The file is not valid JSON.')) from None
        title, description, cards = deck_from_dict(data)
    else:
        title, description, cards = '', '', deck_from_csv(text)
    return title or stem.replace('-', ' ').strip(), description, cards
