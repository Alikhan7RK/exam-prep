/** How many due cards one review session takes: 10, 20 or all of them (0). */
export type ReviewSize = 10 | 20 | 0;

export const REVIEW_SIZES: { value: ReviewSize; label: string }[] = [
  { value: 10, label: $localize`10 cards` },
  { value: 20, label: $localize`20 cards` },
  { value: 0, label: $localize`All due cards` },
];

const KEY = 'exam-prep.review-size';

/** The saved session size on this device; all due cards if none was chosen. */
export function reviewSize(): ReviewSize {
  const saved = Number(localStorage.getItem(KEY));
  return saved === 10 || saved === 20 ? saved : 0;
}

export function saveReviewSize(size: ReviewSize): void {
  localStorage.setItem(KEY, String(size));
}

/** The first `size` cards of a session (all of them for 0). */
export function takeSession<T>(cards: T[], size: ReviewSize): T[] {
  return size ? cards.slice(0, size) : cards;
}
