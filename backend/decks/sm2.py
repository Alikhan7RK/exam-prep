"""SM-2 spaced repetition (SuperMemo 2, Piotr Woźniak, 1987).

Each card keeps an ease factor (how easy it is, starting at 2.5), the interval in days
until it is due again, and the number of correct answers in a row. An answer is graded
0–5; 3 or more counts as remembered:

* remembered: the 1st interval is 1 day, the 2nd 6 days, then the last interval times
  the ease factor;
* forgotten (0–2): the card starts over with a 1-day interval.

After every answer the ease factor changes by 0.1 − (5 − q)(0.08 + (5 − q)·0.02): +0.1 for
a 5, unchanged for a 4, −0.14 for a 3, and so on, never below 1.3.
"""

from dataclasses import dataclass

MIN_GRADE, MAX_GRADE = 0, 5
PASSING_GRADE = 3
START_EASE = 2.5
MIN_EASE = 1.3

# The grades a plain right/wrong answer counts as (Leitner mode, or "correct" in the API).
RIGHT_GRADE, WRONG_GRADE = 4, 1


@dataclass(frozen=True)
class Sm2State:
    ease_factor: float = START_EASE
    interval: int = 0
    repetitions: int = 0


def next_ease(ease_factor, grade):
    change = 0.1 - (5 - grade) * (0.08 + (5 - grade) * 0.02)
    return max(MIN_EASE, round(ease_factor + change, 2))


def review(state, grade):
    """The card's state after an answer graded 0–5."""
    if not MIN_GRADE <= grade <= MAX_GRADE:
        raise ValueError(f'An SM-2 grade is 0–5, not {grade}.')
    ease = next_ease(state.ease_factor, grade)
    if grade < PASSING_GRADE:
        return Sm2State(ease_factor=ease, interval=1, repetitions=0)
    if state.repetitions == 0:
        interval = 1
    elif state.repetitions == 1:
        interval = 6
    else:
        interval = max(1, round(state.interval * state.ease_factor))
    return Sm2State(ease_factor=ease, interval=interval, repetitions=state.repetitions + 1)
