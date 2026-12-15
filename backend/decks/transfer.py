"""Export decks to JSON/CSV files and import them back."""
import csv
import io

from django.utils import timezone
from django.utils.text import slugify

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
