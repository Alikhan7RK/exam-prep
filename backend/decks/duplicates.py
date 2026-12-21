"""Leaving out cards whose question is already in a deck (or earlier in the same import)."""
import re


def question_key(question):
    """Questions count as the same when they differ only in case and spacing."""
    return re.sub(r'\s+', ' ', question).strip().casefold()


def without_duplicates(pairs, existing_questions=()):
    """Return (kept pairs, number left out) for (question, answer) ``pairs``.

    A pair is left out when its question matches one in ``existing_questions`` or an
    earlier pair's; the first card with a question wins.
    """
    seen = {question_key(question) for question in existing_questions}
    kept = []
    for question, answer in pairs:
        key = question_key(question)
        if key in seen:
            continue
        seen.add(key)
        kept.append((question, answer))
    return kept, len(pairs) - len(kept)
