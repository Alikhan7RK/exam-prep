import random

WRONG_OPTIONS = 3


def build_quiz(cards, n, rng=random):
    """Build up to ``n`` multiple-choice questions from ``cards``.

    Each question uses the card's answer as the correct option and the
    answers of other cards in the deck as wrong options.
    """
    cards = list(cards)
    picked = rng.sample(cards, min(n, len(cards)))
    questions = []
    for card in picked:
        distractors = sorted({
            other.answer for other in cards
            if other.pk != card.pk and other.answer != card.answer
        })
        options = rng.sample(distractors, min(WRONG_OPTIONS, len(distractors)))
        options.append(card.answer)
        rng.shuffle(options)
        questions.append({
            'card_id': card.pk,
            'question': card.question,
            'image_url': card.image_url,
            'options': options,
            'answer': card.answer,
        })
    return questions
