"""Rule-based parser that turns pasted lecture notes into flashcards.

Supported line formats (one card per line, blank lines are ignored):

    Term - definition          (also en/em dashes: "–", "—")
    Term: definition
    Q: question                followed by
    A: answer                  on a later line

Leading list markers such as "-", "*", "•" or "1." and Markdown bold
markers ("**", "__") are stripped. When a line
contains both a dash and a colon separator, the one that comes first wins.
"""
import os
import re

BULLET_RE = re.compile(r'^\s*(?:[-*•]|\d+[.)])\s+')
MARKDOWN_EMPHASIS_RE = re.compile(r'\*\*|__')
QUESTION_RE = re.compile(r'^q(?:uestion)?\s*:\s*(.+)$', re.IGNORECASE)
ANSWER_RE = re.compile(r'^a(?:nswer)?\s*:\s*(.+)$', re.IGNORECASE)
SEPARATOR_RE = re.compile(r'\s+[-–—]\s+|:(?!//)')

MAX_TERM_LENGTH = 120
ALLOWED_FILE_EXTENSIONS = {'.txt', '.md'}
MAX_FILE_SIZE = 1024 * 1024  # 1 MB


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

        pair = _split_term(line)
        if pair:
            cards.append(pair)

    return cards


def read_notes_file(upload):
    """Return the text of an uploaded .txt/.md file, or raise ValueError."""
    extension = os.path.splitext(upload.name or '')[1].lower()
    if extension not in ALLOWED_FILE_EXTENSIONS:
        raise ValueError('Only .txt and .md files are supported.')
    if upload.size > MAX_FILE_SIZE:
        raise ValueError('File is too large (max 1 MB).')
    try:
        return upload.read().decode('utf-8-sig')
    except UnicodeDecodeError:
        raise ValueError('File must be UTF-8 encoded text.') from None
