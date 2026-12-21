"""Rule-based parser that turns pasted lecture notes into flashcards.

Notes can be pasted text or an uploaded .txt, .md or .pdf file.

Supported line formats (one card per line, blank lines are ignored):

    Term - definition          (also en/em dashes: "–", "—")
    Term: definition
    Q: question                followed by
    A: answer                  on a later line
    The {{mitochondria}} is the powerhouse of the cell
                               (fill in the blank: the question shows "____" where
                               the braces were, the answer is the hidden word; with
                               several blanks the answers are joined by ", ")

Leading list markers such as "-", "*", "•" or "1." and Markdown bold
markers ("**", "__") are stripped. When a line
contains both a dash and a colon separator, the one that comes first wins.
"""
import os
import re

from django.utils.translation import gettext as _

BULLET_RE = re.compile(r'^\s*(?:[-*•]|\d+[.)])\s+')
MARKDOWN_EMPHASIS_RE = re.compile(r'\*\*|__')
QUESTION_RE = re.compile(r'^q(?:uestion)?\s*:\s*(.+)$', re.IGNORECASE)
ANSWER_RE = re.compile(r'^a(?:nswer)?\s*:\s*(.+)$', re.IGNORECASE)
SEPARATOR_RE = re.compile(r'\s+[-–—]\s+|:(?!//)')
CLOZE_RE = re.compile(r'\{\{\s*([^{}]*?)\s*\}\}')
BLANK = '____'

MAX_TERM_LENGTH = 120
TEXT_FILE_EXTENSIONS = {'.txt', '.md'}
PDF_FILE_EXTENSION = '.pdf'
ALLOWED_FILE_EXTENSIONS = TEXT_FILE_EXTENSIONS | {PDF_FILE_EXTENSION}
MAX_FILE_SIZE = 1024 * 1024  # 1 MB for plain text
MAX_PDF_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_PDF_PAGES = 200


def _clean(line):
    line = MARKDOWN_EMPHASIS_RE.sub('', line)
    return BULLET_RE.sub('', line).strip()


def _split_term(line):
    """Split "Term - definition" / "Term: definition" into a pair, or None."""
    match = SEPARATOR_RE.search(line)
    if not match:
        return None
    term = line[:match.start()].strip()
    definition = line[match.end():].strip()
    if not term or not definition or len(term) > MAX_TERM_LENGTH:
        return None
    return term, definition


def _cloze(line):
    """Turn "The {{mitochondria}} is ..." into ("The ____ is ...", "mitochondria"), or None."""
    hidden = CLOZE_RE.findall(line)
    if not hidden or not all(hidden):
        return None  # no blanks, or an empty "{{ }}"
    question = CLOZE_RE.sub(BLANK, line).strip()
    if question == BLANK:
        return None  # the whole line is hidden: nothing left to ask
    return question, ', '.join(hidden)


def parse_notes(text):
    """Return a list of (question, answer) tuples parsed from ``text``."""
    cards = []
    pending_question = None

    for raw_line in (text or '').splitlines():
        line = _clean(raw_line)
        if not line:
            continue

        question = QUESTION_RE.match(line)
        if question:
            pending_question = question.group(1).strip()
            continue

        answer = ANSWER_RE.match(line)
        if answer:
            if pending_question:
                cards.append((pending_question, answer.group(1).strip()))
                pending_question = None
            continue

        # A line with {{blanks}} is a fill-in-the-blank card, even if it has a dash or colon.
        pair = _cloze(line) or _split_term(line)
        if pair:
            cards.append(pair)

    return cards


def read_notes_file(upload):
    """Return the text of an uploaded .txt/.md/.pdf file, or raise ValueError."""
    extension = os.path.splitext(upload.name or '')[1].lower()
    if extension not in ALLOWED_FILE_EXTENSIONS:
        raise ValueError(_('Only .txt, .md and .pdf files are supported.'))
    if extension == PDF_FILE_EXTENSION:
        return _read_pdf(upload)
    if upload.size > MAX_FILE_SIZE:
        raise ValueError(_('File is too large (max 1 MB).'))
    try:
        return upload.read().decode('utf-8-sig')
    except UnicodeDecodeError:
        raise ValueError(_('File must be UTF-8 encoded text.')) from None


def _read_pdf(upload):
    """Extract the text of a PDF, page by page."""
    from pypdf import PdfReader

    if upload.size > MAX_PDF_SIZE:
        raise ValueError('PDF is too large (max 10 MB).')
    try:
        reader = PdfReader(upload)
        if reader.is_encrypted:
            raise ValueError(_('Password-protected PDFs are not supported.'))
        if len(reader.pages) > MAX_PDF_PAGES:
            raise ValueError(_('PDF has too many pages (max %(max)d).') % {'max': MAX_PDF_PAGES})
        return '\n'.join(page.extract_text() or '' for page in reader.pages)
    except ValueError:
        raise
    except Exception:  # pypdf raises many error types for malformed files
        raise ValueError(_('Could not read this PDF file.')) from None
